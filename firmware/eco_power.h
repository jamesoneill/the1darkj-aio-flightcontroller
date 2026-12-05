/*
 * the1darkj WHOOP AIO - Rev A8 energy policy contract (HOST-TESTED ONLY)
 * No MCU drivers / GPIO or actual STM32N6 power sequencer is implemented here.
 * Keep pilot video, RF receiver, flight MCU and downward sensors independent.
 * Source intended as an integration interface with hardware safety requirements.
 */
#ifndef THE1DARKJ_ECO_POWER_H
#define THE1DARKJ_ECO_POWER_H
#include <stdbool.h>
#include <stdint.h>

typedef enum {
    ECO_GPS_IDLE = 0,       /* Do not assume GPS acquisition remains current. */
    ECO_GPS_TRACK = 1       /* Normal outdoor tracking when GPS is used to fly. */
} eco_gps_mode_t;

typedef struct {
    bool receiver_healthy;
    bool battery_ok;
    bool ai_mission_requested;
    bool ai_rail_power_good;
    bool ai_boot_ready;
    bool outdoor_gps_required;
    bool motors_armed;
} eco_inputs_t;

typedef struct {
    bool flight_power_enabled;
    bool receiver_power_enabled;
    bool down_sensors_enabled;
    bool pilot_video_enabled;
    bool ai_sequencer_request;  /* HIGH means REQUEST ENABLE, not a raw rail GPIO. */
    bool decoder_capturing;     /* Only valid when AI supply/boot is settled. */
    eco_gps_mode_t gps_mode;
} eco_outputs_t;

eco_outputs_t eco_power_decide(const eco_inputs_t *inputs);
#endif
