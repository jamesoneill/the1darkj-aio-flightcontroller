#ifndef THE1DARKJ_AI_LINK_H
#define THE1DARKJ_AI_LINK_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
/* Offline-tested protocol helper for companion suggestions, NOT Betaflight driver/patch. */
#define AI_LINK_VERSION 1u
#define AI_LINK_MAGIC_0 0xA6u
#define AI_LINK_MAGIC_1 0xC3u
#define AI_LINK_MAX_PAYLOAD 40u
#define AI_LINK_MAX_FRAME (13u + AI_LINK_MAX_PAYLOAD)
#define AI_LINK_MAX_AGE_US 100000u
#define AI_LINK_ADVISORY_TYPE 2u
#define AI_LINK_TELEMETRY_TYPE 1u
#define AI_LINK_LIMIT_MMPS 500  /* unvalidated conservative software proposal */
#define AI_LINK_LIMIT_YAW_MRADPS 500

/* Byte layout: magic[2],version[1],type[1],seq[2] LE,timestamp_us[4] LE,
   payload_size[1], payload[0-40], crc16_ccitt_false[2] LE. */
typedef struct {
    uint8_t type;
    uint16_t seq;
    uint32_t timestamp_us;
    uint8_t payload_size;
    uint8_t payload[AI_LINK_MAX_PAYLOAD];
} ai_link_frame_t;

typedef struct {
    int16_t desired_vx_mmps;
    int16_t desired_vy_mmps;
    int16_t desired_yaw_mradps;
    uint8_t confidence_pct;
} ai_link_advisory_t;

/* Reset replay tracker whenever RC assist is explicitly re-enabled. */
typedef struct {
    bool initialized;
    uint16_t last_sequence;
} ai_link_sequence_tracker_t;

typedef struct {
    bool rc_link_present;
    bool pilot_assist_mode;
    bool armed_by_pilot;
    bool down_range_valid;
    bool optical_flow_valid;
    bool battery_ok;
    bool fc_failsafe_active;
} ai_link_safety_t;

bool ai_link_new_sequence(ai_link_sequence_tracker_t *state, uint16_t seq);
uint16_t ai_link_crc16_ccitt(const uint8_t *data, size_t n);
bool ai_link_encode(const ai_link_frame_t *in, uint8_t *out, size_t capacity, size_t *bytes_written);
bool ai_link_decode(const uint8_t *buf, size_t size, ai_link_frame_t *out);
bool ai_link_accept_advisory(const ai_link_frame_t *frame, uint32_t now_us,
                             const ai_link_safety_t *safety, ai_link_advisory_t *advice);

/* Host-only stateful receive boundary. The FC must poll this every control loop.
 * All functions clear the caller's advice on rejection; no motor authority is
 * granted. Timestamp input remains in the FC's microsecond clock domain.
 * Reset replay state only at initialization or a deliberate pilot session reset,
 * never on packet errors, a companion reboot, or an advisory timeout.
 */
typedef struct {
    ai_link_sequence_tracker_t sequence;
    ai_link_frame_t accepted_frame;
    uint32_t received_at_us;
    bool active;
} ai_link_receiver_t;

void ai_link_receiver_reset(ai_link_receiver_t *state);
bool ai_link_receive_advisory(ai_link_receiver_t *state,
                              const uint8_t *bytes, size_t size, uint32_t now_us,
                              const ai_link_safety_t *safety, ai_link_advisory_t *advice);
bool ai_link_current_advisory(ai_link_receiver_t *state, uint32_t now_us,
                              const ai_link_safety_t *safety, ai_link_advisory_t *advice);
#endif
