#include "tvp5150_start.h"

/* TI SLES209E tables 3-5, 3-8, 3-9, 3-11 and section 5.1.
 * 2 ms low also meets the longer pulse in SLEA108 section 2. */
enum { ADDRESS = 0x5c, SETTLE_US = 20000, RESET_US = 2000, QUIET_US = 200 };

/* Check authorisation after sampling time. A latch can trip in the timer
 * callback itself. Keep the transition epoch separate from the last sample. */
static bool sample(tvp_start *s) {
    const bool low = s->stage == TVP_RESET_LOW;
    if (!s->io.permit(s->io.ctx, low)) return false;
    const uint64_t now = s->io.us(s->io.ctx);
    if (now < s->last_us || !s->io.permit(s->io.ctx, low))
        return false;
    s->last_us = now;
    return true;
}

static tvp_stage release(tvp_start *s, tvp_stage result) {
    /* Always attempt both gate releases, even after a failed readback.
     * PDN is never driven by this driver. No I2C transaction on failure. */
    const bool clock_ok = s->io.clock(s->io.ctx, false);
    const bool tap_ok = s->io.tap(s->io.ctx, false);
    const bool reset_ok = s->io.reset(s->io.ctx, false);
    s->stage = clock_ok && tap_ok && reset_ok ? result : TVP_FAULT;
    return s->stage;
}

tvp_stage tvp_stop(tvp_start *s) {
    if (!s) return TVP_FAULT;
    if (s->stage == TVP_OFF || s->stage == TVP_STOPPED) return s->stage;
    /* Orderly stop only. Release both external paths before attempting bus access.
     * After a stream write, request YOUT high impedance and verify TVPOE low.
     * Keep SCLK on at the decoder per SLES209E table 3-13. Do not wait for I2C
     * on lost permit. Isolation must also be effective without this software. */
    const bool configured = s->stage == TVP_VERIFY || s->stage == TVP_VDPOE ||
                            s->stage == TVP_UNGATE ||
                            s->stage == TVP_STREAM_REQUESTED;
    if (release(s, s->stage == TVP_FAULT ? TVP_FAULT : TVP_STOPPED) == TVP_FAULT)
        return TVP_FAULT;
    /* Early cancellation must also latch an invalid permit or clock. */
    if (!sample(s)) {
        s->stage = TVP_FAULT;
        return TVP_FAULT;
    }
    if (!configured) return s->stage;
    tvp_start_io *io = &s->io;
    void *ctx = io->ctx;
    uint8_t value = 0;
    if (!io->write(ctx, ADDRESS, 0x03, 0x01) ||
        !sample(s) || !io->read(ctx, ADDRESS, 0x03, &value) ||
        value != 0x01 || !sample(s)) {
        s->stage = TVP_FAULT;
        return TVP_FAULT;
    }
    s->data_disable_verified = true;
    return TVP_STOPPED;
}

tvp_stage tvp_begin(tvp_start *s, const tvp_start_io *io) {
    if (!s) return TVP_FAULT;
    if (s->stage != TVP_OFF) return s->stage;
    if (!io || !io->permit || !io->clock || !io->tap || !io->reset ||
        !io->read || !io->write || !io->us) return TVP_FAULT;
    s->io = *io;
    if (release(s, TVP_SETTLE) == TVP_FAULT) return TVP_FAULT;
    if (!sample(s)) return release(s, TVP_FAULT);
    s->mark_us = s->last_us;
    return s->stage;
}

tvp_stage tvp_step(tvp_start *s) {
    if (!s) return TVP_FAULT;
    if (s->stage == TVP_OFF || s->stage == TVP_FAULT || s->stage == TVP_STOPPED)
        return s->stage;
    tvp_start_io *io = &s->io;
    void *ctx = io->ctx;
    if (!sample(s)) return release(s, TVP_FAULT);
    const bool was_streaming = s->stage == TVP_STREAM_REQUESTED;
    const uint64_t elapsed = s->last_us - s->mark_us;
    uint8_t value = 0;
    switch (s->stage) {
    case TVP_SETTLE:
        if (elapsed < SETTLE_US) return s->stage;
        if (!io->reset(ctx, true)) goto fault;
        s->stage = TVP_RESET_LOW;
        break;
    case TVP_RESET_LOW:
        if (elapsed < RESET_US) return s->stage;
        if (!io->reset(ctx, false)) goto fault;
        s->stage = TVP_QUIET;
        break;
    case TVP_QUIET:
        if (elapsed < QUIET_US) return s->stage;
        s->stage = TVP_ID_HI;
        break;
    case TVP_ID_HI:
        if (!io->read(ctx, ADDRESS, 0x80, &value) || value != 0x51) goto fault;
        s->stage = TVP_ID_LO;
        break;
    case TVP_ID_LO:
        if (!io->read(ctx, ADDRESS, 0x81, &value) || value != 0x50) goto fault;
        s->stage = TVP_CONNECT;
        break;
    case TVP_CONNECT:
        if (!io->tap(ctx, true)) goto fault;
        s->stage = TVP_CONFIGURE;
        break;
    case TVP_CONFIGURE:
        /* AIP1A, BT.656 embedded sync. Leave discrete sync outputs disabled. */
        if (!io->write(ctx, ADDRESS, 0x03, 0x09)) goto fault;
        s->stage = TVP_VERIFY;
        break;
    case TVP_VERIFY:
        if (!io->read(ctx, ADDRESS, 0x03, &value) || value != 0x09) goto fault;
        s->stage = TVP_VDPOE;
        break;
    case TVP_VDPOE:
        /* SLES209E Table 3-13 also requires C2h bit 2. Never infer it from
         * the POR default or overwrite unrelated interrupt controls. */
        if (!io->read(ctx, ADDRESS, 0xc2, &value) || !(value & 0x04)) goto fault;
        s->stage = TVP_UNGATE;
        break;
    case TVP_UNGATE:
        if (!io->clock(ctx, true)) goto fault;
        s->stage = TVP_STREAM_REQUESTED;
        break;
    case TVP_STREAM_REQUESTED:
        break;
    default:
        goto fault;
    }
    if (!sample(s)) goto fault;
    /* Preserve the confirmed stream epoch for buffer ownership checks. */
    if (!was_streaming)
        s->mark_us = s->last_us;
    return s->stage;
fault:
    return release(s, TVP_FAULT);
}
