#ifndef NURON_STREAM_H
#define NURON_STREAM_H
#include "line.h"
#include "tvp5150_start.h"

/* One zeroed instance per qualified cold start. Single owner. Supply a
 * completed, immutable DMA buffer and its first-byte timestamp on the same
 * monotonic microsecond clock as tvp_start_io.us. Set max_age_us from the
 * caller's latency budget. Expiry is inclusive. No default target budget. */
typedef struct {
    tvp_start decoder;
    uint64_t last_capture_us;
} tvp_stream;

bool tvp_inspect_line(tvp_stream *s, const uint8_t *bytes, size_t n,
                      uint64_t captured_us, uint32_t max_age_us, line_statistics *out);
#endif
