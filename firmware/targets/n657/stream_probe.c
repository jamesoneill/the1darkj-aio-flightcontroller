/* Synthetic inputs only. The M55 RAM diagnostic and host exercise identical code. */
#include "stream.h"
typedef struct {
    uint64_t t;
    bool permit, low, tap, clock;
    uint8_t control;
    unsigned revoke, delay, transactions;
} fixture;
static bool allow(void *ctx, bool low) {
    fixture *m = ctx;
    return m->permit && m->low == low;
}
static uint64_t sample_us(void *ctx) {
    fixture *m = ctx;
    if (m->revoke && !--m->revoke) m->permit = false;
    if (m->delay && !--m->delay) m->t++;
    return m->t;
}
static bool clock_pin(void *ctx, bool low) {
    fixture *m = ctx;
    if (low && (!m->permit || !m->tap || m->control != 9)) return false;
    m->clock = low;
    return true;
}
static bool tap_pin(void *ctx, bool low) {
    fixture *m = ctx;
    if (low && (!m->permit || m->clock || m->transactions != 2)) return false;
    m->tap = low;
    return true;
}
static bool reset_pin(void *ctx, bool low) {
    fixture *m = ctx;
    if (low && (!m->permit || m->clock || m->tap)) return false;
    m->low = low;
    return true;
}
static bool read_reg(void *ctx, uint8_t addr, uint8_t reg, uint8_t *v) {
    fixture *m = ctx;
    m->transactions++;
    if (addr != 0x5c || !allow(m, false) || m->clock) return false;
    if (reg == 0x80) *v = 0x51;
    else if (reg == 0x81) *v = 0x50;
    else if (reg == 0xc2) *v = 0x0c; /* VDPOE set alongside an unrelated bit */
    else if (reg == 3) *v = m->control;
    else return false;
    return true;
}
static bool write_reg(void *ctx, uint8_t addr, uint8_t reg, uint8_t v) {
    fixture *m = ctx;
    m->transactions++;
    if (addr != 0x5c || !allow(m, false) || m->clock || reg != 3 ||
        v != (m->tap ? 9 : 1)) return false;
    m->control = v;
    return true;
}

/* Enter streaming just before the low word wraps. These are test times. */
unsigned stream_probe(const uint8_t *row, bool revoke)
{
    fixture m = {.t = (uint64_t)UINT32_MAX - 22205, .permit = true};
    const tvp_start_io io = {&m, allow, clock_pin, tap_pin, reset_pin, sample_us, read_reg, write_reg};
    tvp_stream s = {0};
    line_statistics a = {.valid = true};
    if (tvp_begin(&s.decoder, &io) != TVP_SETTLE ||
        tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t, 5, &a) || a.valid || m.transactions) return 10;
    m.t += 20000;
    if (tvp_step(&s.decoder) != TVP_RESET_LOW) return 11;
    m.t += 2000;
    if (tvp_step(&s.decoder) != TVP_QUIET) return 12;
    m.t += 200;
    for (unsigned i = 0; i < 8; ++i) tvp_step(&s.decoder);
    if (s.decoder.stage != TVP_STREAM_REQUESTED || !m.clock || !m.tap || m.transactions != 5) return 13;
    const uint64_t edge = m.t;
    m.t += 4;
    if (tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, edge, 5, &a) ||
        tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t+1, 5, &a) ||
        tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t, 0, &a)) return 14;
    if (!tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t, 5, &a) || !a.valid ||
        a.luma_sum != 90360 || a.horizontal_variation != 219) return 15;
    if (tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t, 5, &a) || a.valid || a.luma_sum) return 16;
    m.t += 8;
    if (tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t-6, 5, &a) ||
        !tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t-5, 5, &a) || a.when_us != 1) return 17;
    if (tvp_inspect_line(&s, row, 1, m.t, 5, &a) || a.valid ||
        tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t, 5, &a)) return 18;
    m.t += 6;
    m.delay = 3; /* first post-parse timer sample expires a valid input */
    if (tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t-5, 5, &a) || a.valid) return 19;
    if (revoke) {
        m.revoke = 3;
        if (tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, m.t, 5, &a) || a.valid ||
            s.decoder.stage != TVP_FAULT || m.transactions != 5 || m.tap || m.clock) return 20;
        m.permit = true;
        if (tvp_step(&s.decoder) != TVP_FAULT) return 21;
    } else if (tvp_stop(&s.decoder) != TVP_STOPPED || m.transactions != 7 ||
               m.tap || m.clock || !s.decoder.data_disable_verified) return 22;
    if (tvp_inspect_line(&s, row, ACTIVE_LINE_BYTES, ++m.t, 5, &a) || a.valid) return 23;
    return 0;
}

