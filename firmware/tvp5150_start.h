#ifndef TVP5150_START_H
#define TVP5150_START_H
#include <stdbool.h>
#include <stdint.h>

/* Rev B0 AI-only decoder cold start. This module has no power, pilot-video,
 * motor or flight controller commands. Each adapter callback must complete
 * within a board-qualified deadline or report failure. The system must still
 * shut down in hardware if this task or an adapter hangs. The local timer
 * must be readable during a fault. Hardware must interlock each active edge
 * and bus request because software sampling cannot close that race.
 *
 * Preconditions: cold rails, no retained patch/standby state, boot straps
 * sampled, data inputs high impedance (no pulls), exclusive I2C2, and proven
 * hardware sequencing/interlocks. These remain unverified on the real board.
 * Use a fresh zeroed instance only after a qualified cold restart. */
typedef enum {
    TVP_OFF, TVP_SETTLE, TVP_RESET_LOW, TVP_QUIET, TVP_ID_HI, TVP_ID_LO,
    TVP_CONNECT, TVP_CONFIGURE, TVP_VERIFY, TVP_VDPOE, TVP_UNGATE, TVP_STREAM_REQUESTED,
    TVP_STOPPED, TVP_FAULT
} tvp_stage;

typedef struct {
    void *ctx;
    /* Stable rails, quiet lines, boot complete, PDN high, RESETB at the
     * expected level, and no loss of authorisation since previous call.
     * Latch short faults independently of this polling loop. */
    bool (*permit)(void *, bool reset_low);
    /* True = sink, false = high impedance. No push-pull operation.
     * Confirm the requested level at the pin before returning true. */
    bool (*clock)(void *, bool sink);
    bool (*tap)(void *, bool sink);
    bool (*reset)(void *, bool sink);
    /* Monotonic microseconds, sampled AFTER confirmed transitions. */
    uint64_t (*us)(void *);
    /* Seven-bit device address. Honour clock stretching, STOP and bus free
     * time. No SCL/SDA transitions outside these two callbacks. */
    bool (*read)(void *, uint8_t address, uint8_t reg, uint8_t *value);
    bool (*write)(void *, uint8_t address, uint8_t reg, uint8_t value);
} tvp_start_io;

typedef struct {
    tvp_stage stage;
    uint64_t mark_us;  /* confirmed start of wait or streaming */
    uint64_t last_us;  /* includes polls that did not advance the stage */
    tvp_start_io io;
    /* Register readback only. Never use as rail-off permission. */
    bool data_disable_verified;
} tvp_start;

tvp_stage tvp_begin(tvp_start *s, const tvp_start_io *io);
tvp_stage tvp_step(tvp_start *s);
/* Synchronous orderly stop, only on stable rails. Cold restart required.
 * Permit loss via tvp_step is an emergency release and issues no I2C. */
tvp_stage tvp_stop(tvp_start *s);
#endif
