#include "acquire.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
typedef struct {
    unsigned phase, calls, release, fail, now, command;
    uint8_t motion, quality;
} mock_spi;
static bool claim(void *p,uint32_t hz)
{
    mock_spi *m=p;
    assert(hz==2000000 && !m->phase);
    m->calls++;
    if (m->fail==1) return false;
    m->phase=1;
    return true;
}
static bool wait_us(void *p,unsigned us)
{
    mock_spi *m=p;
    if (m->phase==1 && us==1) m->phase=2;
    else if (m->phase==3 && us==35) m->phase=4;
    else if (!m->phase && us==20) return true;
    else assert(us==1);
    return true;
}
static size_t exchange(void *p,const uint8_t *tx,uint8_t *rx,size_t n)
{
    mock_spi *m=p;
    if (m->phase==2) {
        assert(n==1);
        m->command=*tx;
        m->phase=3;
        return m->fail==2 ? 0 : 1;
    }
    assert(m->phase==4);
    m->phase=5;
    if (m->command==0x16) {
        assert(n==12);
        memset(rx,0,12);
        rx[0]=m->motion; rx[2]=10; rx[4]=0xfbu; rx[5]=0xffu; rx[6]=m->quality;
    } else {
        assert(n==1 && (m->command==0 || m->command==0x5f));
        *rx=m->command ? 0xb6 : 0x49;
    }
    return m->fail==3 ? n-1 : n;
}
static void release(void *p)
{
    mock_spi *m=p;
    assert(m->phase);
    m->phase=0;m->release++;
}
static uint32_t now_us(void *p) {return ((mock_spi *)p)->now;}
static unsigned error, clears;
static int ready(uint16_t d,uint8_t *v) {assert(d==42);*v=error!=1;return error==2;}
static int status(uint16_t d,uint8_t *v) {assert(d==42);*v=error==3?4:0;return error==4;}
static int distance(uint16_t d,uint16_t *v) {assert(d==42);*v=error==5?0:1000;return error==6;}
static int clear(uint16_t d) {assert(d==42);clears++;return error==7;}

int main(void)
{
    mock_spi m={.motion=0x80,.quality=65,.now=UINT32_MAX-4999};
    pmw_bus b={&m,claim,exchange,wait_us,release,now_us};
    const tof_uld u={42,ready,status,distance,clear};
    down_state s={0};
    flow_config_t c=flow_default_config();
    down_alignment a={m.now,5000,.5f,-.25f,1,true};
    assert(down_check_id(&b) && m.release==2);
    assert(!down_poll_flow(&s,&b));
    m.now=5000;
    assert(down_poll_flow(&s,&b));
    assert(s.dx==10 && s.dy==-5 && s.interval_us==10000 && s.quality==65);
    assert(down_poll_range(&s,&u,0));
    flow_estimate_t v=down_estimate(&s,&c,&a,5000,5000,0);
    assert(v.valid && fabsf(v.vx_mps-.5f)<.0001f && fabsf(v.vy_mps+.25f)<.0001f);
    assert(!down_estimate(&s,&c,&a,5001,5000,0).valid);
    assert(!down_estimate(&s,&c,&a,4999,5000,0).valid);
    s.range_us=1;
    assert(!down_estimate(&s,&c,&a,5000,5000,0).valid);
    a.calibrated=false;
    assert(!down_estimate(&s,&c,&a,5000,5000,5).valid);
    a.calibrated=true; a.window_start_us++;
    assert(!down_estimate(&s,&c,&a,5000,5000,5).valid);
    for(error=1;error<=7;error++) {
        const unsigned before=clears;
        assert(!down_poll_range(&s,&u,0));
        assert(!s.range_valid && !s.range_mm && clears==before+(error>=3));
    }
    for(m.fail=1;m.fail<=3;m.fail++) {
        const unsigned before=m.release;
        assert(!down_poll_flow(&s,&b) && !s.baseline && !s.flow_valid && !s.dx);
        assert(m.release==before+(m.fail!=1));
    }
    m.fail=0; m.now+=10000;
    assert(!down_poll_flow(&s,&b)); /* re-prime after interrupted burst */
    m.now+=10000; m.quality=0;
    assert(!down_poll_flow(&s,&b));
    m.now+=10000; m.quality=65; m.motion=0;
    assert(!down_poll_flow(&s,&b));
    puts("PASS acquisition transactions, gyro compensation, wrap, quality, contention, stale/future data and sensor errors");
    return 0;
}
