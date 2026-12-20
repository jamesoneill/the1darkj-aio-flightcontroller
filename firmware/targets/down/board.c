/* SPDX-License-Identifier: MIT
 * Stage one startup command per tick instead of sleeping in a sensor loop.
 * No writes to motor, FC navigation, AI or pilot state. */
#include "board.h"
#include "sensor_tables.h"

_Static_assert(sizeof(range_init) == 0x88 - 0x2d, "ST table length");
_Static_assert(sizeof(optical_init) / sizeof(*optical_init) > PMW_WAIT_AT, "PMW delay");
volatile nuron_observations nuronSamples;
static enum boot_phase phase;
static uint32_t changed, wait, first_ready;
static uint8_t index, field, stream_count, last_cleared_stream;
static uint16_t candidate;
static down_state optical;

static void next(enum boot_phase p, uint32_t t, uint32_t delay)
{
    phase = p;
    changed = t;
    wait = delay;
    index = 0;
}

static bool write_pmw(const pmw_bus *b, uint8_t reg, uint8_t value)
{
    if (!b->claim(b->ctx,2000000)) return false;
    uint8_t tx[] = {(uint8_t)(reg | 0x80), value}, rx[2];
    bool ok = b->wait_us(b->ctx,1) && b->exchange(b->ctx,tx,rx,2)==2;
    ok = b->wait_us(b->ctx,36) && ok;
    b->release(b->ctx);
    return b->wait_us(b->ctx,46) && ok;
}

static bool service(const nuron_transport *io, uint32_t now)
{
    const pmw_bus *b = &io->spi;
    const uint32_t elapsed = now - changed;
    uint8_t r[NURON_RANGE_BYTES]={0};
    if (phase != NPH_HELD && elapsed < wait) return true;
    if (phase != NPH_HELD && elapsed > 250000u) return false;
    switch (phase) {
    case NPH_HELD:
        if (!io->reset(true)) return false;
        next(NPH_RELEASE, b->now_us(b->ctx), 50000);
        break;
    case NPH_RELEASE:
        if (!io->reset(false)) return false;
        next(NPH_ID,b->now_us(b->ctx),50000);
        break;
    case NPH_ID:
        if (!down_check_id(b)) return false;
        next(NPH_RESET, now, 0);
        break;
    case NPH_RESET:
        if (!write_pmw(b,0x3a,0x5a)) return false;
        next(NPH_FLUSH,b->now_us(b->ctx),50000);
        break;
    case NPH_FLUSH:
        if (!down_pmw_reset_read(b,(uint8_t)(2+index))) return false;
        if (++index == 5) next(NPH_PROFILE,b->now_us(b->ctx),1000);
        break;
    case NPH_PROFILE:
        if (!write_pmw(b,optical_init[index][0],optical_init[index][1])) return false;
        ++index;
        changed = b->now_us(b->ctx);
        wait = index==PMW_WAIT_AT ? 100000 : 0;
        if (index == sizeof(optical_init)/sizeof(*optical_init)) next(NPH_CHECK,changed,0);
        break;
    case NPH_CHECK:
        if (!down_check_id(b)) return false;
        next(NPH_TOF_BOOT,now,0);
        break;
    case NPH_TOF_BOOT:
        if (!io->read(0xe5,r,1)) return false;
        if (r[0]==1) next(NPH_TOF_ID,now,0);
        break;
    case NPH_TOF_ID:
        if (!io->read(0x10f,r,2) || r[0]!=0xea || r[1]!=0xcc) return false;
        next(NPH_TOF_CONFIG,now,0);
        break;
    case NPH_TOF_CONFIG: {
        const uint16_t reg=0x2d+index;
        const uint8_t mode=(reg==0x2e || reg==0x2f) ? 1 : 0;
        if (!io->write(reg,range_init[index] | mode)) return false;
        changed=now;
        if (++index==sizeof(range_init)) next(NPH_PRIME,now,0);
        break;
    }
    case NPH_PRIME: case NPH_START:
        if (!io->write(0x87,0x40)) return false;
        next(phase==NPH_PRIME ? NPH_FIRST : NPH_POLL,now,0);
        break;
    case NPH_FIRST: case NPH_POLL:
        /* Config 0x30 bit 4 clear. Ready is active high. */
        if (!io->read(0x31,r,1) || r[0]==0xff) return false;
        if (r[0]&1) {
            first_ready=b->now_us(b->ctx);
            next(phase==NPH_FIRST ? NPH_ACK : NPH_STATUS,first_ready,0);
        }
        break;
    case NPH_ACK: case NPH_STOP: case NPH_VHV: case NPH_TEMPERATURE: {
        static const uint8_t finish[][2]={{0x86,1},{0x87,0},{8,9},{0xb,0}};
        const uint8_t *entry=finish[phase-NPH_ACK];
        if (!io->write(entry[0],entry[1])) return false;
        next((enum boot_phase)(phase+1),now,0);
        break;
    }
    case NPH_STATUS:
        /* VL53L1X range status through the low range byte. Do not
           combine a previous tick's status with a new distance. */
        if (!io->read(0x89,r,NURON_RANGE_BYTES)) return false;
        field=r[0]&31;
        stream_count=r[0x8b-0x89];
        candidate=(uint16_t)(256u*r[0x96-0x89]+r[0x97-0x89]);
        next(NPH_CLEAR,now,0);
        break;
    case NPH_CLEAR:
        if (!io->write(0x86,1)) return false;
        nuronSamples.raw_status=field;
        /* ST marks the first result (stream zero) as lacking the wraparound
           check. A repeated count after a clear is the same observation. */
        if (field==9 && stream_count && stream_count!=last_cleared_stream &&
            candidate && candidate!=UINT16_MAX &&
            b->now_us(b->ctx)-first_ready<=50000u) {
            nuronSamples.ready_us=first_ready;
            nuronSamples.range_mm=candidate;
            nuronSamples.range_report=true;
            ++nuronSamples.ranges;
        }
        last_cleared_stream=stream_count;
        next(NPH_POLL,now,0);
        break;
    default: return false;
    }
    return true;
}

