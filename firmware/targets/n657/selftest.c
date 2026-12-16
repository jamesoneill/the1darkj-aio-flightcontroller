/* RAM-only Cortex-M55 link exercise using the upstream N657 debug linker map.
 * Synthetic BT.656 fixture, no hardware capture, AI authority or persistent writes.
 */
#include "line.h"
#include "ai_link.h"
unsigned stream_probe(const uint8_t *row, bool revoke);
unsigned vision_probe(const uint8_t *row);
unsigned capture_probe(void);

#ifndef HOST_TEST
/* Reserved by STM32N657XX_RAM.ld's CONFIG_IN_RAM aliases. No NVM accesses. */
uint8_t eepromData[4096];
#endif

static uint8_t row[ACTIVE_LINE_BYTES];
volatile unsigned self_test_code;
static bool rejected(size_t n)
{
    line_statistics a = {.valid = true};
    return !bt656_inspect(row, n, 1, &a) && !a.valid && !a.luma_sum && !a.horizontal_variation;
}

static unsigned exercise(void)
{
    line_statistics a;
    if (bt656_inspect(NULL, sizeof(row), 0, &a) || bt656_inspect(row, sizeof(row), 0, NULL)) return 1;
    row[0] = row[sizeof(row)-4] = 255;
    row[3] = 0x80;
    row[sizeof(row)-1] = 0x9d;
    for (size_t i = 0; i < LUMA_COUNT; i++) {
        row[4+2*i] = 128;
        row[5+2*i] = i < LUMA_COUNT/2 ? 16 : 235;
    }
    if (!bt656_inspect(row, sizeof(row), 42, &a) || !a.valid || a.second_field ||
        a.when_us != 42 || a.luma_sum != 90360 || a.horizontal_variation != 219) return 2;
    for (unsigned i = 0; i < 2; ++i) {
        unsigned result = stream_probe(row, i != 0);
        if (result) return result;
    }
    unsigned visual=vision_probe(row);
    if (visual) return visual;
    unsigned capture=capture_probe();
    if (capture) return capture;
    if (!rejected(sizeof(row)-1) || !rejected(sizeof(row)+1)) return 3;
    for (size_t i = 0; i < 8; i++) {
        const size_t offset = i < 4 ? i : sizeof(row) - 8 + i;
        for (unsigned bit = 0; bit < 8; bit++) {
            row[offset] ^= 1u << bit;
            if (!rejected(sizeof(row))) return 4;
            row[offset] ^= 1u << bit;
        }
    }
    row[3] = 0xab; /* vertical blank */
    if (!rejected(sizeof(row))) return 5;
    row[3] = 0xc7; /* second field */
    row[sizeof(row)-1] = 0xf1; /* EAV with next vertical blank */
    if (!bt656_inspect(row, sizeof(row), 52, &a) || !a.second_field) return 6;
    row[4] = 255;
    if (!rejected(sizeof(row))) return 7;
    row[4] = 128; row[5] = 0;
    if (!rejected(sizeof(row))) return 8;
    return ai_link_crc16_ccitt((const uint8_t *)"123456789", 9) == 0x29b1u ? 0 : 9;
}

int main(void)
{
    self_test_code = exercise();
    return (int)self_test_code;
}
