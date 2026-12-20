/* SPDX-License-Identifier: MIT
 * Simulate the physical transport boundaries, including one failed bus
 * operation at each step through the first complete read/clear cycle.
 * Each test invocation is a cold boot. */
#include "board.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint32_t now=UINT32_MAX-99000u, last_command, data_at, writes;
static unsigned op, fail_at, mode, claimed, command, id_checks, starts, clears, config;
static unsigned optical_writes, last_pmw, burst, xfers, step;
static bool held;
static bool ok(void) { return ++op != fail_at; }
static bool reset(bool hold)
{
    assert(hold!=held);
    held=hold;
    return ok();
}
static bool claim(void *ctx,uint32_t hz)
{
    (void)ctx;
    assert(!held && !claimed && hz==2000000);
    if (!ok()) return false;
    claimed=1;
    step=0;
    return true;
}
static bool wait(void *p,unsigned us)
{
    (void)p;
    now+=us;
    return true;
}
static uint32_t clock_us(void *p) {(void)p; return now;}
static void release(void *p)
{
    (void)p;
    assert(claimed);
    claimed=0;
}
static size_t exchange(void *p,const uint8_t *tx,uint8_t *rx,size_t n)
{
    (void)p;
    ++xfers;
    assert(claimed);
    if (!ok()) return 0;
    memset(rx,0,n);
    if (!step++) {
        if (n==2) {
            assert(tx[0]&128);
            if (!optical_writes) assert(tx[0]==0xba && tx[1]==0x5a);
            if (optical_writes==60) assert(now-last_pmw >=100000);
            last_pmw=now;
            ++optical_writes;
            return 2;
        }
        assert(n==1);
        command=tx[0];
        last_command=now;
        return 1;
    }
    assert(now-last_command>=35);
    if (command==0x16) {
        assert(n==12);
        ++burst;
        rx[0]=0x80; rx[2]=0xfd; rx[3]=0xff; rx[4]=5;
        rx[6]=mode==8 ? 0 : 77;
    } else {
        assert(n==1);
        if (command==0x5f) {
            rx[0]=mode==1 ? 0 : 0xb6;
            ++id_checks;
        } else if (!command) rx[0]=0x49;
        else assert(command>=2 && command<=6);
    }
    return n;
}
static bool read_tof(uint16_t reg,uint8_t *r,uint8_t count)
{
    assert(!held && id_checks==2);
    if (!ok()) return false;
    assert(count==(reg==0x89 ? 15 : reg==0x10f ? 2 : 1));
    switch(reg) {
    case 0xe5: r[0]=mode==2 ? 0 : 1; break;
    case 0x10f: r[0]=0xea; r[1]=mode==3 ? 0 : 0xcc; break;
    case 0x31: r[0]=mode==4 ? 0 : 3; data_at=now; break;
    case 0x89:
        memset(r,0xff,count);
        r[0]=mode==5 ? 6 : 0xe9; /* high bits outside RANGE_STATUS */
        if (mode==12) {
            /* Initial, valid, duplicate, rollover, bad status,
               duplicate of that rejected result, then a fresh result. */
            static const uint8_t counts[] = {0, 255, 255, 128, 129, 129, 130};
            assert(clears>=1 && clears<=sizeof(counts));
            r[2]=counts[clears-1];
            if (clears==5) r[0]=6;
        }
        if (mode!=11) {
            r[13]=mode==6 ? 0 : 3;
            r[14]=mode==6 ? 0 : 0xe8;
        }
        break;
    default: assert(0);
    }
    return true;
}
static bool write_tof(uint16_t reg,uint8_t v)
{
    ++writes;
    if (!ok()) return false;
    if (config<91) {
        assert(reg==0x2d+config++);
        if (reg==0x2e || reg==0x2f || reg==0x30) assert(v==1);
        if (reg==0x87) assert(!v);
    } else if (reg==0x87) {
        if (v==0x40) ++starts;
        else assert(!v && starts==1);
    } else if (reg==0x86 && v==1) ++clears;
    else assert((reg==8 && v==9) || (reg==0xb && !v));
    return true;
}

int main(int argc,char **argv)
{
    assert(argc==3);
    mode=atoi(argv[1]);
    fail_at=atoi(argv[2]);
    const nuron_transport io={{NULL,claim,exchange,wait,release,clock_us},reset,read_tof,write_tof};
    unsigned before=0;
    for (int tick=0; tick<360; ++tick) {
        now+=10000;
        if (mode==7 && nuronSamples.phase==NPH_CLEAR) now+=50001;
        const unsigned previous=op;
        nuronSampleTick(mode==9 ? NULL : &io, mode==10);
        assert(!claimed);
        if (nuronSamples.phase==NPH_ARM_HOLD) {
            assert(mode==10 && !op);
            return 0;
        }
        if (nuronSamples.phase==NPH_BUS_FAULT) {
            assert(fail_at || mode==1 || mode==2 || mode==3 || mode==4 || mode==9);
            assert(!nuronSamples.range_report && !nuronSamples.motion_report);
            before=op;
            nuronSampleTick(&io,false);
            assert(op==before && nuronSamples.phase==NPH_BUS_FAULT);
            return 0;
        }
        if (fail_at && previous<fail_at && op>=fail_at) {
            assert(nuronSamples.phase>=NPH_POLL && nuronSamples.phase<=NPH_CLEAR);
            assert(!nuronSamples.motion_report);
            return 0;
        }
        if (mode==12) {
            if (nuronSamples.phase==NPH_POLL && clears>=2) {
                static const unsigned expected_ranges[] = {0, 1, 1, 2, 2, 2, 3};
                unsigned i=clears-2;
                assert(i<sizeof(expected_ranges)/sizeof(expected_ranges[0]));
                assert(nuronSamples.ranges==expected_ranges[i]);
                bool fresh=i && expected_ranges[i]>expected_ranges[i-1];
                assert(nuronSamples.range_report==fresh);
                assert(nuronSamples.range_mm==(fresh ? 1000 : 0));
                assert(nuronSamples.ready_us==(fresh ? data_at : 0));
                if (clears==8) return 0;
            }
            continue;
        }
        if (clears==2) {
            assert(!fail_at && starts==2 && writes==98 && optical_writes==74 && config==91);
            if (mode==5 || mode==6 || mode==7 || mode==11) {
                assert(!nuronSamples.range_report && !nuronSamples.range_mm);
            } else {
                assert(nuronSamples.range_report && nuronSamples.range_mm==1000);
                assert(nuronSamples.ready_us==data_at);
            }
            if (mode==8) assert(!nuronSamples.motion_report);
            else assert(burst>=4 && nuronSamples.motion_report && nuronSamples.dx==-3 &&
                        nuronSamples.dy==5 && nuronSamples.quality==77);
            before=op;
            nuronSampleTick(&io,true);
            assert(op==before && nuronSamples.phase==NPH_ARM_HOLD);
            assert(!nuronSamples.motion_report && !nuronSamples.range_report);
            nuronSampleTick(&io,false);
            assert(op==before && nuronSamples.phase==NPH_ARM_HOLD);
            printf("%u\n",op);
            return 0;
        }
    }
    assert(0 && "startup stalled");
}
