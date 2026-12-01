#include "msp.h"

size_t msp_v1_encode(uint8_t *out, uint8_t cmd, const uint8_t *payload, uint8_t len)
{
    out[0] = '$';
    out[1] = 'M';
    out[2] = '<';
    out[3] = len;
    out[4] = cmd;
    uint8_t ck = (uint8_t)(len ^ cmd);
    for (uint8_t i = 0; i < len; ++i) {
        out[5 + i] = payload[i];
        ck ^= payload[i];
    }
    out[5 + len] = ck;
    return (size_t)6 + len;
}

size_t msp_set_raw_rc(uint8_t *out, const uint16_t *ch_us, uint8_t n)
{
    uint8_t p[2 * 18];
    if (n > 18) n = 18;
    for (uint8_t i = 0; i < n; ++i) {
        p[2 * i]     = (uint8_t)(ch_us[i] & 0xFF);
        p[2 * i + 1] = (uint8_t)(ch_us[i] >> 8);
    }
    return msp_v1_encode(out, MSP_SET_RAW_RC, p, (uint8_t)(2 * n));
}

uint8_t msp_crc8_dvb_s2(uint8_t crc, uint8_t byte)
{
    crc ^= byte;
    for (int i = 0; i < 8; ++i)
        crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0xD5) : (uint8_t)(crc << 1);
    return crc;
}

bool MspParser::feed(uint8_t b)
{
    switch (st_) {
    case IDLE:
        if (b == '$') st_ = PROTO;
        return false;
    case PROTO:
        if (b == 'M') { ver_ = 1; st_ = DIR; }
        else if (b == 'X') { ver_ = 2; st_ = DIR; }
        else resync(b);
        return false;
    case DIR:
        if (b == '<' || b == '>' || b == '!') {
            dir_ = (char)b;
            st_ = (ver_ == 1) ? V1_SIZE : V2_FLAG;
        } else {
            resync(b);
        }
        return false;

    case V1_SIZE:
        size_ = b;
        ck_ = b;
        if (size_ > MSP_MAX_PAYLOAD) { drop(); return false; }
        st_ = V1_CMD;
        return false;
    case V1_CMD:
        cmd_ = b;
        ck_ ^= b;
        got_ = 0;
        st_ = size_ ? V1_PAYLOAD : V1_CK;
        return false;
    case V1_PAYLOAD:
        buf_[got_++] = b;
        ck_ ^= b;
        if (got_ == size_) st_ = V1_CK;
        return false;
    case V1_CK:
        st_ = IDLE;
        if (b != ck_) { dropped_++; return false; }
        return true;

    case V2_FLAG:
        ck_ = msp_crc8_dvb_s2(0, b);
        st_ = V2_CMD_LO;
        return false;
    case V2_CMD_LO:
        cmd_ = b;
        ck_ = msp_crc8_dvb_s2(ck_, b);
        st_ = V2_CMD_HI;
        return false;
    case V2_CMD_HI:
        cmd_ |= (uint16_t)(b << 8);
        ck_ = msp_crc8_dvb_s2(ck_, b);
        st_ = V2_SIZE_LO;
        return false;
    case V2_SIZE_LO:
        size_ = b;
        ck_ = msp_crc8_dvb_s2(ck_, b);
        st_ = V2_SIZE_HI;
        return false;
    case V2_SIZE_HI:
        size_ |= (uint16_t)(b << 8);
        ck_ = msp_crc8_dvb_s2(ck_, b);
        if (size_ > MSP_MAX_PAYLOAD) { drop(); return false; }
        got_ = 0;
        st_ = size_ ? V2_PAYLOAD : V2_CK;
        return false;
    case V2_PAYLOAD:
        buf_[got_++] = b;
        ck_ = msp_crc8_dvb_s2(ck_, b);
        if (got_ == size_) st_ = V2_CK;
        return false;
    case V2_CK:
        st_ = IDLE;
        if (b != ck_) { dropped_++; return false; }
        return true;
    }
    st_ = IDLE;
    return false;
}
