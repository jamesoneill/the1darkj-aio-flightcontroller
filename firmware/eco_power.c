#include "eco_power.h"

eco_outputs_t eco_power_decide(const eco_inputs_t *in)
{
    /* Unknown input => safe AI off; do not interrupt flight or FPV power. */
    eco_outputs_t out = {
        .flight_power_enabled = true,
        .receiver_power_enabled = true,
        .down_sensors_enabled = true,
        .pilot_video_enabled = true,
        .ai_sequencer_request = false,
        .decoder_capturing = false,
        .gps_mode = ECO_GPS_IDLE
    };
    if (!in) return out;
    /* GPS idle/profile change is only allowable when not required by an
       armed outdoor flight. Hardware and Betaflight must approve the mode. */
    if (in->outdoor_gps_required)
        out.gps_mode = ECO_GPS_TRACK;
    /* AI must not be required for stabilisation or pilot-video availability. */
    out.ai_sequencer_request = in->ai_mission_requested && in->receiver_healthy
                           && in->battery_ok;
    /* The sequencer must confirm rail quality, and the N6 must confirm boot.
       Capture/decoder must have high-impedance isolation when AI is off. */
    out.decoder_capturing = out.ai_sequencer_request
                            && in->ai_rail_power_good && in->ai_boot_ready;
    return out;
}
