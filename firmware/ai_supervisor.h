/*
 * the1darkj WHOOP AIO / AI power supervisor — HOST-TESTED CONTRACT ONLY.
 * This does not implement GPIO, regulator hardware, or ST STM32N6 sequencing.
 * Flight control, ELRS, downward ranging and pilot video are NEVER switched here.
 */
#ifndef THE1DARKJ_AI_SUPERVISOR_H
#define THE1DARKJ_AI_SUPERVISOR_H
#include <stdbool.h>
#include <stdint.h>

enum {
    AI_SUP_START_TIMEOUT_MS = 2000u,
    AI_SUP_READY_STABLE_MS = 50u
};

typedef enum {
    AI_SUP_OFF = 0,
    AI_SUP_STARTING,
    AI_SUP_READY,
    AI_SUP_FAULT
} ai_supervisor_state_t;

typedef struct {
    ai_supervisor_state_t state;
    uint32_t enter_ms;
    uint32_t stable_since_ms;
    bool stable_observed;
} ai_supervisor_t;

typedef struct {
    bool mission_requested;
    bool receiver_healthy;
    bool battery_ok;
    bool overcurrent_fault;
    bool rails_power_good;
    bool processor_boot_ready;
    bool processor_heartbeat_fresh; /* Caller verifies heartbeat age independently. */
    uint32_t now_ms;
} ai_supervisor_inputs_t;

typedef struct {
    bool request_ai_sequencer;   /* NOT a direct rail-enable GPIO. */
    bool allow_video_decode;     /* Pilot CVBS path remains separately powered. */
    bool fault_latched;
    ai_supervisor_state_t state;
} ai_supervisor_outputs_t;

void ai_supervisor_init(ai_supervisor_t *supervisor);
ai_supervisor_outputs_t ai_supervisor_step(ai_supervisor_t *supervisor,
                                           const ai_supervisor_inputs_t *inputs);
#endif
