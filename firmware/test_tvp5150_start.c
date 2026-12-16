#include "tvp5150_start.h"
#include <assert.h>
#include <stdio.h>

typedef struct {
    uint64_t t, asserted, released;
    bool stop_written, drop_after_write, permit, clock, tap, reset, pdn_low, config, fail_release;
    unsigned transactions, timeout_at, corrupt_at, fail_at, drop_on_sample;
} model;
static bool allow(void *p, bool low) {
    const model *m = p;
    return m->permit && !m->pdn_low && m->reset == low;
}
static bool gate(void *p, bool sink) {
    model *m = p;
    if (sink) assert(m->tap && m->config && m->transactions == 5);
    m->clock = sink;
    return sink ? m->fail_at != 4 : !m->fail_release;
}
static bool tap(void *p, bool sink) {
    model *m = p;
    if (sink) assert(!m->clock && m->transactions == 2);
    m->tap = sink;
    return !sink || m->fail_at != 3;
}
static bool reset(void *p, bool low) {
    model *m = p;
    assert(!m->clock && !m->tap);
    m->t += 7; /* GPIO/readback delay is not part of a subsequent wait */
    if (low) {
        assert(!m->pdn_low && m->t >= 20000);
        m->asserted = m->t;
    } else if (m->reset) m->released = m->t;
    m->reset = low;
    return low ? m->fail_at != 1 : !(m->asserted && m->fail_at == 2);
}
static uint64_t now(void *p) {
    model *m = p;
    if (m->drop_on_sample && --m->drop_on_sample == 0) m->permit = false;
    return m->t;
}
static void txn(model *m, uint8_t addr) {
    assert(addr == 0x5c && m->permit && !m->reset && !m->pdn_low && !m->clock);
    assert(m->released >= m->asserted + 2000 && m->t >= m->released + 200);
    m->transactions++;
}
static bool rd(void *p, uint8_t addr, uint8_t reg, uint8_t *v) {
    model *m = p;
    txn(m, addr);
    if (m->stop_written) {
        assert(!m->clock && !m->tap && reg == 3);
        *v = m->transactions == m->corrupt_at ? 9 : 1;
        return m->timeout_at != m->transactions;
    }
    switch (m->transactions) {
    case 1: assert(reg == 0x80); *v = 0x51; break;
    case 2: assert(reg == 0x81); *v = 0x50; break;
    case 4: assert(reg == 3 && m->config); *v = 9; break;
    case 5: assert(reg == 0xc2 && m->config); *v = 0x04; break;
    default: assert(0);
    }
    if (m->transactions == m->corrupt_at) *v ^= reg == 0xc2 ? 4 : 1;
    return m->timeout_at != m->transactions;
}
static bool wr(void *p, uint8_t addr, uint8_t reg, uint8_t v) {
    model *m = p;
    txn(m, addr);
    if (reg == 3 && v == 1) {
        assert(!m->clock && !m->tap && m->config && !m->stop_written);
        m->stop_written = true;
        if (m->drop_after_write) m->permit = false;
        return m->timeout_at != m->transactions;
    }
    assert(reg == 3 && v == 9 && m->transactions == 3 && m->tap);
    m->config = true;
    return m->timeout_at != 3;
}
static tvp_start_io pins(model *m) {
    return (tvp_start_io){m, allow, gate, tap, reset, now, rd, wr};
}
static void run(model m, tvp_stage target, bool stop) {
    tvp_start s = {0};
    tvp_start_io io = pins(&m);
    assert(tvp_begin(&s, &io) == TVP_SETTLE);
    for (int i=0; i<15 && s.stage != TVP_FAULT; ++i) {
        if (target == s.stage && stop) { assert(tvp_stop(&s) == TVP_STOPPED); break; }
        if (target == s.stage) m.permit = false;
        m.t += 21000;
        tvp_step(&s);
    }
    assert(s.stage == (stop ? TVP_STOPPED : TVP_FAULT));
    assert(!m.clock && !m.tap && !m.reset);
    assert(s.data_disable_verified == (stop && target >= TVP_VERIFY && target <= TVP_STREAM_REQUESTED));
    assert(m.stop_written == s.data_disable_verified);
    unsigned count = m.transactions;
    m.permit = true;
    assert(tvp_begin(&s, &io) == s.stage);
    assert(tvp_step(&s) == (stop ? TVP_STOPPED : TVP_FAULT));
    assert(m.transactions == count);
}
static void stop_mutations(void) {
    for (int mode=0; mode<6; mode++) {
        tvp_start s={0};
        model m={.permit=true};
        tvp_start_io io=pins(&m);
        assert(tvp_begin(&s,&io)==TVP_SETTLE);
        for(int n=0;n<12 && s.stage!=TVP_STREAM_REQUESTED;n++){
            m.t+=21000;
            tvp_step(&s);
        }
        assert(s.stage==TVP_STREAM_REQUESTED && m.transactions==5);
        if(mode==1)m.permit=false;
        if(mode==2)m.timeout_at=6;
        if(mode==3)m.drop_after_write=true;
        if(mode==4)m.timeout_at=7;
        if(mode==5)m.corrupt_at=7;
        const unsigned count = mode==1 ? 5 : (mode==2 || mode==3) ? 6 : 7;
        const tvp_stage expected = mode==0 ? TVP_STOPPED : TVP_FAULT;
        assert(tvp_stop(&s)==expected);
        assert(!m.clock && !m.tap && !m.reset && m.transactions==count);
        assert(s.data_disable_verified==(mode==0));
        m.permit=true;
        assert(tvp_stop(&s)==expected && tvp_step(&s)==expected && m.transactions==count);
    }
    puts("PASS orderly YOUT disable, no-bus emergency, NACK, permit drop, readback and no retry");
}
static void reach(tvp_start *s, model *m, tvp_stage target) {
    tvp_start_io io = pins(m);
    assert(tvp_begin(s, &io) == TVP_SETTLE);
    for (int n=0; n<12 && s->stage!=target; ++n) {
        m->t += 21000;
        tvp_step(s);
    }
    assert(s->stage == target);
}

