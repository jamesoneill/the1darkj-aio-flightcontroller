/* SPDX-License-Identifier: MIT
 * the1DarkJ Nuron diagnostic task. Single scheduler context only. */
#pragma once
#include "acquire.h"

typedef struct {
    pmw_bus optical;
    tof_uld range;
    flow_config_t calibration;
    uint32_t max_age_us, max_skew_us;
    /* Nonblocking timestamp of a pending range and calibrated gyro integrals.
       Same free-running modulo-32 microsecond clock as optical.now_us. */
    bool (*range_stamp)(uint32_t *sample);
    bool (*align)(uint32_t start, uint32_t end, down_alignment *a);
} nuron_inputs;

typedef enum { NURON_OFF, NURON_ARMED, NURON_ID, NURON_FLOW,
               NURON_RANGE, NURON_SYNC, NURON_ESTIMATE, NURON_VALID } nuron_result;

typedef struct {
    uint32_t attempts, accepted, sample_us;
    flow_estimate_t estimate;
    nuron_result result;
} nuron_diagnostic;

extern volatile nuron_diagnostic nuronDownLog;
void nuronDownTask(uint32_t now_us, bool armed);
void nuronDownBind(const nuron_inputs *inputs);
