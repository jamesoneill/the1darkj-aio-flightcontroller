/* BT.656-5 table 1 and section 2.4. An EAV describes the following
 * digital line. The SAV following horizontal blanking MUST have the
 * same field and vertical blank bits. Check all rows, including VBI. */
#include "capture.h"

static bool stop(nv_capture *c)
{
    if (c) {
        c->active=false;
        c->complete=0;
        c->crop.next=0;
    }
    return false;
}

bool nv_start(nv_capture *c, tvp_stream *s, unsigned width,
              uint32_t max_interval_us, uint32_t budget_us)
{
    stop(c);
    if (!c || !s || s->decoder.stage!=TVP_STREAM_REQUESTED ||
        tvp_step(&s->decoder)!=TVP_STREAM_REQUESTED ||
        (width!=BT525_BYTES && width!=BT625_BYTES) ||
        !max_interval_us || !budget_us) return false;
    c->stream=s;
    c->epoch=s->decoder.mark_us;
    c->last_us=s->decoder.last_us;
    c->max_interval_us=max_interval_us;
    c->budget_us=budget_us;
    c->width=width;
    c->prefix=c->used=c->number=c->search=0;
    c->seen=false;
    c->active=true;
    return true;
}

static bool permitted(nv_capture *c)
{
    if (!c || !c->active) return false;
    tvp_start *d=&c->stream->decoder;
    if (d->stage!=TVP_STREAM_REQUESTED || tvp_step(d)!=TVP_STREAM_REQUESTED ||
        d->mark_us!=c->epoch) return stop(c);
    return true;
}

bool nv_poll(nv_capture *c)
{
    if (!permitted(c)) return false;
    uint64_t now=c->stream->decoder.last_us;
    if (now<c->last_us || now-c->last_us>c->max_interval_us ||
        (c->number && (now<c->pair_us || now-c->pair_us>c->budget_us))) return stop(c);
    return true;
}

static unsigned code(const uint8_t *p, bool end)
{
    if (p[0]!=255 || p[1] || p[2]) return 4;
    switch (p[3]) {
    case 0x9d: if (end) return 0; break;
    case 0xb6: if (end) return 1; break;
    case 0xda: if (end) return 2; break;
    case 0xf1: if (end) return 3; break;
    case 0x80: if (!end) return 0; break;
    case 0xab: if (!end) return 1; break;
    case 0xc7: if (!end) return 2; break;
    case 0xec: if (!end) return 3; break;
    }
    return 4;
}

/* Return F:V. The digital line index is 1-based. */
static unsigned flags(bool pal, unsigned i)
{
    if (pal) {
        if (i<23) return 1;
        if (i<311) return 0;
        if (i<313) return 1;
        if (i<336) return 3;
        return i<624 ? 2 : 3;
    }
    if (i<4) return 3;
    if (i<20) return 1;
    if (i<264) return 0;
    if (i<266) return 1;
    return i<283 ? 3 : 2;
}

static nv_status line(nv_capture *c)
{
    const bool pal=c->width==BT625_BYTES;
    const unsigned start=pal ? 1 : 4, count=pal ? 625 : 525;
    const unsigned offset=c->width+4-ACTIVE_LINE_BYTES;
    const uint8_t *b=c->bytes;
    const unsigned fv=code(b,true), next=code(b+c->width,true);
    if (fv>3 || next>3 || code(b+offset,false)!=fv) return NV_REJECT;
    for (unsigned i=4;i<c->width;i++) {
        if (i==offset) i+=4;
        if (!b[i] || b[i]==255) return NV_REJECT;
    }
    if (!c->number) {
        if (fv==3 && next==1) c->number=start;
        else if (++c->search>=count) return NV_REJECT;
        return NV_COLLECT;
    }
    const unsigned i=c->number, j=i==count ? 1 : i+1;
    if (fv!=flags(pal,i) || next!=flags(pal,j)) return NV_REJECT;
    if (!(fv&1u)) {
        const unsigned f=fv>>1;
        const unsigned first=f ? (pal ? 336 : 283) : (pal ? 23 : 20);
        const unsigned rows=pal ? 288 : (f ? 243 : 244);
        const unsigned y=first+(rows-NV_H)/2;
        if (i>=y && i<y+NV_H) {
            nv_metrics m;
            nv_status status=nv_accept(&c->crop,c->stream,b+offset,ACTIVE_LINE_BYTES,
                                       i-y,c->line_us,c->budget_us,&m);
            if (status!=(i==y+NV_H-1 ? NV_READY : NV_COLLECT)) return NV_REJECT;
            if (status==NV_READY) {
                if (c->complete!=f) return NV_REJECT;
                c->metrics[c->complete++]=m;
            }
        }
    }
    c->number=j;
    if (j!=start) return NV_COLLECT;
    return c->complete==2 ? NV_READY : NV_REJECT;
}

