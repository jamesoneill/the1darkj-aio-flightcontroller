#include "vision.h"

static unsigned difference(unsigned a, unsigned b) { return a>b ? a-b : b-a; }

bool nv_analyse(const uint8_t *pixels, size_t count, uint8_t *edge, nv_metrics *result)
{
    if (!result) return false;
    *result=(nv_metrics){0};
    if (!pixels || count!=NV_SIZE || pixels==edge) return false;
    for (unsigned i=0;i<NV_SIZE;++i) {
        unsigned x=i%NV_W ? difference(pixels[i],pixels[i-1]) : 0;
        unsigned y=i>=NV_W ? difference(pixels[i],pixels[i-NV_W]) : 0;
        result->luma+=pixels[i];
        result->edges_x+=x;
        result->edges_y+=y;
        if (edge) edge[i]=(uint8_t)(x+y>255 ? 255 : x+y);
    }
    return true;
}

nv_status nv_accept(nv_crop *c, tvp_stream *s, const uint8_t *line, size_t n,
                    unsigned index, uint64_t captured_us, uint32_t budget_us,
                    nv_metrics *result)
{
    if (result) *result=(nv_metrics){0};
    if (!c) return NV_REJECT;
    line_statistics stats;
    if (!result || index>=NV_H || c->next!=index ||
        !tvp_inspect_line(s,line,n,captured_us,budget_us,&stats)) goto invalid;
    if (!index) {
        c->first_us=captured_us;
        c->field=stats.second_field;
    }
    if (stats.second_field!=c->field || s->decoder.last_us<c->first_us ||
        s->decoder.last_us-c->first_us>budget_us) goto invalid;
    /* Use the central 704 luma values. No chroma or marker bytes. */
    for (unsigned x=0;x<NV_W;x++) {
        unsigned sum=0;
        for (unsigned k=0;k<8;k++) sum+=line[5+2*(8+8*x+k)];
        c->luma[index*NV_W+x]=(uint8_t)((sum+4)/8);
    }
    if (++c->next<NV_H) return NV_COLLECT;
    nv_metrics metrics;
    if (!nv_analyse(c->luma,NV_SIZE,NULL,&metrics) ||
        tvp_step(&s->decoder)!=TVP_STREAM_REQUESTED ||
        s->decoder.last_us<c->first_us || s->decoder.last_us-c->first_us>budget_us)
        goto invalid;
    *result=metrics;
    c->next=0;
    return NV_READY;
invalid:
    c->next=0;
    return NV_REJECT;
}
