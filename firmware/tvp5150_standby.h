#ifndef TVP5150_STANDBY_H
#define TVP5150_STANDBY_H
#include <stdbool.h>
#include <stdint.h>
/* Planned AI-decoder standby only. Never use this as emergency power sequencing.
 * Caller owns the bus and keeps it exclusive throughout, with a qualified board
 * adapter, powered decoder, data-input bias and capture already stopped.
 * Each write returns only after STOP and required device-specific wait. */
typedef struct {
    void *ctx;
    bool (*ready)(void *); /* rails stable, planned shutdown still authorised, bus exclusive and pin bias verified */
    bool (*write)(void *, uint8_t, uint8_t);
    bool (*idle_wait)(void *, uint32_t); /* continuous bus idle for at least requested microseconds */
    bool (*assert_pdn)(void *); /* drive decoder PDN low, not a regulator command */
} tvp5150_standby_io;
typedef enum { TVP_STANDBY_REJECTED, TVP_STANDBY_INCOMPLETE, TVP_STANDBY_COMMANDED } tvp5150_standby_result;
/* INCOMPLETE implies partial decoder configuration is possible; no automatic
 * resume or retry. Reinitialise on stable supply via a separately qualified path.
 * COMMANDED is not proof of current reduction. No effect on rail shutdown. */
tvp5150_standby_result tvp5150_enter_standby(const tvp5150_standby_io *io);
#endif
