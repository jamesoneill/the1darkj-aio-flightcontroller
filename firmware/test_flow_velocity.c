#include "flow_velocity.h"
#include <math.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>

static int near(float a,float b) { return fabsf(a-b) < 0.0001f; }
int main(void) {
    flow_config_t c = flow_default_config();
    flow_sample_t s = {
        .delta_x_counts = 100, .delta_y_counts = 0, .integration_dt_us = 20000U,
        .height_m = 0.5f, .gyro_x_rad_s = 0, .gyro_y_rad_s = 0,
        .quality = 100, .flow_valid = true, .range_valid = true,
        .gyro_valid = true, .synchronous_sample = true
    };
    flow_estimate_t r = flow_estimate_ground_speed(&c,&s);
    assert(r.valid && near(r.vx_mps,2.5f) && near(r.vy_mps,0));
    s.gyro_x_rad_s=5.0f; r=flow_estimate_ground_speed(&c,&s);
    assert(r.valid && near(r.vx_mps,0));
    s.gyro_x_rad_s=0; s.range_valid=false;
    assert(!flow_estimate_ground_speed(&c,&s).valid); s.range_valid=true;
    s.flow_valid=false; assert(!flow_estimate_ground_speed(&c,&s).valid);s.flow_valid=true;
    s.gyro_valid=false; assert(!flow_estimate_ground_speed(&c,&s).valid);s.gyro_valid=true;
    s.synchronous_sample=false; assert(!flow_estimate_ground_speed(&c,&s).valid);s.synchronous_sample=true;
    s.quality=10; assert(!flow_estimate_ground_speed(&c,&s).valid);s.quality=100;
    s.integration_dt_us=0;assert(!flow_estimate_ground_speed(&c,&s).valid);s.integration_dt_us=20000;
    s.integration_dt_us=150000;assert(!flow_estimate_ground_speed(&c,&s).valid);s.integration_dt_us=20000;
    s.height_m=0.01f;assert(!flow_estimate_ground_speed(&c,&s).valid);s.height_m=0.5f;
    s.height_m=10.0f;assert(!flow_estimate_ground_speed(&c,&s).valid);s.height_m=0.5f;
    s.height_m=NAN;assert(!flow_estimate_ground_speed(&c,&s).valid);s.height_m=0.5f;
    c.counts_per_rad_x=0;assert(!flow_estimate_ground_speed(&c,&s).valid);c=flow_default_config();
    c.sign_x=0;assert(!flow_estimate_ground_speed(&c,&s).valid);c=flow_default_config();
    s.delta_x_counts=32767;assert(!flow_estimate_ground_speed(&c,&s).valid);
    assert(!flow_estimate_ground_speed(NULL,&s).valid);
    assert(!flow_estimate_ground_speed(&c,NULL).valid);
    printf("flow-velocity: 17 validity, compensation and bounds checks passed (synthetic only)\n");
    return 0;
}
