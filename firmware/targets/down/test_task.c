/* SPDX-License-Identifier: MIT
 * Reuse the exact pinned mock SPI transport and ULD fault injector. */
#define main prior_sensor_test
#include "test.c"
#undef main
#include "down_task.h"

static mock_spi m;
static int skew;
static unsigned fault;
static bool stamp(uint32_t *sample)
{
    *sample = m.now - 5000 + skew;
    return fault != 1;
}
static bool align(uint32_t start, uint32_t end, down_alignment *a)
{
    *a = (down_alignment){start,end,.5f,-.25f,1,true};
    if (fault==3) a->gyro_y_rad_s = NAN;
    if (fault==4) a->calibrated = false;
    if (fault==5) ++a->window_start_us;
    if (fault==6) a->tilt_cosine = -1;
    if (fault==7) m.now += 16000;
    return fault != 2;
}
static unsigned count;
static void tick(nuron_result expected, bool armed)
{
    m.now += 10000;
    nuronDownTask(m.now,armed);
    assert(nuronDownLog.result == expected);
    if (expected == NURON_VALID) {
        assert(nuronDownLog.estimate.valid && nuronDownLog.sample_us == m.now);
        assert(fabsf(nuronDownLog.estimate.vx_mps-.5f)<1e-5f);
        assert(fabsf(nuronDownLog.estimate.vy_mps+.25f)<1e-5f);
    } else {
        assert(!nuronDownLog.estimate.valid && !nuronDownLog.sample_us &&
               !nuronDownLog.estimate.vx_mps && !nuronDownLog.estimate.vy_mps);
    }
    ++count;
}
int main(void)
{
    tick(NURON_OFF,false);
    m = (mock_spi){.motion=0x80,.quality=65,.now=UINT32_MAX-24999};
    nuron_inputs inputs = {
        .optical={&m,claim,exchange,wait_us,release,now_us},
        .range={42,ready,status,distance,clear},
        .calibration=flow_default_config(),
        .max_age_us=15000,.max_skew_us=20,.range_stamp=stamp,.align=align
    };
    nuronDownBind(&inputs);
    tick(NURON_ID,false);
    tick(NURON_FLOW,false);
    tick(NURON_VALID,false); /* timestamp wraps during this window */
    assert(m.now==5000 && nuronDownLog.accepted==1);
    const unsigned claims=m.calls;
    tick(NURON_ARMED,true);
    assert(m.calls==claims);
    tick(NURON_ID,false);
    tick(NURON_FLOW,false);
    tick(NURON_VALID,false);
    for (error=1;error<=7;++error) tick(NURON_RANGE,false);
    error=0;
    skew=20; tick(NURON_VALID,false);
    skew=-20; tick(NURON_VALID,false);
    skew=21; tick(NURON_ESTIMATE,false);
    skew=5001; tick(NURON_ESTIMATE,false);
    skew=-10001; tick(NURON_ESTIMATE,false);
    skew=0;
    for (fault=1;fault<=7;++fault)
        tick(fault==1?NURON_RANGE:(fault==2||fault==7?NURON_SYNC:NURON_ESTIMATE),false);
    fault=0;
    m.fail=1; tick(NURON_FLOW,false);
    m.fail=0; tick(NURON_FLOW,false);
    m.quality=1; tick(NURON_ESTIMATE,false);
    m.quality=65; tick(NURON_VALID,false);
    nuronDownBind(NULL);
    tick(NURON_OFF,false);
    printf("PASS %u diagnostic task ticks, wrap, arm inhibit, re-prime, stale and invalid inputs\n",count);
    return 0;
}
