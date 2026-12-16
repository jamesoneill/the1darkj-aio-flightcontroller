#include "stream.h"

/* Never advance startup from a data callback. Revalidate authorisation and
 * freshness before publishing statistics, even after a successful parse.
 * Poll tvp_step independently when no data arrives. A CPU stall still needs
 * an independent hardware cutoff. No camera or flight control occurs here. */
bool tvp_inspect_line(tvp_stream *s, const uint8_t *bytes, size_t n,
                      uint64_t captured_us, uint32_t max_age_us, line_statistics *out)
{
    if (out) *out = (line_statistics){0};
    if (!s || s->decoder.stage != TVP_STREAM_REQUESTED) return false;
    tvp_start *d = &s->decoder;
    if (tvp_step(d) != TVP_STREAM_REQUESTED || !out || !max_age_us ||
        captured_us <= d->mark_us || captured_us <= s->last_capture_us ||
        captured_us > d->last_us || d->last_us - captured_us > max_age_us) return false;
    /* Consume this frame time even on malformed input. A corrupt line cannot
     * be replayed as a fresh observation. Keep 64-bit time across 32-bit wrap. */
    s->last_capture_us = captured_us;
    line_statistics line;
    const bool valid = bt656_inspect(bytes, n, (uint32_t)captured_us, &line);
    if (tvp_step(d) != TVP_STREAM_REQUESTED || !valid ||
        d->last_us - captured_us > max_age_us) return false;
    *out = line;
    return true;
}
