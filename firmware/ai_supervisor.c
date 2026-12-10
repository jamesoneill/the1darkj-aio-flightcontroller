#include "ai_supervisor.h"

void ai_supervisor_init(ai_supervisor_t *sup) {
    if (!sup) return;
    sup->state=AI_SUP_OFF;
    sup->enter_ms=0u;
    sup->stable_since_ms=0u;
    sup->stable_observed=false;
}

static void enter(ai_supervisor_t *sup, ai_supervisor_state_t state, uint32_t t) {
    sup->state=state;
    sup->enter_ms=t;
    sup->stable_observed=false;
}

ai_supervisor_outputs_t ai_supervisor_step(ai_supervisor_t *sup,
                                           const ai_supervisor_inputs_t *in) {
    ai_supervisor_outputs_t out={false,false,true,AI_SUP_FAULT};
    if (!sup || !in) return out;
    /* The supervisor can only request the dedicated AI sequencer; it never
       touches Betaflight, ELRS, sensor or pilot-video supplies. */
    if (sup->state==AI_SUP_FAULT) {
        /* Require operator-side mission request to clear before retrying.
           A persisting overcurrent or bad battery still forbids restart. */
        if (!in->mission_requested && !in->overcurrent_fault && in->battery_ok)
            enter(sup,AI_SUP_OFF,in->now_ms);
    } else if (!in->mission_requested) {
        enter(sup,AI_SUP_OFF,in->now_ms);
    } else if (!in->battery_ok || !in->receiver_healthy || in->overcurrent_fault) {
        enter(sup,AI_SUP_FAULT,in->now_ms);
    } else if (sup->state==AI_SUP_OFF) {
        enter(sup,AI_SUP_STARTING,in->now_ms);
    } else if (sup->state==AI_SUP_STARTING) {
        /* Unsigned subtraction tolerates normal uint32 clock wrap.
           Integrator must call frequently enough to avoid ambiguous wrap. */
        if ((uint32_t)(in->now_ms-sup->enter_ms)>AI_SUP_START_TIMEOUT_MS) {
            enter(sup,AI_SUP_FAULT,in->now_ms);
        } else if (in->rails_power_good && in->processor_boot_ready &&
                   in->processor_heartbeat_fresh) {
            if (!sup->stable_observed) {
                sup->stable_since_ms=in->now_ms;
                sup->stable_observed=true;
            } else if ((uint32_t)(in->now_ms-sup->stable_since_ms)>=AI_SUP_READY_STABLE_MS) {
                enter(sup,AI_SUP_READY,in->now_ms);
            }
        } else {
            sup->stable_observed=false;
        }
    } else if (sup->state==AI_SUP_READY) {
        /* Loss of rail-good / boot / fresh heartbeat halts AI requests now.
           Fault remains latched until the mission request is deasserted. */
        if (!in->rails_power_good || !in->processor_boot_ready ||
            !in->processor_heartbeat_fresh)
            enter(sup,AI_SUP_FAULT,in->now_ms);
    } else {
        enter(sup,AI_SUP_FAULT,in->now_ms);
    }
    out.state=sup->state;
    out.fault_latched=(sup->state==AI_SUP_FAULT);
    out.request_ai_sequencer=(sup->state==AI_SUP_STARTING || sup->state==AI_SUP_READY);
    out.allow_video_decode=(sup->state==AI_SUP_READY && in->rails_power_good &&
                            in->processor_boot_ready && in->processor_heartbeat_fresh);
    return out;
}