#include "vision.h"
/* Complete an ROI only while permission survives the final analysis. */
unsigned vision_probe(const uint8_t *row)
{
    static nv_crop c;
    for (unsigned fault=0;fault<8;fault++) {
        fixture m={.t=(uint64_t)UINT32_MAX-22205,.permit=true};
        const tvp_start_io io={&m,allow,clock_pin,tap_pin,reset_pin,sample_us,read_reg,write_reg};
        tvp_stream s={0};
        tvp_begin(&s.decoder,&io);
        m.t+=20000; tvp_step(&s.decoder);
        m.t+=2000; tvp_step(&s.decoder);
        m.t+=200;
        for (unsigned i=0;i<8;i++) tvp_step(&s.decoder);
        if (s.decoder.stage!=TVP_STREAM_REQUESTED) return 30;
        nv_metrics a;
        for (unsigned i=0;i<NV_H;i++) {
            m.t++;
            unsigned index=i, n=ACTIVE_LINE_BYTES;
            uint64_t captured=m.t;
            if (i==NV_H-1) {
                if (fault==1) index--;
                if (fault==2) n--;
                if (fault==3) c.field=!c.field;
                if (fault==4) captured--;
                if (fault==5) m.t+=2;
                if (fault==6) m.revoke=5;
                if (fault==7) m.delay=5;
            }
            nv_status status=nv_accept(&c,&s,row,n,index,captured,NV_H-1,&a);
            if (i<NV_H-1) {
                if (status!=NV_COLLECT || a.luma || a.edges_x || a.edges_y) return 31;
            } else if (fault) {
                if (status!=NV_REJECT || c.next || a.luma || a.edges_x || a.edges_y) return 32+fault;
                if (fault==6 && (s.decoder.stage!=TVP_FAULT || m.clock || m.tap)) return 40;
            } else if (status!=NV_READY || c.next || a.luma!=NV_SIZE*251u/2 ||
                       a.edges_x!=219u*NV_H || a.edges_y) return 41;
        }
    }
    return 0;
}

#include "capture.h"
/* Independent run lengths indexed from the last second-field blank row,
 * followed by one or more complete interlaced cycles. */
static unsigned video_bits(bool pal, unsigned row)
{
    if (!row) return 3;
    if (pal) {
        if (row<=22) return 1;
        if (row<=310) return 0;
        if (row<=312) return 1;
        if (row<=335) return 3;
        return row<=623 ? 2 : 3;
    }
    if (row<=16) return 1;
    if (row<=260) return 0;
    if (row<=262) return 1;
    if (row<=279) return 3;
    return row<=522 ? 2 : 3;
}
static void write_marker(uint8_t *p,unsigned fv,bool end)
{
    unsigned f=fv>>1,v=fv&1;
    p[0]=255; p[1]=p[2]=0;
    p[3]=(uint8_t)(128u+fv*32u+16u*end+8u*(v^end)+4u*(f^end)+2u*(f^v)+(f^v^end));
}

