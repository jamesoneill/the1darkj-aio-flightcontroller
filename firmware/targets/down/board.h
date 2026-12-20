/* SPDX-License-Identifier: MIT
 * Motor-null diagnostics only. Samples are raw and carry observation times.
 * Do not present them as synchronized gyro windows or calibrated estimates. */
#pragma once
#include "acquire.h"

enum { NURON_RANGE_BYTES = 0x97 - 0x89 + 1 };

typedef struct {
    pmw_bus spi;
    bool (*reset)(bool hold);
    bool (*read)(uint16_t index, uint8_t *bytes, uint8_t count);
    bool (*write)(uint16_t index, uint8_t byte);
} nuron_transport;

enum boot_phase {
    NPH_HELD, NPH_RELEASE, NPH_ID, NPH_RESET, NPH_FLUSH, NPH_PROFILE, NPH_CHECK, NPH_TOF_BOOT, NPH_TOF_ID,
    NPH_TOF_CONFIG, NPH_PRIME, NPH_FIRST, NPH_ACK, NPH_STOP, NPH_VHV, NPH_TEMPERATURE, NPH_START,
    NPH_POLL, NPH_STATUS, NPH_CLEAR, NPH_BUS_FAULT, NPH_ARM_HOLD
};

typedef struct {
    enum boot_phase phase;
    uint32_t observed_us, flow_us, interval_us, ready_us, ranges, motions;
    uint16_t range_mm;
    int16_t dx, dy;
    uint8_t quality, raw_status;
    bool motion_report, range_report;
} nuron_observations;

extern volatile nuron_observations nuronSamples;
void nuronSampleTick(const nuron_transport *io, bool armed);
