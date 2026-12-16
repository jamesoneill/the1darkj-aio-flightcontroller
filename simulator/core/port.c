/* Each simulator has its own isolated WebAssembly module instance.
 * Compiling this same file with -DHOST_ORACLE produces a native test oracle. */
#include "ai_link.h"
#include <string.h>
#ifdef HOST_ORACLE
#include <stdio.h>
#include <stdlib.h>
#else
void *memcpy(void *restrict dst, const void *restrict src, size_t n)
{
    unsigned char *d = dst;
    const unsigned char *s = src;
    for (size_t i = 0; i < n; i++) d[i] = s[i];
    return dst;
}
void *memset(void *dst, int value, size_t n)
{
    unsigned char *d = dst;
    for (size_t i = 0; i < n; i++) d[i] = (unsigned char)value;
    return dst;
}
#endif

static ai_link_receiver_t state;
static uint8_t packet[AI_LINK_MAX_FRAME];
static ai_link_advisory_t advice;

uint8_t *buffer(void) { return packet; }
int sequence(void) { return state.sequence.initialized ? (int)state.sequence.last_sequence : -1; }
int forward(void) { return advice.desired_vx_mmps; }
int right(void) { return advice.desired_vy_mmps; }
int yaw(void) { return advice.desired_yaw_mradps; }
int confidence(void) { return advice.confidence_pct; }

int step(uint32_t now, unsigned mask, int size)
{
    const ai_link_safety_t safety = {
        .rc_link_present = (mask & 1u) != 0,
        .pilot_assist_mode = (mask & 2u) != 0,
        .armed_by_pilot = (mask & 4u) != 0,
        .down_range_valid = (mask & 8u) != 0,
        .optical_flow_valid = (mask & 16u) != 0,
        .battery_ok = (mask & 32u) != 0,
        .fc_failsafe_active = (mask & 64u) != 0
    };
    if (size != -1) {
        if (size < 0 || (size_t)size > sizeof(packet)) size = 0;
        ai_link_receive_advisory(&state, packet, (size_t)size, now, &safety, &advice);
    }
    return ai_link_current_advisory(&state, now, &safety, &advice);
}

#ifdef HOST_ORACLE
int main(void)
{
    char hex[2 * AI_LINK_MAX_FRAME + 1];
    unsigned now, mask;
    _Static_assert(AI_LINK_MAX_FRAME == 53, "update oracle input width");
    while (scanf("%u %u %106s", &now, &mask, hex) == 3) {
        int n = -1;
        if (hex[0] != '-') {
            n = 0;
            if (hex[0] != 'x') {
                for (size_t i=0; i < strlen(hex); i+=2) {
                    char pair[3] = {hex[i], hex[i+1], 0};
                    packet[n++] = (uint8_t)strtoul(pair, NULL, 16);
                }
            }
        }
        const int valid = step(now, mask, n);
        printf("%d %d %d %d %d %d\n", valid, sequence(), forward(), right(), yaw(), confidence());
    }
    return ferror(stdin) || ferror(stdout);
}
#endif