/* Shift the stream by up to a full line to exercise marker splits. */
static unsigned pair_test(bool pal, unsigned shift, unsigned fault)
{
    static uint8_t block[BT625_BYTES*2];
    static nv_queue queue;
    nv_capture *c=&queue.parser;
    fixture m={.t=(uint64_t)UINT32_MAX-22205,.permit=true};
    const tvp_start_io io={&m,allow,clock_pin,tap_pin,reset_pin,sample_us,read_reg,write_reg};
    tvp_stream s={0};
    tvp_begin(&s.decoder,&io);
    m.t+=20000; tvp_step(&s.decoder);
    m.t+=2000; tvp_step(&s.decoder);
    m.t+=200;
    for (unsigned i=0;i<8;i++) tvp_step(&s.decoder);
    unsigned width=pal ? BT625_BYTES : BT525_BYTES, count=pal ? 625 : 525;
    /* Synthetic 64 us per slab, 70 us maximum interval, 50 ms pair budget. */
    if (nv_queue_start(&queue,&s,width-1,70,50000) || nv_queue_start(&queue,&s,width,0,50000) ||
        !nv_queue_start(&queue,&s,width,70,fault==8 ? 20000 : 50000)) return 48;
    for (unsigned i=0;i<shift;i++) block[i]=16;
    unsigned delivered=0;
    for (unsigned k=0;k<=count*2+2;k++) {
        unsigned y=k;
        if (y>count) y-=count;
        if (y>count) y-=count;
        unsigned fv=video_bits(pal,y);
        uint8_t *raw=block+shift;
        unsigned sav=width-1444;
        for (unsigned i=0;i<width;i+=2) {
            raw[i]=128;
            raw[i+1]=(uint8_t)(fv==2 ? 100 : 16);
        }
        write_marker(raw,fv,true);
        write_marker(raw+sav,fv,false);
        uint32_t seq=UINT32_MAX-7+k;
        m.t+=64;
        uint64_t t=m.t;
        unsigned n=width;
        bool ok=true;
        if (k==count-2) {
            switch (fault) {
            case 1: seq++; break;
            case 2: seq--; break;
            case 3: n--; break;
            case 4: ok=false; break;
            case 5: t++; break;
            case 6: m.t+=7; t=m.t; break;
            case 7: m.t+=71; if (nv_poll(c)) return 49; break;
            case 9: raw[3]^=1; break;
            case 10: write_marker(raw+sav,fv^2,false); break;
            case 11: write_marker(raw,0,true);write_marker(raw+sav,0,false); break;
            case 12: raw[sav+9]=0; break;
            case 13: raw[8]=255; break;
            case 14: m.revoke=3; break;
            case 15: t-=64; break;
            case 16: s.decoder.mark_us++; break;
            case 17: m.delay=3; m.t+=70; break;
            case 18: m.revoke=1; ok=false; break;
            }
        }
        nv_pair pair;
        nv_status rc;
        if (fault) {
            /* Keep the parser fault tests independent of the queue. */
            rc=nv_feed(c,block,n,seq,t,ok,&pair);
        } else {
            nv_lease lease;
            if (!nv_claim(&queue,&lease) || lease.capacity!=n) return 56;
            for (unsigned i=0;i<n;i++) lease.bytes[i]=block[i];
            if (!nv_finish(&queue,&lease,n,seq,t,ok)) return 57;
            rc=nv_take(&queue,&pair);
        }
        if (rc!=NV_READY && (pair.first_us || pair.end_us || pair.field[0].luma ||
            pair.field[1].luma || pair.field[0].edges_x || pair.field[1].edges_y)) return 50;
        if (rc==NV_REJECT) {
            if (!fault || c->active || c->complete || c->crop.next ||
                nv_feed(c,block,width,seq+1,++m.t,true,&pair)!=NV_REJECT) return 51;
            if ((fault==14 || fault==18) &&
                (m.tap || m.clock || s.decoder.stage!=TVP_FAULT || m.transactions!=5)) return 52;
            if (fault!=8 && k<count-2) return 53;
            return 0;
        }
        if (rc==NV_READY) {
            if (fault || pair.field[0].luma!=16*NV_SIZE || pair.field[1].luma!=100*NV_SIZE ||
                pair.field[0].edges_x || pair.field[1].edges_y ||
                pair.end_us!=m.t || pair.end_us-pair.first_us!=(count+(shift>width-4))*64u ||
                k!=(delivered+1)*count+1+(shift>width-4)) return 54;
            delivered++;
        }
        for (unsigned i=0;i<shift;i++) block[i]=block[width+i];
    }
    return delivered==2 && !fault ? 0 : 55;
}

unsigned capture_probe(void)
{
    for (unsigned family=0;family<2;family++) {
        unsigned n=family ? BT625_BYTES : BT525_BYTES;
        unsigned rc=pair_test(family,0,0);
        if (rc) return rc;
        rc=pair_test(family,341,0);
        if (rc) return rc;
        for (unsigned i=0;i<4;i++) {
            rc=pair_test(family,n-1-i,0);
            if (rc) return rc;
        }
#ifdef HOST_TEST
        for (unsigned f=1;f<=18;f++) {
            rc=pair_test(family,n-1,f);
            if (rc) return 60+family*30+f;
        }
#endif
    }
    return 0;
}
