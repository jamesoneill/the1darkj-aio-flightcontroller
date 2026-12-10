#include "flow_velocity.h"
#include <math.h>

flow_config_t flow_default_config(void) {
    flow_config_t c = {
        .counts_per_rad_x = 1000.0f, /* DUMMY for tests: bench calibration mandatory */
        .counts_per_rad_y = 1000.0f,
        .sign_x = 1.0f, .sign_y = 1.0f,
        .min_height_m = 0.08f, .max_height_m = 3.0f,
        .max_abs_speed_mps = 5.0f,
        .min_dt_us = 5000U, .max_dt_us = 100000U,
        .min_quality = 30U
    };
    return c;
}

static bool ok_positive(float x) { return isfinite(x) && x > 0.0f; }

flow_estimate_t flow_estimate_ground_speed(const flow_config_t *c, const flow_sample_t *s) {
    const flow_estimate_t invalid = {false, 0.0f, 0.0f};
    if (!c || !s || !s->flow_valid || !s->range_valid || !s->gyro_valid || !s->synchronous_sample) return invalid;
    if (!ok_positive(c->counts_per_rad_x) || !ok_positive(c->counts_per_rad_y) ||
        !ok_positive(c->max_abs_speed_mps) || !ok_positive(c->max_height_m) ||
        !ok_positive(c->min_height_m) || c->min_height_m >= c->max_height_m ||
        (c->sign_x != 1.0f && c->sign_x != -1.0f) ||
        (c->sign_y != 1.0f && c->sign_y != -1.0f)) return invalid;
    if (s->integration_dt_us < c->min_dt_us || s->integration_dt_us > c->max_dt_us ||
        s->integration_dt_us == 0 || s->quality < c->min_quality ||
        !isfinite(s->height_m) || s->height_m < c->min_height_m || s->height_m > c->max_height_m ||
        !isfinite(s->gyro_x_rad_s) || !isfinite(s->gyro_y_rad_s)) return invalid;
    float dt = (float)s->integration_dt_us * 0.000001f;
    float flow_x = ((float)s->delta_x_counts / c->counts_per_rad_x) / dt;
    float flow_y = ((float)s->delta_y_counts / c->counts_per_rad_y) / dt;
    /* Gyro terms are assumed transformed/aligned to optical axes by caller. */
    float vx = (c->sign_x * flow_x - s->gyro_x_rad_s) * s->height_m;
    float vy = (c->sign_y * flow_y - s->gyro_y_rad_s) * s->height_m;
    if (!isfinite(vx) || !isfinite(vy) || fabsf(vx) > c->max_abs_speed_mps || fabsf(vy) > c->max_abs_speed_mps) return invalid;
    const flow_estimate_t result = {true, vx, vy};
    return result;
}
