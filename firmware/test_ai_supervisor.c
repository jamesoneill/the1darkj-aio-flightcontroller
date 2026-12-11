#include "ai_supervisor.h"
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
static ai_supervisor_inputs_t valid(uint32_t now) {
    ai_supervisor_inputs_t in={0};
    in.mission_requested=true; in.receiver_healthy=true; in.battery_ok=true;
    in.rails_power_good=true; in.processor_boot_ready=true;
    in.processor_heartbeat_fresh=true;in.now_ms=now;
    return in;
}
#define STEP(t) do { in.now_ms=(t);o=ai_supervisor_step(&s,&in); } while(0)
static void normal_and_faults(void) {
    ai_supervisor_t s;ai_supervisor_init(&s);
    ai_supervisor_inputs_t in=valid(1);ai_supervisor_outputs_t o;
    STEP(1); assert(o.state==AI_SUP_STARTING && o.request_ai_sequencer && !o.allow_video_decode);
    STEP(2);assert(!o.allow_video_decode);
    STEP(51);assert(!o.allow_video_decode);
    STEP(52);assert(o.state==AI_SUP_READY && o.allow_video_decode);
    in.processor_heartbeat_fresh=false;
    STEP(53);assert(o.fault_latched && !o.request_ai_sequencer && !o.allow_video_decode);
    in.processor_heartbeat_fresh=true;
    STEP(100);assert(o.fault_latched); /* Cannot auto-restart after a fault. */
    in.mission_requested=false;
    STEP(101);assert(o.state==AI_SUP_OFF);
    in.mission_requested=true;
    STEP(102);assert(o.state==AI_SUP_STARTING);
    in.overcurrent_fault=true;
    STEP(103);assert(o.fault_latched && !o.request_ai_sequencer);
    in.mission_requested=false;
    STEP(104);assert(o.fault_latched); /* Fault persists until current is safe. */
    in.overcurrent_fault=false;
    STEP(105);assert(o.state==AI_SUP_OFF);
    in.mission_requested=true;
    in.receiver_healthy=false;
    STEP(106);assert(o.state==AI_SUP_FAULT && !o.allow_video_decode);
    in.mission_requested=false;
    STEP(107);assert(o.state==AI_SUP_OFF);
}
static void timing_and_glitches(void) {
    ai_supervisor_t s;ai_supervisor_init(&s);
    ai_supervisor_inputs_t in=valid(0);ai_supervisor_outputs_t o;
    STEP(0);assert(o.state==AI_SUP_STARTING);
    in.rails_power_good=false;
    STEP(1);assert(o.state==AI_SUP_STARTING && !o.allow_video_decode);
    in.rails_power_good=true;
    STEP(30);assert(!o.allow_video_decode);
    STEP(79);assert(!o.allow_video_decode);
    STEP(80);assert(o.allow_video_decode);
    in.rails_power_good=false;
    STEP(81);assert(o.fault_latched && !o.allow_video_decode);
    ai_supervisor_init(&s);
    in=valid(100);
    in.processor_boot_ready=false;
    STEP(100);assert(o.state==AI_SUP_STARTING);
    STEP(2101);assert(o.fault_latched && !o.request_ai_sequencer);
}
static void wraparound(void) {
    ai_supervisor_t s;ai_supervisor_init(&s);
    ai_supervisor_inputs_t in=valid(UINT32_MAX-30u);ai_supervisor_outputs_t o;
    STEP(UINT32_MAX-30u);assert(o.state==AI_SUP_STARTING);
    STEP(UINT32_MAX-20u);assert(!o.allow_video_decode);
    STEP(30u);assert(o.state==AI_SUP_READY && o.allow_video_decode);
}
int main(void) {
    ai_supervisor_outputs_t o=ai_supervisor_step(NULL,NULL);
    assert(o.state==AI_SUP_FAULT && !o.allow_video_decode && !o.request_ai_sequencer);
    normal_and_faults();timing_and_glitches();wraparound();
    puts("AI supervisor: startup/ready stability, brownout/overcurrent/heartbeat latch, timeout and wraparound PASS");
    return 0;
}
