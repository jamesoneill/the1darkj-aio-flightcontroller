#ifndef WHOOP_DOWN_ACQUIRE_H
#define WHOOP_DOWN_ACQUIRE_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include "flow_velocity.h"

/* Post-startup bus adapters. Each function must complete within a separately
 * proven bound. No retries, waits for a free bus, or assumed calibration.
 * claim reserves SPI2 exclusively and asserts select with the PMW clock mode.
 * release deasserts select and restores the previous bus settings. */
typedef struct {
    void *ctx;
    bool (*claim)(void *, uint32_t max_hz);
    size_t (*exchange)(void *, const uint8_t *tx, uint8_t *rx, size_t count);
    bool (*wait_us)(void *, unsigned);
    void (*release)(void *);
    uint32_t (*now_us)(void *);
} pmw_bus;

/* VL53L1X ULD adapters must preserve status zero as success and implement
 * finite transactions. Never start ranging or change XSHUT on a poll. */
typedef struct {
    uint16_t dev;
    int (*ready)(uint16_t, uint8_t *);
    int (*status)(uint16_t, uint8_t *);
    int (*distance_mm)(uint16_t, uint16_t *);
    int (*clear)(uint16_t);
} tof_uld;

typedef struct {
    uint32_t flow_end_us, interval_us, range_us;
    int16_t dx, dy;
    uint16_t range_mm;
    uint8_t quality, field_status;
    bool baseline, flow_valid, range_valid;
} down_state;

typedef struct {
    uint32_t window_start_us, window_end_us;
    float gyro_x_rad_s, gyro_y_rad_s, tilt_cosine;
    bool calibrated;
} down_alignment;

bool down_pmw_reset_read(const pmw_bus *bus, uint8_t reg);
bool down_check_id(const pmw_bus *bus);
bool down_poll_flow(down_state *state, const pmw_bus *bus);
bool down_poll_range(down_state *state, const tof_uld *uld, uint32_t sample_us);
flow_estimate_t down_estimate(const down_state *state, const flow_config_t *calibration,
                              const down_alignment *alignment, uint32_t now_us,
                              uint32_t max_age_us, uint32_t max_skew_us);
#endif
