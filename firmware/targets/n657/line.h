#ifndef WHOOP_BT656_LINE_H
#define WHOOP_BT656_LINE_H
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
enum { LUMA_COUNT = 720, ACTIVE_LINE_BYTES = LUMA_COUNT * 2 + 8 };

typedef struct {
    uint32_t when_us;
    uint32_t luma_sum;
    uint32_t horizontal_variation;
    bool second_field;
    bool valid;
} line_statistics;

/* A complete uncropped SAV + 720 Cb/Y/Cr/Y sample pairs + EAV interval.
 * The caller must transfer ownership after capture, before DMA reuse.
 * The end marker can already describe the next field or vertical blank.
 */
bool bt656_inspect(const uint8_t *bytes, size_t n, uint32_t when_us, line_statistics *out);
#endif
