#include "eco_power.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

static void check(const eco_inputs_t *in) {
    eco_outputs_t out=eco_power_decide(in);
    if (!out.flight_power_enabled || !out.receiver_power_enabled ||
        !out.down_sensors_enabled || !out.pilot_video_enabled) abort();
    if (out.decoder_capturing && (!out.ai_sequencer_request ||
        !in || !in->ai_rail_power_good || !in->ai_boot_ready)) abort();
    if (in && out.ai_sequencer_request &&
        (!in->receiver_healthy || !in->battery_ok || !in->ai_mission_requested)) abort();
    if (in && in->outdoor_gps_required && out.gps_mode!=ECO_GPS_TRACK) abort();
}
int main(void) {
    check(NULL);
    /* Exhaustively cover all input truth-table combinations (7 booleans). */
    for(unsigned n=0;n<128;n++) {
        eco_inputs_t in={
            .receiver_healthy=!!(n&1),
            .battery_ok=!!(n&2),
            .ai_mission_requested=!!(n&4),
            .ai_rail_power_good=!!(n&8),
            .ai_boot_ready=!!(n&16),
            .outdoor_gps_required=!!(n&32),
            .motors_armed=!!(n&64)
        };
        check(&in);
    }
    puts("A8 energy control: 128 truth-table cases + NULL fail-quiet case PASS");
    return 0;
}
