#include "fc_link.h"

namespace {
constexpr uint8_t MULTI_MAX_ERRORS = 3;   /* this many '!' replies to MSP_MULTIPLE_MSP: poll one command at a time */
constexpr uint8_t BOX_MAX_ERRORS = 3;     /* this many '!' replies to MSP_BOXIDS: give up, MSP OVERRIDE unknown */
}

int msp_status_mode_bit(const uint8_t *p, uint16_t size, int idx)
{
    if (idx < 0) return -1;
    if (idx < 32) {
        if (size < 10) return -1;
        return (p[6 + idx / 8] >> (idx % 8)) & 1;
    }
    if (size < 16) return -1;
    const int extra = p[15] & 0x0F;
    const int byte = (idx - 32) / 8;
    if (byte >= extra || 16 + byte >= size) return -1;
    return (p[16 + byte] >> ((idx - 32) % 8)) & 1;
}

size_t FcLink::poll(uint8_t *out, size_t cap)
{
    if (cap < 16) return 0;
    if (arm_pending_ != ARM_CMD_NONE) {           /* the arming command takes this tick's slot */
        const uint8_t v = (arm_pending_ == ARM_CMD_HOLD) ? 1 : 0;
        arm_sent_ = arm_pending_;
        arm_pending_ = ARM_CMD_NONE;
        return msp_v1_encode(out, MSP_SET_ARMING_DISABLED, &v, 1);
    }
    const uint32_t t = tick_++;
    if (!boxes_done_ && t % 5 == 0) {
        const uint8_t page = box_page_;
        return msp_v1_encode(out, MSP_BOXIDS, &page, 1);
    }
    if (multi_ok_) {
        n_req_ = 0;
        req_[n_req_++] = MSP_ATTITUDE;
        req_[n_req_++] = MSP_RAW_IMU;
        if (t % 5 == 0) req_[n_req_++] = MSP_STATUS_EX;
        if (t % 25 == 0) req_[n_req_++] = MSP_ANALOG;
        if (t % 25 == 0) req_[n_req_++] = MSP_RC;
        return msp_v1_encode(out, MSP_MULTIPLE_MSP, req_, n_req_);
    }
    uint8_t cmd;
    if (t % 25 == 0) cmd = MSP_ANALOG;
    else if (t % 25 == 10) cmd = MSP_RC;
    else if (t % 5 == 0) cmd = MSP_STATUS_EX;
    else cmd = (t & 1) ? MSP_RAW_IMU : MSP_ATTITUDE;
    return msp_v1_encode(out, cmd, nullptr, 0);
}

void FcLink::on_boxids(const uint8_t *p, uint16_t n)
{
    for (uint16_t i = 0; i < n; ++i) {
        const int idx = box_page_ * 32 + i;
        if (p[i] == PERMANENT_ID_MSP_OVERRIDE) ovr_idx_ = idx;
        if (p[i] == PERMANENT_ID_ARM) arm_idx_ = idx;
    }
    n_boxes_ = box_page_ * 32 + n;
    if (n == 32 && box_page_ < 3) box_page_++;   /* a full page: there may be another */
    else boxes_done_ = true;
}

