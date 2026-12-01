// Added 2026-11-18; protocol version 3 integrated 2026-11-22
/* UART framing for the onboard vision link. See uart_frame.h for the frame and the reasoning. */
#include "uart_frame.h"

#include <string.h>

size_t uart_frame_encode(uint8_t info, const void *payload, uint8_t len, uint8_t *out, size_t cap)
{
    const size_t total = UART_HEADER + len + UART_TRAILER;
    if (!uart_len_ok(len) || payload == nullptr || out == nullptr || cap < total) return 0;
    out[0] = UART_SYNC0;
    out[1] = UART_SYNC1;
    out[2] = len;
    out[3] = info;
    memcpy(out + UART_HEADER, payload, len);
    const uint16_t crc = pursuit_crc16(out + 2, (uint32_t)(2u + len));
    out[UART_HEADER + len] = (uint8_t)(crc & 0xFFu);
    out[UART_HEADER + len + 1] = (uint8_t)(crc >> 8);
    return total;
}

void UartDeframer::drop(size_t k)
{
    if (k >= n_) {
        n_ = 0;
        return;
    }
    memmove(buf_, buf_ + k, n_ - k);
    n_ -= k;
}

/* Looks for one complete, checked frame at the front of the buffer. Every rejection discards exactly one byte and
 * searches again, so a real frame that starts inside a rejected candidate is still found. */
bool UartDeframer::scan()
{
    while (n_ > 0) {
        if (buf_[0] != UART_SYNC0) { drop(1); skipped_++; continue; }
        if (n_ < 2) return false;
        if (buf_[1] != UART_SYNC1) { drop(1); skipped_++; continue; }
        if (n_ < 3) return false;
        const uint8_t len = buf_[2];
        if (!uart_len_ok(len)) { bad_len_++; drop(1); skipped_++; continue; }
        const size_t total = UART_HEADER + len + UART_TRAILER;
        if (n_ < total) return false;
        const uint16_t got = (uint16_t)(buf_[UART_HEADER + len] | (buf_[UART_HEADER + len + 1] << 8));
        if (got != pursuit_crc16(buf_ + 2, (uint32_t)(2u + len))) {
            crc_err_++;
            drop(1);
            skipped_++;
            continue;
        }
        memcpy(out_, buf_ + UART_HEADER, len);
        out_len_ = len;
        out_info_ = buf_[3];
        frames_++;
        drop(total);
        return true;
    }
    return false;
}

bool UartDeframer::feed(uint8_t b)
{
    if (n_ >= sizeof(buf_)) drop(1);   /* cannot happen (a full buffer always resolves), kept as a bound */
    buf_[n_++] = b;
    return scan();
}

bool UartDeframer::command(pursuit_cmd_t &c) const
{
    if (out_len_ != sizeof(pursuit_cmd_t) || !pursuit_cmd_valid(out_, out_len_)) return false;
    memcpy(&c, out_, sizeof(c));
    return true;
}

bool UartDeframer::onboard_command(pursuit_onboard_cmd_t &c) const
{
    if (out_len_ != sizeof(pursuit_onboard_cmd_t) || !pursuit_onboard_cmd_valid(out_, out_len_)) return false;
    memcpy(&c, out_, sizeof(c));
    return true;
}

pursuit_cmd_t onboard_cmd_to_link(const pursuit_onboard_cmd_t &o)
{
    pursuit_cmd_t c{};
    c.magic = PURSUIT_CMD_MAGIC;
    c.version = PURSUIT_PROTOCOL_VERSION;
    c.flags = (uint8_t)(o.flags & PURSUIT_ONBOARD_FLAGS);
    c.seq = o.seq;
    c.t_ms = o.t_ms;
    c.roll = o.roll;
    c.pitch = o.pitch;
    c.yaw_rate = o.yaw_rate;
    c.alt_sp = o.alt_sp;
    c.light = o.light;
    c.light_r = o.light_r;
    c.light_g = o.light_g;
    c.light_b = o.light_b;
    c.crc = pursuit_crc16((const uint8_t *)&c, sizeof(c) - 2u);
    return c;
}

void onboard_telem_build(const OnboardTelemIn &in, pursuit_onboard_telem_t *t)
{
    memset(t, 0, sizeof(*t));
    t->mode = in.mode < PURSUIT_MODE_COUNT ? in.mode : (uint8_t)PURSUIT_MODE_IDLE;
    t->seq = in.seq;
    t->clock_ms = in.clock_ms;
    t->echo_t_ms = in.echo_t_ms;
    t->echo_age_ms = in.echo_t_ms ? pursuit_q_u8((float)in.echo_age_ms) : 0;
    t->reason = in.reason < PURSUIT_REASON_COUNT ? in.reason : (uint8_t)PURSUIT_REASON_NONE;
    uint16_t st = in.status;
    if (in.height_valid) {
        t->height_mm = pursuit_milli_i16(in.height_m);
        t->vz_mms = pursuit_milli_i16(in.vz_ms);
        st |= PURSUIT_ST_HEIGHT_VALID;
    } else {
        st = (uint16_t)(st & ~PURSUIT_ST_HEIGHT_VALID);
    }
    if (in.flow_valid) {
        t->vx_mms = pursuit_milli_i16(in.vx_ms);
        t->vy_mms = pursuit_milli_i16(in.vy_ms);
        st |= PURSUIT_ST_FLOW_VALID;
    } else {
        st = (uint16_t)(st & ~PURSUIT_ST_FLOW_VALID);
    }
    if (st & PURSUIT_ST_ATT_VALID) {
        t->roll_cdeg = pursuit_centi_i16(in.roll_deg);
        t->pitch_cdeg = pursuit_centi_i16(in.pitch_deg);
        t->yaw_cdeg = pursuit_heading_cdeg(in.yaw_deg);
    }
    if (in.vbat_valid) {
        t->vbat_mv = pursuit_milli_u16(in.vbat_v);
        t->ibat_ca = pursuit_centi_i16(in.ibat_a);
        st |= PURSUIT_ST_VBAT_VALID;
    } else {
        st = (uint16_t)(st & ~PURSUIT_ST_VBAT_VALID);
    }
    t->throttle_pm = pursuit_permille(in.throttle);
    t->range_mm = in.range_m > 0.0f ? pursuit_milli_u16(in.range_m) : 0;
    t->front = pursuit_zone_state(in.front) == PURSUIT_ZONE_RESERVED ? pursuit_zone_word(PURSUIT_ZONE_BLIND, 0) : in.front;
    t->rear = pursuit_zone_state(in.rear) == PURSUIT_ZONE_RESERVED ? pursuit_zone_word(PURSUIT_ZONE_BLIND, 0) : in.rear;
    t->status = st;
    t->shield = in.shield;
    t->source = in.source <= PURSUIT_SRC_UART ? in.source : (uint8_t)PURSUIT_SRC_NONE;
    t->light = in.light <= PURSUIT_SHOW_HANDBACK ? in.light : (uint8_t)PURSUIT_SHOW_OFF;
    t->temp_c = in.temp_c;
    t->lq = (in.lq <= 100u) ? in.lq : (uint8_t)PURSUIT_LQ_UNKNOWN;
    t->land_in_ds = pursuit_land_in_ds(in.land_in_s);
    t->fc_hz = pursuit_q_u8((float)in.fc_hz);
    pursuit_onboard_telem_seal(t);
}
