/* Host-only ownership tests. No physical transport. */
#include "capture.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint64_t tick;
static bool allowed;
static bool permit(void *p, bool low) { (void)p; return allowed && !low; }
static bool release(void *p, bool low) { (void)p; return !low; }
static uint64_t us(void *p) { (void)p; return tick; }
static nv_queue q;
static tvp_stream s;
static nv_lease a,b;

static void start(void)
{
    memset(&q,0,sizeof(q));
    tick=1;
    allowed=true;
    s=(tvp_stream){.decoder={.stage=TVP_STREAM_REQUESTED,.mark_us=1,.last_us=1,
        .io={&tick,permit,release,release,release,us,NULL,NULL}}};
    assert(nv_queue_start(&q,&s,BT525_BYTES,256,50000));
    assert(nv_claim(&q,&a) && a.capacity==1716 && a.ticket==1);
    assert((uintptr_t)a.bytes%32==0);
    tick=65;
}

static void failed(void)
{
    nv_pair pair={.first_us=42,.end_us=45,.field={{1,2,3},{4,5,6}}};
    assert(!q.parser.active && !q.count && !q.writing);
    assert(nv_take(&q,&pair)==NV_REJECT);
    assert(!pair.first_us && !pair.end_us && !pair.field[0].luma && !pair.field[1].edges_y);
    assert(!nv_claim(&q,&b) && !b.bytes && !b.capacity && !b.ticket);
}

static void next(void)
{
    assert(nv_finish(&q,&a,1716,UINT32_MAX,65,true));
    assert(nv_claim(&q,&b) && a.bytes!=b.bytes && b.ticket==2);
    assert((uintptr_t)b.bytes%32==0);
    tick=129;
}

int main(void)
{
    nv_pair out={.first_us=1};
    start();
    assert(nv_take(&q,&out)==NV_COLLECT && !out.first_us && q.writing);
    next();
    /* One writer may still own slot 1 as the reader consumes slot 0. */
    assert(nv_take(&q,&out)==NV_COLLECT && q.writing && !q.count);
    assert(nv_finish(&q,&b,1716,0,129,true));
    assert(nv_claim(&q,&b) && b.bytes==a.bytes && b.ticket!=a.ticket);
    tick=193;
    assert(!nv_finish(&q,&a,1716,1,193,true)); failed();
    start(); next();
    assert(nv_finish(&q,&b,1716,0,129,true) && q.count==2);
    assert(!nv_claim(&q,&b)); failed();
    start(); next(); assert(!nv_finish(&q,&b,1716,UINT32_MAX,129,true)); failed();
    start(); next(); assert(!nv_finish(&q,&b,1716,0,65,true)); failed();
    start(); assert(!nv_claim(&q,&b)); failed();
    start(); assert(!nv_finish(&q,&a,1715,1,65,true)); failed();
    start(); assert(!nv_finish(&q,&a,1717,1,65,true)); failed();
    start(); assert(!nv_finish(&q,&a,1716,1,66,true)); failed();
    start(); assert(!nv_finish(&q,&a,1716,1,65,false)); failed();
    start(); a.bytes++; assert(!nv_finish(&q,&a,1716,1,65,true)); failed();
    start(); assert(!nv_queue_start(&q,&s,BT525_BYTES,256,50000)); failed();
    start(); allowed=false; assert(!nv_finish(&q,&a,1716,1,65,true)); failed();
    start(); tick=258; assert(nv_take(&q,&out)==NV_REJECT); failed();
    start(); assert(nv_finish(&q,&a,1716,0,65,true));
    assert(nv_queue_start(&q,&s,BT525_BYTES,256,50000));
    assert(nv_claim(&q,&b) && b.ticket!=a.ticket && b.bytes==a.bytes);
    tick=129;
    assert(!nv_finish(&q,&a,1716,1,129,true)); failed();
    start(); assert(nv_finish(&q,&a,1716,0,65,true));
    q.issued=UINT64_MAX;
    assert(!nv_claim(&q,&b)); failed();
    puts("PASS two N657 slab owners, serial rollover, 15 fail-closed handoff cases");
}