nv_status nv_feed(nv_capture *c, const uint8_t *slab, size_t n, uint32_t serial,
                  uint64_t first_byte_us, bool transfer_ok, nv_pair *out)
{
    if (out) *out=(nv_pair){0};
    if (!permitted(c) || !out || !transfer_ok || !slab || n!=c->width ||
        first_byte_us<=c->last_us || first_byte_us>c->stream->decoder.last_us ||
        first_byte_us-c->last_us>c->max_interval_us ||
        (c->seen && serial!=c->serial+1u)) goto fault;
    uint64_t previous=c->last_us;
    c->serial=serial;
    c->last_us=first_byte_us;
    if (!nv_poll(c)) goto fault;
    nv_status result=NV_COLLECT;
    for (unsigned i=0;i<n;i++) {
        if (!c->used) {
            c->prefix=(c->prefix<<8)|slab[i];
            if ((c->prefix&0xffffff10u)!=0xff000010u) continue;
            c->bytes[0]=255;
            c->bytes[1]=c->bytes[2]=0;
            c->bytes[3]=(uint8_t)c->prefix;
            c->used=4;
            c->line_us=i<3 ? previous : first_byte_us;
            continue;
        }
        c->bytes[c->used++]=slab[i];
        if (c->used!=n+4) continue;
        unsigned before=c->number;
        result=line(c);
        if (result==NV_REJECT) goto fault;
        /* Preserve the boundary and its conservative acquisition time.
         * A marker may begin in the preceding DMA slab. */
        for (unsigned k=0;k<4;k++) c->bytes[k]=c->bytes[n+k];
        c->used=4;
        c->line_us=i<3 ? previous : first_byte_us;
        if (!before && c->number) c->pair_us=c->line_us;
    }
    if (c->seen && !c->used) goto fault;
    c->seen=true;
    if (!nv_poll(c)) goto fault;
    if (result==NV_READY) {
        out->field[0]=c->metrics[0];
        out->field[1]=c->metrics[1];
        out->first_us=c->pair_us;
        out->end_us=c->stream->decoder.last_us;
        c->pair_us=c->line_us;
        c->complete=0;
    }
    return result;
fault:
    stop(c);
    return NV_REJECT;
}

/* A 525-line transfer also occupies a whole 1728-byte slot. Never use
 * those twelve padding bytes as part of a video sample. */
_Static_assert(BT625_BYTES%32==0 && BT625_BYTES>=BT525_BYTES,"slot stride");

static bool discard(nv_queue *q)
{
    if (q) {
        q->count=q->head=0;
        q->writing=false;
        stop(&q->parser);
    }
    return false;
}

bool nv_queue_start(nv_queue *q, tvp_stream *s, unsigned width,
                    uint32_t max_interval_us, uint32_t budget_us)
{
    if (!q || q->writing) return discard(q);
    discard(q);
    /* Preserve the ticket counter across starts. A delayed completion
       must never identify the new writer, even when the slot is reused. */
    return nv_start(&q->parser,s,width,max_interval_us,budget_us);
}

bool nv_claim(nv_queue *q, nv_lease *lease)
{
    if (lease) *lease=(nv_lease){0};
    if (!q || !lease || q->writing || q->count>=2 || q->issued==UINT64_MAX ||
        !nv_poll(&q->parser)) return discard(q);
    q->writing=true;
    lease->bytes=q->slab[(q->head+q->count)&1u];
    lease->capacity=q->parser.width;
    lease->ticket=++q->issued;
    return true;
}

bool nv_finish(nv_queue *q, const nv_lease *lease, size_t n,
               uint32_t serial, uint64_t first_us, bool transfer_ok)
{
    if (!q || !nv_poll(&q->parser) || !lease || !q->writing || q->count>=2 ||
        !transfer_ok || n!=q->parser.width || lease->capacity!=n ||
        lease->ticket!=q->issued || first_us>q->parser.stream->decoder.last_us)
        return discard(q);
    const unsigned tail=(q->head+q->count)&1u;
    const uint64_t previous=q->count ? q->first_us[q->head] : q->parser.last_us;
    const uint32_t last=q->count ? q->serial[q->head] : q->parser.serial;
    if (lease->bytes!=q->slab[tail] || first_us<=previous ||
        first_us-previous>q->parser.max_interval_us ||
        ((q->count || q->parser.seen) && serial!=last+1u)) return discard(q);
    q->first_us[tail]=first_us;
    q->serial[tail]=serial;
    q->writing=false;
    ++q->count;
    return true;
}

nv_status nv_take(nv_queue *q, nv_pair *out)
{
    if (out) *out=(nv_pair){0};
    if (!q || !out || !nv_poll(&q->parser)) {
        discard(q);
        return NV_REJECT;
    }
    if (!q->count) return NV_COLLECT;
    const unsigned slot=q->head;
    nv_status result=nv_feed(&q->parser,q->slab[slot],q->parser.width,
                             q->serial[slot],q->first_us[slot],true,out);
    if (result==NV_REJECT) discard(q);
    else {
        q->head=slot^1u;
        --q->count;
    }
    return result;
}
