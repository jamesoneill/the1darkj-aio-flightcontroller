/* SPDX-License-Identifier: MIT
 * No motor, arming, navigation, pilot video or AI output. */
#include "down_task.h"

#if defined(__FAST_MATH__) || __FINITE_MATH_ONLY__
#error "Acquisition requires IEEE checks"
#endif

static const nuron_inputs *source;
static down_state state;
static bool identified;
volatile nuron_diagnostic nuronDownLog;

static void invalidate(void)
{
    identified = false;
    state = (down_state){0};
}

void nuronDownBind(const nuron_inputs *inputs)
{
    invalidate();
    source = inputs; /* static immutable lifetime, never from an ISR */
    nuronDownLog = (nuron_diagnostic){0};
}

void nuronDownTask(uint32_t now, bool armed)
{
    const nuron_inputs *s = source;
    nuronDownLog.estimate = (flow_estimate_t){0};
    nuronDownLog.sample_us = 0;
    if (armed || !s || !s->range_stamp || !s->align || !s->optical.now_us ||
        !s->max_age_us || s->max_age_us > INT32_MAX || s->max_skew_us > s->max_age_us) {
        invalidate();
        nuronDownLog.result = armed ? NURON_ARMED : NURON_OFF;
        return;
    }
    ++nuronDownLog.attempts;
    if (!identified) {
        identified = down_check_id(&s->optical);
        nuronDownLog.result = NURON_ID;
        return;
    }
    nuronDownLog.result = NURON_FLOW;
    if (!down_poll_flow(&state,&s->optical)) return;
    nuronDownLog.result = NURON_RANGE;
    uint32_t sample = 0;
    if (!s->range_stamp(&sample) || !down_poll_range(&state,&s->range,sample)) return;
    nuronDownLog.result = NURON_SYNC;
    down_alignment a = {0};
    if (!s->align(state.flow_end_us-state.interval_us,state.flow_end_us,&a)) return;
    const uint32_t done = s->optical.now_us(s->optical.ctx);
    if (done-now > s->max_age_us || done-state.flow_end_us > done-now) return;
    nuronDownLog.result = NURON_ESTIMATE;
    const flow_estimate_t estimate = down_estimate(&state,&s->calibration,&a,done,
                                                  s->max_age_us,s->max_skew_us);
    if (!estimate.valid) return;
    nuronDownLog.estimate = estimate;
    nuronDownLog.sample_us = state.flow_end_us;
    nuronDownLog.result = NURON_VALID;
    ++nuronDownLog.accepted;
}
