/* Host-only raw 8-bit BT.656 replay. No decoder hardware, GPIO or DMA access.
 * This fixture starts after the synthetic cold-start tests in stream_probe.c.
 * One artificial interval per slab. The report only covers complete pairs. */
#include "capture.h"
#include <stdio.h>
#include <string.h>
#include <inttypes.h>

static uint64_t us(void *p) { return *(uint64_t *)p; }
static bool permit(void *p, bool low) { return p && !low; }
static bool release(void *p, bool low) { return p && !low; }

int main(int argc, char **argv)
{
    if (argc!=2) return 2;
    unsigned width=!strcmp(argv[1],"625") ? BT625_BYTES :
                   !strcmp(argv[1],"525") ? BT525_BYTES : 0;
    if (!width) return 2;
    static nv_capture c;
    uint64_t t=1;
    tvp_stream s={.decoder={.stage=TVP_STREAM_REQUESTED,.mark_us=1,.last_us=1,
        .io={&t,permit,release,release,release,us,NULL,NULL}}};
    if (!nv_start(&c,&s,width,256,50000)) return 2;
    uint8_t block[BT625_BYTES];
    unsigned complete=0;
    for (uint32_t serial=0;;++serial) {
        size_t n=fread(block,1,width,stdin);
        if (!n) break;
        nv_pair pair;
        t+=64;
        nv_status rc=nv_feed(&c,block,n,serial,t,true,&pair);
        if (rc==NV_REJECT) {
            fprintf(stderr,"rejected slab %" PRIu32 "\n",serial);
            return 1;
        }
        if (rc==NV_READY) {
            ++complete;
            for (unsigned i=0;i<2;i++) {
                const nv_metrics *a=&pair.field[i];
                printf("%" PRIu32 " %" PRIu32 " %" PRIu32 "\n",
                       a->luma,a->edges_x,a->edges_y);
            }
        }
    }
    return ferror(stdin) || !complete ? 1 : 0;
}
