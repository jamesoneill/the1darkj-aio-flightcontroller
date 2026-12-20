#include "ai_sequence.h"
ai_command ai_sequence_step(ai_sequence *s, ai_sample i) {
    ai_command o = { .application_inhibited = true };
    if (!s) return o;
    bool want = i.request && i.battery_ok && i.receiver_ok;
    bool primary = i.main_good && i.aon_good;
    bool secondary = i.aux_good && i.core_good;
    /* An asserted good signal contradicts a discharge indication.  Never
     * start from unknown discharge state or release retained primary power
     * based on inconsistent feedback. Timing/freshness still require hardware. */
    bool drained = i.aux_core_discharged && !i.aux_good && !i.core_good;
    bool primary_drained = i.main_aon_discharged && !i.main_good && !i.aon_good;
    if ((i.aux_core_discharged && !drained) ||
        (i.main_aon_discharged && !primary_drained))
        s->fault = true;
    switch(s->phase) {
    case AI_OFF:
        if (!drained || !primary_drained) { s->fault=true; s->phase=AI_LOCK; }
        else if(want && !s->fault && primary_drained) s->phase=AI_MAIN;
        break;
    case AI_MAIN:
        if(i.timeout) s->fault=true;
        if(!want || s->fault) s->phase=AI_DRAIN;
        else if(primary && i.pwr_on) s->phase=AI_AUX;
        break;
    case AI_AUX:
        if(i.timeout || !primary || !i.pwr_on) s->fault=true;
        if(!want || s->fault) s->phase=AI_DRAIN;
        else if(secondary) s->phase=AI_RUN;
        break;
    case AI_RUN:
        if(!primary || !secondary || !i.pwr_on) s->fault=true;
        if(!want || s->fault) s->phase=AI_DRAIN;
        break;
    case AI_DRAIN:
        if(i.timeout) s->fault=true;
        /* Never use timeout as permission to remove the primary rails. */
        if(drained) s->phase=s->fault?AI_LOCK:AI_PRIMARY_DECAY;
        break;
    case AI_PRIMARY_DECAY:
        /* MAIN/AON may still read good after their enables fall. Keep the
         * outputs off, and require a released request after both groups drain. */
        if (i.timeout || !drained) s->fault = true;
        if (s->fault) s->phase = AI_LOCK;
        else if (primary_drained && !i.request) s->phase = AI_OFF;
        break;
    case AI_LOCK:
        if(i.clear_fault && !i.request && drained && primary_drained) {s->fault=false;s->phase=AI_OFF;}
        break;
    default: s->fault=true;s->phase=AI_LOCK;break;
    }
    o.main_enable = s->phase==AI_MAIN || s->phase==AI_AUX || s->phase==AI_RUN || s->phase==AI_DRAIN;
    o.aux_enable = (s->phase==AI_AUX || s->phase==AI_RUN) && primary && i.pwr_on && want;
    /* NRST is not a PWR_ON prerequisite: this abstract output is an external
       application reset/inhibit, not a direct STM32 NRST connection. */
    o.application_inhibited = !(s->phase==AI_RUN && o.aux_enable && secondary);
    o.interface_enable = !o.application_inhibited && i.boot_ready;
    return o;
}