static void sample_mutations(void) {
    /* An earlier poll must not move the wait epoch or hide clock rollback. */
    for (tvp_stage stage=TVP_SETTLE; stage<=TVP_QUIET; ++stage) {
        tvp_start s={0};
        model m={.permit=true};
        reach(&s,&m,stage);
        m.t += 100;
        assert(tvp_step(&s)==stage);
        m.t -= 1;
        assert(tvp_step(&s)==TVP_FAULT);
        assert(!m.clock && !m.tap && !m.reset && !m.transactions);
    }
    for (tvp_stage stage=TVP_SETTLE; stage<=TVP_STREAM_REQUESTED; ++stage) {
        for (unsigned mode=0;mode<4;++mode) {
            tvp_start s={0};
            model m={.permit=true};
            reach(&s,&m,stage);
            const unsigned count=m.transactions;
            m.t += 21000;
            if (mode==0) m.permit=false;
            else m.drop_on_sample = mode==3 ? 2 : 1;
            if (mode<=1) assert(tvp_stop(&s)==TVP_FAULT);
            else assert(tvp_step(&s)==TVP_FAULT);
            const bool acted = mode==3 && (stage==TVP_ID_HI || stage==TVP_ID_LO ||
                                             stage==TVP_CONFIGURE || stage==TVP_VERIFY ||
                                             stage==TVP_VDPOE);
            assert(m.transactions==count+acted && !s.data_disable_verified);
            assert(!m.clock && !m.tap && !m.reset);
            m.permit=true;
            assert(tvp_step(&s)==TVP_FAULT && m.transactions==count+acted);
        }
    }
    for (unsigned sample=2;sample<=3;++sample) {
        tvp_start s={0};
        model m={.permit=true};
        reach(&s,&m,TVP_STREAM_REQUESTED);
        m.drop_on_sample=sample;
        assert(tvp_stop(&s)==TVP_FAULT && !s.data_disable_verified);
        assert(!m.clock && !m.tap && !m.reset && m.transactions==4+sample);
    }
    tvp_start s={0};
    model m={.permit=true,.drop_on_sample=1};
    tvp_start_io io=pins(&m);
    assert(tvp_begin(&s,&io)==TVP_FAULT);
    assert(!m.clock && !m.tap && !m.reset && !m.transactions);
    puts("PASS 50 rollback and permit-loss cases including start, all active stages and stop");
}

int main(void) {
    sample_mutations();
    stop_mutations();
    tvp_start s = {0};
    model m = {.permit = true};
    tvp_start_io io = pins(&m);
    assert(tvp_begin(&s, NULL) == TVP_FAULT);
    assert(tvp_begin(&s, &io) == TVP_SETTLE);
    m.t += 19999; assert(tvp_step(&s) == TVP_SETTLE);
    m.t++; assert(tvp_step(&s) == TVP_RESET_LOW);
    m.t += 1999; assert(tvp_step(&s) == TVP_RESET_LOW);
    m.t++; assert(tvp_step(&s) == TVP_QUIET);
    m.t += 199; assert(tvp_step(&s) == TVP_QUIET);
    m.t++; assert(tvp_step(&s) == TVP_ID_HI && !m.transactions);
    for (int i=0; i<7; i++) tvp_step(&s);
    assert(s.stage == TVP_STREAM_REQUESTED && m.clock && m.tap);
    m.fail_release = true;
    assert(tvp_stop(&s) == TVP_FAULT && !m.tap);
    for (tvp_stage st=TVP_SETTLE; st<=TVP_STREAM_REQUESTED; ++st) {
        run((model){.permit=true}, st, false);
        run((model){.permit=true}, st, true);
    }
    for (unsigned n=1; n<=5; ++n) {
        run((model){.permit=true,.timeout_at=n}, TVP_OFF, false);
        if (n <= 4) run((model){.permit=true,.fail_at=n}, TVP_OFF, false);
        if (n!=3) run((model){.permit=true,.corrupt_at=n}, TVP_OFF, false);
    }
    s=(tvp_start){0}; m=(model){.permit=true,.pdn_low=true};
    assert(tvp_begin(&s,&io) == TVP_FAULT && !m.asserted);
    s=(tvp_start){0}; m=(model){.permit=true};
    assert(tvp_begin(&s,&io) == TVP_SETTLE);
    m.t--; assert(tvp_step(&s) == TVP_FAULT);
    puts("TVP cold start timing, stream request, stop, latched faults and fresh-instance recovery passed");
}