void nuronSampleTick(const nuron_transport *io, bool armed)
{
    /* Failed starts latch until a cold restart. Arming permanently revokes
       this bench-only session. Never initiate bus work while armed. */
    const uint32_t ranges=nuronSamples.ranges, motions=nuronSamples.motions;
    nuronSamples=(nuron_observations){.ranges=ranges,.motions=motions};
    if (armed || phase==NPH_ARM_HOLD) phase=NPH_ARM_HOLD;
    if (phase==NPH_ARM_HOLD || phase==NPH_BUS_FAULT) {
        nuronSamples.phase=phase;
        return;
    }
    if (!io || !io->reset || !io->read || !io->write || !io->spi.claim ||
        !io->spi.exchange || !io->spi.release || !io->spi.wait_us || !io->spi.now_us) {
        nuronSamples.phase=phase=NPH_BUS_FAULT;
        return;
    }
    uint32_t now=io->spi.now_us(io->spi.ctx);
    nuronSamples.observed_us=now;
    const bool failed = !service(io,now);
    if (!failed && phase>=NPH_POLL && phase<=NPH_CLEAR) {
        if (down_poll_flow(&optical,&io->spi)) {
            nuronSamples.motion_report=true;
            nuronSamples.flow_us=optical.flow_end_us;
            nuronSamples.interval_us=optical.interval_us;
            nuronSamples.dx=optical.dx;
            nuronSamples.dy=optical.dy;
            nuronSamples.quality=optical.quality;
            ++nuronSamples.motions;
        }
    }
    if (failed) phase=NPH_BUS_FAULT;
    nuronSamples.phase=phase;
}