void FcLink::decode(uint16_t cmd, const uint8_t *p, uint16_t n, uint32_t now_ms)
{
    switch (cmd) {
    case MSP_ATTITUDE:
        if (n < 6) return;
        st_.roll_deg = msp_i16(p) / 10.0f;
        st_.pitch_deg = msp_i16(p + 2) / 10.0f;   /* sign checked on the bench, HIL-02 */
        st_.yaw_deg = msp_i16(p + 4);
        st_.attitude_ms = now_ms;
        st_.have_attitude = true;
        break;
    case MSP_RAW_IMU:
        if (n < 12) return;
        for (int i = 0; i < 3; ++i) {
            st_.acc[i] = msp_i16(p + 2 * i);
            st_.gyro_dps[i] = msp_i16(p + 6 + 2 * i);
        }
        st_.imu_ms = now_ms;
        break;
    case MSP_ANALOG:
        if (n < 1) return;
        st_.vbat = (n >= 9) ? msp_u16(p + 7) / 100.0f : p[0] / 10.0f;
        if (n >= 3) st_.mah = msp_u16(p + 1);
        if (n >= 7) st_.ibat = msp_i16(p + 5) / 100.0f;
        st_.analog_ms = now_ms ? now_ms : 1;
        break;
    case MSP_RC: {
        const uint16_t off = (uint16_t)(2 * (RC_LQ_CHANNEL - 1));
        if (n >= off + 2) {
            st_.rc_lq_us = msp_u16(p + off);
            st_.rc_ms = now_ms;
        }
        break;
    }
    case MSP_STATUS:
    case MSP_STATUS_EX: {
        const int a = msp_status_mode_bit(p, n, arm_idx_);
        if (a < 0) return;
        const bool armed = a == 1;
        if (!armed && (st_.armed || !st_.status_ok)) st_.disarmed_since_ms = now_ms;
        st_.armed = armed;
        st_.status_ok = true;
        if (!armed) st_.disarmed_seen = true;
        st_.override_on = boxes_done_ && msp_status_mode_bit(p, n, ovr_idx_) == 1;
        st_.status_ms = now_ms;
        if (n > 10) st_.pid_profile = p[10];
        if (cmd == MSP_STATUS_EX && n > 14) st_.rate_profile = p[14];
        if (n >= 16) {
            const uint16_t ext = (uint16_t)(p[15] & 0x0F);
            const uint16_t af = (uint16_t)(16 + ext);          /* arming flag count, then the u32 flags */
            if (n >= af + 5) st_.arming_flags = (uint32_t)msp_i32(p + af + 1);
            if (cmd == MSP_STATUS_EX && n >= af + 11) st_.batt_profile = p[af + 10];
        }
        break;
    }
    default:
        break;
    }
}

void FcLink::on_frame(const MspParser &m, uint32_t now_ms)
{
    if (m.version() != 1 || (m.direction() != '>' && m.direction() != '!')) return;
    st_.have_reply = true;
    st_.reply_ms = now_ms;
    const uint16_t cmd = m.command();
    if (m.direction() == '!') {
        if (cmd == MSP_MULTIPLE_MSP && ++multi_err_ >= MULTI_MAX_ERRORS) multi_ok_ = false;
        if (cmd == MSP_SET_ARMING_DISABLED && arm_err_ < 65535u) arm_err_++;
        if (cmd == MSP_BOXIDS && !boxes_done_ && ++box_err_ >= BOX_MAX_ERRORS) {
            /* Give up rather than keep the BOXIDS request on every 5th tick, which is the only tick that asks for
             * STATUS. Override stays unknown (index -1), so the companion never applies throttle, but arm state and
             * the rest of the poll keep coming. */
            ovr_idx_ = -1;
            boxes_failed_ = true;
            boxes_done_ = true;
        }
        return;
    }
    if (cmd == MSP_SET_ARMING_DISABLED) {
        arm_acked_ = arm_sent_;                     /* an empty acknowledgement */
        return;
    }
    if (cmd != MSP_SET_RAW_RC) meter_.event(now_ms);
    const uint8_t *p = m.payload();
    const uint16_t n = m.size();
    if (cmd == MSP_BOXIDS) {
        on_boxids(p, n);
    } else if (cmd == MSP_MULTIPLE_MSP) {
        multi_err_ = 0;
        uint16_t pos = 0;
        for (uint8_t i = 0; i < n_req_ && pos < n; ++i) {
            const uint8_t len = p[pos];
            if (pos + 1u + len > n) break;            /* truncated: keep what parsed */
            decode(req_[i], p + pos + 1, len, now_ms);
            pos = (uint16_t)(pos + 1 + len);
        }
    } else {
        decode(cmd, p, n, now_ms);
    }
}
