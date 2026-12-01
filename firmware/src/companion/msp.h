/* MSP framing for the companion: v1 to and from the Betaflight flight
 * controller, v2 from the MATEK 3901-L0X flow and range sensor.
 *
 *   v1:  '$' 'M' dir size cmd payload[size] xor(size, cmd, payload)
 *   v2:  '$' 'X' dir flag cmd_lo cmd_hi size_lo size_hi payload crc8_dvb_s2(flag..payload)
 *
 * dir is '<' toward the flight controller, '>' from it, '!' an error reply.
 * The 3901-L0X pushes v2 frames with dir '<': it addresses a flight
 * controller, and here the companion stands in that position.
 *
 * Free of Arduino headers: compiled into the host tests as well.
 */
#ifndef PURSUIT_COMPANION_MSP_H
#define PURSUIT_COMPANION_MSP_H

#include <stddef.h>
#include <stdint.h>

/* Betaflight MSP v1 command ids used here (checked against Betaflight 2026.6.2 src/main/msp/msp_protocol.h, msp.c) */
static constexpr uint8_t MSP_SET_ARMING_DISABLED = 99;   /* in: u8 1 = hold arming disabled (disarms at once if armed), 0 = release */
static constexpr uint8_t MSP_STATUS     = 101;  /* ... u32 active-mode bits at offset 6 (bit = index in MSP_BOXIDS; ARM is 0) */
static constexpr uint8_t MSP_RAW_IMU    = 102;  /* int16 acc[3] RAW sensor counts (NOT 512 per g), gyro[3] deg/s, mag[3] */
static constexpr uint8_t MSP_RC         = 105;  /* u16 channel microseconds, AETR then AUX; CRSF channel 15 is ELRS uplink LQ */
static constexpr uint8_t MSP_ATTITUDE   = 108;  /* int16 roll, pitch (0.1 deg), int16 yaw (deg) */
static constexpr uint8_t MSP_ANALOG     = 110;  /* u8 vbat (0.1 V), u16 mAh, u16 rssi, i16 amps (0.01 A), u16 vbat (0.01 V) */
static constexpr uint8_t MSP_BOXIDS     = 119;  /* in: optional u8 page; out: u8 permanent box id per active box, 32 a page */
static constexpr uint8_t MSP_SET_RAW_RC = 200;  /* N x u16 microseconds, AETR order */
static constexpr uint8_t MSP_STATUS_EX  = 150;  /* MSP_STATUS with the PID profile count and the rate profile at 13, 14 */
static constexpr uint8_t MSP_MULTIPLE_MSP = 230; /* in: u8 command ids; out: per id, u8 length + that reply */

/* MSP v2 sensor ids pushed by the 3901-L0X (INAV sensor messages) */
static constexpr uint16_t MSP2_SENSOR_RANGEFINDER = 0x1F01;  /* u8 quality, i32 distance_mm (<0: no reading) */
static constexpr uint16_t MSP2_SENSOR_OPTIC_FLOW  = 0x1F02;  /* u8 quality, i32 motion_x, i32 motion_y */

static constexpr size_t MSP_MAX_PAYLOAD = 128;   /* the largest MULTIPLE reply (ATTITUDE, RAW_IMU, STATUS_EX, ANALOG, RC) is about 100 */

/* Writes a v1 frame into out (needs 6 + len bytes). Returns the frame length. */
size_t msp_v1_encode(uint8_t *out, uint8_t cmd, const uint8_t *payload, uint8_t len);

/* MSP_SET_RAW_RC with n channels in microseconds. Returns the frame length. */
size_t msp_set_raw_rc(uint8_t *out, const uint16_t *ch_us, uint8_t n);

uint8_t msp_crc8_dvb_s2(uint8_t crc, uint8_t byte);

/* Byte-at-a-time decoder for both versions. A frame with a bad checksum, an
 * oversize length or a broken header is dropped and the parser resynchronises
 * on the next '$'. */
class MspParser {
public:
    /* Returns true when b completes a valid frame. */
    bool feed(uint8_t b);

    uint8_t  version() const { return ver_; }      /* 1 or 2 */
    char     direction() const { return dir_; }    /* '<', '>' or '!' */
    uint16_t command() const { return cmd_; }
    uint16_t size() const { return size_; }
    const uint8_t *payload() const { return buf_; }
    uint32_t dropped() const { return dropped_; }

private:
    enum State : uint8_t { IDLE, PROTO, DIR, V1_SIZE, V1_CMD, V1_PAYLOAD, V1_CK,
                           V2_FLAG, V2_CMD_LO, V2_CMD_HI, V2_SIZE_LO, V2_SIZE_HI,
                           V2_PAYLOAD, V2_CK };
    void drop() { dropped_++; st_ = IDLE; }
    /* A broken header byte may itself be the '$' of the next frame. */
    void resync(uint8_t b) { drop(); if (b == '$') st_ = PROTO; }

    State    st_ = IDLE;
    uint8_t  ver_ = 0;
    char     dir_ = 0;
    uint16_t cmd_ = 0;
    uint16_t size_ = 0;
    uint16_t got_ = 0;
    uint8_t  ck_ = 0;
    uint8_t  buf_[MSP_MAX_PAYLOAD];
    uint32_t dropped_ = 0;
};

/* Little-endian field readers for payloads. */
static inline int16_t msp_i16(const uint8_t *p) { return (int16_t)(p[0] | (p[1] << 8)); }
static inline uint16_t msp_u16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static inline int32_t msp_i32(const uint8_t *p)
{
    return (int32_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24));
}

#endif
