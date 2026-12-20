#ifndef AI_SEQUENCE_H
#define AI_SEQUENCE_H
#include <stdbool.h>
#include <stdint.h>
/* Host-side contract only. Physical power supervisors must enforce ordering
 * independently of firmware, including loss of battery or FC execution. */
typedef enum {
    AI_OFF, AI_MAIN, AI_AUX, AI_RUN, AI_DRAIN, AI_LOCK,
    AI_PRIMARY_DECAY  /* Both groups off. Wait for MAIN/AON discharge before rearming. */
} ai_phase;
typedef struct { bool request, battery_ok, receiver_ok, main_good, aon_good,
    pwr_on, aux_good, core_good, boot_ready, aux_core_discharged,
    main_aon_discharged, timeout, clear_fault; } ai_sample;
typedef struct { ai_phase phase; bool fault; } ai_sequence;
typedef struct { bool main_enable, aux_enable, interface_enable, application_inhibited; } ai_command;
ai_command ai_sequence_step(ai_sequence *s, ai_sample i);
#endif
