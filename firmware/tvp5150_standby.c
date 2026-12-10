#include "tvp5150_standby.h"
#include <stddef.h>
/* TI SLEA108 section 2, procedure 1: control/clock active, data disabled.
 * Decoder-side data pins need defined levels; adapter must enforce this. */
static const uint8_t sequence[][2] = {
    {0x21,0x51},{0x22,0x50},{0x23,0xff},{0x24,0x04},
    {0x21,0xc8},{0x22,0xc8},{0x23,0x17},{0x24,0x06},
    {0x0f,0x0a},{0x03,0x25}
};
tvp5150_standby_result tvp5150_enter_standby(const tvp5150_standby_io *io) {
    if (!io || !io->ready || !io->write || !io->idle_wait || !io->assert_pdn ||
        !io->ready(io->ctx)) return TVP_STANDBY_REJECTED;
    for (size_t n=0;n<sizeof sequence/sizeof sequence[0];++n) {
        if (!io->ready(io->ctx) || !io->write(io->ctx,sequence[n][0],sequence[n][1]))
            return TVP_STANDBY_INCOMPLETE;
    }
    if (!io->ready(io->ctx) || !io->idle_wait(io->ctx,250u) || !io->ready(io->ctx))
        return TVP_STANDBY_INCOMPLETE;
    return io->assert_pdn(io->ctx) ? TVP_STANDBY_COMMANDED : TVP_STANDBY_INCOMPLETE;
}
