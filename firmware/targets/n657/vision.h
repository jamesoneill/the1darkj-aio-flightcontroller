#ifndef NURON_VISION_H
#define NURON_VISION_H
#include "stream.h"

/* Caller owns immutable input until return. 54 successive active rows
 * starting at the caller's chosen ROI origin, within a single field. */
enum { NV_W=88, NV_H=54, NV_SIZE=NV_W*NV_H };
typedef struct {
    uint32_t luma, edges_x, edges_y;
} nv_metrics;
typedef struct {
    uint64_t first_us;
    bool field;
    unsigned next;
    uint8_t luma[NV_SIZE];
} nv_crop;
typedef enum { NV_REJECT, NV_COLLECT, NV_READY } nv_status;

/* One bounded workload shared with Studio. Output planes must not alias input. */
bool nv_analyse(const uint8_t *pixels, size_t count, uint8_t *edge, nv_metrics *result);
nv_status nv_accept(nv_crop *crop, tvp_stream *s, const uint8_t *line, size_t n,
                    unsigned index, uint64_t captured_us, uint32_t budget_us,
                    nv_metrics *result);
#endif
