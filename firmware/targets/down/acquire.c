#include "acquire.h"

/* SPI timing from PMW3901MB v1.00 pp. 9–10. The adapter must guarantee NCS
 * timing, including recovery if a bus fault prevents further clocking. */
static bool read_bytes(const pmw_bus *b, uint8_t command, uint8_t *rx, size_t n, uint32_t *at)
{
    static const uint8_t clocks[12] = {0};
    if (!b || !b->claim || !b->release || !b->exchange || !b->wait_us ||
        !b->now_us || n > sizeof(clocks) || !b->claim(b->ctx, 2000000u)) return false;
    uint8_t discard;
    bool ok = b->wait_us(b->ctx,1) && b->exchange(b->ctx,&command,&discard,1)==1 &&
              b->wait_us(b->ctx,35) && b->exchange(b->ctx,clocks,rx,n)==n;
    *at = b->now_us(b->ctx);
    ok = b->wait_us(b->ctx,1) && ok;
    b->release(b->ctx);
    return b->wait_us(b->ctx,20) && ok;
}

bool down_pmw_reset_read(const pmw_bus *b, uint8_t reg)
{
    uint32_t at; uint8_t discard;
    return reg >= 2 && reg <= 6 && read_bytes(b,reg,&discard,1,&at);
}

bool down_check_id(const pmw_bus *bus)
{
    uint8_t id;
    uint32_t when;
    return read_bytes(bus,0x00,&id,1,&when) && id == 0x49 &&
           read_bytes(bus,0x5f,&id,1,&when) && id == 0xb6;
}

static int16_t little_signed(const uint8_t *bytes)
{
    const int32_t v = bytes[0] + 256*(int32_t)bytes[1];
    return (int16_t)(v >= 32768 ? v - 65536 : v);
}

bool down_poll_flow(down_state *s, const pmw_bus *bus)
{
    if (!s) return false;
    uint8_t b[12];
    uint32_t at;
    s->flow_valid = false;
    s->dx = s->dy = 0;
    s->quality = 0;
    s->interval_us = 0;
    if (!read_bytes(bus,0x16,b,sizeof(b),&at)) {
        s->baseline = false;
        return false;
    }
    const bool previous = s->baseline;
    s->baseline = true;
    s->interval_us = previous ? at - s->flow_end_us : 0;
    s->flow_end_us = at;
    /* Require a known integration interval and an explicit motion report.
     * Static/no-motion readings are deliberately withheld pending calibration. */
    if (!s->interval_us || !(b[0] & 0x80) || b[0] == 0xff || !b[6] || b[6] == 0xff) return false;
    s->dx = little_signed(b+2);
    s->dy = little_signed(b+4);
    s->quality = b[6];
    s->flow_valid = true;
    return true;
}

bool down_poll_range(down_state *s, const tof_uld *u, uint32_t sample_us)
{
    if (!s) return false;
    s->range_valid = false;
    s->range_mm = 0;
    s->field_status = 255;
    if (!u || !u->ready || !u->status || !u->distance_mm || !u->clear) return false;
    uint8_t ready = 0;
    if (u->ready(u->dev,&ready) || ready != 1) return false;
    uint16_t mm = 0;
    const bool ok = !u->status(u->dev,&s->field_status) && !s->field_status &&
                    !u->distance_mm(u->dev,&mm) && mm;
    /* Clear once after every ready sample, including rejected measurements. */
    if (u->clear(u->dev) || !ok) return false;
    s->range_mm = mm;
    s->range_us = sample_us;
    s->range_valid = true;
    return true;
}

flow_estimate_t down_estimate(const down_state *s, const flow_config_t *cfg,
                              const down_alignment *a, uint32_t now,
                              uint32_t max_age, uint32_t max_skew)
{
    const flow_estimate_t invalid = {false,0,0};
    if (!s || !cfg || !a || !a->calibrated || !s->range_valid || !s->flow_valid ||
        !max_age || max_age > INT32_MAX || max_skew > max_age ||
        now-s->range_us > max_age || now-s->flow_end_us > max_age ||
        a->window_end_us != s->flow_end_us ||
        a->window_start_us != s->flow_end_us - s->interval_us ||
        !(a->tilt_cosine > 0 && a->tilt_cosine <= 1)) return invalid;
    const uint32_t mid = s->flow_end_us - s->interval_us/2;
    if (mid-s->range_us > max_skew && s->range_us-mid > max_skew) return invalid;
    const flow_sample_t sample = {
        .delta_x_counts=s->dx, .delta_y_counts=s->dy, .integration_dt_us=s->interval_us,
        .height_m=s->range_mm*.001f*a->tilt_cosine,
        .gyro_x_rad_s=a->gyro_x_rad_s, .gyro_y_rad_s=a->gyro_y_rad_s, .quality=s->quality,
        .flow_valid=true, .range_valid=true, .gyro_valid=true, .synchronous_sample=true
    };
    return flow_estimate_ground_speed(cfg,&sample);
}
