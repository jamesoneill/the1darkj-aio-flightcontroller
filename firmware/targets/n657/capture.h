#ifndef NURON_CAPTURE_H
#define NURON_CAPTURE_H
#include "vision.h"

/* One immutable DMA slab per call. Any initial byte alignment is legal.
 * Preserve every timing code. No VBI or ancillary data in this profile.
 * Failure latches until an explicit new start. One owner, no reentrancy. */
enum { BT525_BYTES = 1716, BT625_BYTES = 1728 };
typedef struct {
    nv_metrics field[2];
    uint64_t first_us, end_us;
} nv_pair;
typedef struct {
    tvp_stream *stream;
    uint64_t epoch, last_us, line_us, pair_us;
    uint32_t serial, prefix, max_interval_us, budget_us;
    unsigned width, used, number, search, complete;
    bool active, seen;
    uint8_t bytes[BT625_BYTES+4];
    nv_crop crop;
    nv_metrics metrics[2];
} nv_capture;

bool nv_start(nv_capture *c, tvp_stream *stream, unsigned width,
              uint32_t max_interval_us, uint32_t budget_us);
bool nv_poll(nv_capture *c);
nv_status nv_feed(nv_capture *c, const uint8_t *slab, size_t n, uint32_t serial,
                  uint64_t first_byte_us, bool transfer_ok, nv_pair *out);
#endif
