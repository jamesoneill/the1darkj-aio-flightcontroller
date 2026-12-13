/* TVP5150AM1 SLES209E §3.14 table 3-4. Drop bad sync instead of guessing.
 * ITU-R BT.656-5 §2.4. Chroma is skipped for the local luma workload.
 */
#include "line.h"

static bool marker(const uint8_t *p, unsigned end)
{
    const unsigned word = p[3];
    const unsigned f = (word >> 6) & 1u;
    const unsigned v = (word >> 5) & 1u;
    const unsigned parity = ((v ^ end) << 3) | ((f ^ end) << 2) |
                            ((f ^ v) << 1) | (f ^ v ^ end);
    return p[0] == 255u && !p[1] && !p[2] &&
           word == (128u | (f << 6) | (v << 5) | (end << 4) | parity);
}

bool bt656_inspect(const uint8_t *bytes, size_t n, uint32_t when_us, line_statistics *out)
{
    if (!out) return false;
    *out = (line_statistics){0};
    if (!bytes || n != ACTIVE_LINE_BYTES || !marker(bytes, 0) ||
        (bytes[3] & 32u) || !marker(bytes + n - 4u, 1)) return false;
    unsigned sum = 0, variation = 0, previous = bytes[5];
    for (size_t i = 4; i < n - 4; i += 2) {
        const unsigned chroma = bytes[i], y = bytes[i+1];
        if (!chroma || chroma == 255u || !y || y == 255u) return false;
        sum += y;
        variation += previous > y ? previous - y : y - previous;
        previous = y;
    }
    *out = (line_statistics){when_us, sum, variation, (bytes[3] & 64u) != 0, true};
    return true;
}
