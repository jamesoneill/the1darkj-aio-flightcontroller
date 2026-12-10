/*
 * the1darkj WHOOP AIO Rev A7 - host-testable optical-flow ground velocity estimator.
 * Engineering reference only: not integrated in Betaflight and not safety-rated.
 * Copyright (c) 2026 the1darkj project. SPDX-License-Identifier: MIT
 */
#ifndef THE1DARKJ_FLOW_VELOCITY_H
#define THE1DARKJ_FLOW_VELOCITY_H
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    float counts_per_rad_x; /* calibrate per PMW3901 optics and sensor orientation */
    float counts_per_rad_y;
    float sign_x;           /* +1 or -1 after controlled movement calibration */
    float sign_y;
    float min_height_m;
    float max_height_m;
    float max_abs_speed_mps;
    uint32_t min_dt_us;
    uint32_t max_dt_us;
    uint8_t min_quality;
} flow_config_t;

typedef struct {
    int16_t delta_x_counts;
    int16_t delta_y_counts;
    uint32_t integration_dt_us;
    float height_m;         /* down-facing ToF range; corrected for tilt outside this module */
    float gyro_x_rad_s;     /* angular flow in SAME axes/signs as calibrated optical input */
    float gyro_y_rad_s;
    uint8_t quality;
    bool flow_valid;
    bool range_valid;
    bool gyro_valid;
    bool synchronous_sample;/* range/gyro timestamps correspond to flow sampling window */
} flow_sample_t;

typedef struct {
    bool valid;
    float vx_mps;          /* body-frame; physical axis determined by mounting calibration */
    float vy_mps;
} flow_estimate_t;

flow_config_t flow_default_config(void);
flow_estimate_t flow_estimate_ground_speed(const flow_config_t *cfg, const flow_sample_t *s);
#endif
