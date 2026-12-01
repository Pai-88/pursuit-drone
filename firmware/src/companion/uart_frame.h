// Added 2026-11-18; protocol version 3 integrated 2026-11-22
/* The UART link to the onboard vision computer (the MaixCAM Lite, protocol version 3) and the companion's telemetry
 * and time-of-flight frames going back to it. Free of Arduino headers: host-tested in test/test_vision_link.
 *
 * Frame (both directions, little-endian; pursuit_link.h is the source of the constants):
 *
 *   0xA5 0x5A | LEN | INFO | PAYLOAD (LEN bytes) | FCRC lo, hi
 *
 *   LEN      names the payload: 42 (pursuit_onboard_cmd_t, MaixCAM -> companion), 55 (pursuit_onboard_telem_t) or
 *            58 (pursuit_tof_t, 4x4, companion -> MaixCAM); pursuit_frame_len_ok(). The framer also passes the laptop
 *            packet lengths, 34 and 38, as payloads (bench rigs and the framing tests); on the aircraft the companion
 *            takes only onboard commands from the UART (onboard_command()), never a laptop packet.
 *   INFO     companion -> board: PURSUIT_INFO_* bits (which source is in control). board -> companion: 0, ignored.
 *   PAYLOAD  the packet, byte for byte, with its own magic, version and CRC-16. The receiver still runs the packet's
 *            own validator and the sequence check on it, exactly as for a UDP packet.
 *   FCRC     CRC-16/CCITT-FALSE (pursuit_crc16) over LEN, INFO and PAYLOAD. Needed because INFO is not inside
 *            the payload CRC and tells the board whether it is flying the aircraft.
 *
 * Why a sync word and not COBS: UDP gives packet boundaries for free and a UART does not, so the receiver has to
 * find frames in a byte stream that may start mid-frame or carry noise. A sync word + length + CRC does that with
 * the CRC the link already has; COBS would add an encoder and decoder on both ends for the same result. The cost
 * of a sync word is that the same two bytes can appear inside a payload, so the receiver never trusts a candidate
 * until its CRC passes, and on any failure it backs up to the byte after the failed sync word and searches again
 * (it does not skip the failed candidate's claimed length). A frame that follows noise or a truncated frame is
 * therefore recovered whole, at most one longest frame (64 bytes, 1.4 ms at 460800) late. 0xA5 0x5A: alternating
 * bits, neither 0x00 (break) nor 0xFF (idle line), and not a byte of any packet magic.
 *
 * Load at 460800 baud, 8N1 (pursuit_link.h, calc): commands 48 bytes x 30 Hz = 1440 B/s; telemetry 61 bytes x 50 Hz
 * plus ToF frames 64 bytes x 30 Hz = 4970 B/s; against 46080 B/s each way: 3.1 % and 10.8 %, 13.9 % added.
 */
#ifndef PURSUIT_UART_FRAME_H
#define PURSUIT_UART_FRAME_H

#include <stddef.h>
#include <stdint.h>

#include "pursuit_link.h"

constexpr uint8_t  UART_SYNC0 = PURSUIT_FRAME_SYNC0;
constexpr uint8_t  UART_SYNC1 = PURSUIT_FRAME_SYNC1;
constexpr uint32_t UART_BAUD = PURSUIT_UART_BAUD;
constexpr size_t   UART_HEADER = PURSUIT_FRAME_HEADER;                /* sync, sync, LEN, INFO */
constexpr size_t   UART_TRAILER = PURSUIT_FRAME_TRAILER;              /* FCRC */
constexpr size_t   UART_MAX_PAYLOAD = PURSUIT_FRAME_MAX_PAYLOAD;      /* 58, the ToF frame */
constexpr size_t   UART_MAX_FRAME = PURSUIT_FRAME_MAX;                /* 64 */
constexpr size_t   UART_CMD_FRAME = UART_HEADER + sizeof(pursuit_cmd_t) + UART_TRAILER;                /* 40 */
constexpr size_t   UART_ONBOARD_CMD_FRAME = PURSUIT_FRAME_BYTES(PURSUIT_ONBOARD_CMD_LEN);           /* 48 */
constexpr size_t   UART_ONBOARD_TELEM_FRAME = PURSUIT_FRAME_BYTES(PURSUIT_ONBOARD_TELEM_LEN);       /* 61 */
constexpr size_t   UART_TOF_FRAME = PURSUIT_FRAME_BYTES(PURSUIT_TOF_LEN);                           /* 64 */

/* INFO bits, companion -> board. */
constexpr uint8_t UART_INFO_SRC_MASK   = PURSUIT_INFO_SRC_MASK;     /* CmdSource (source_arbiter.h): 0 none, 1 Wi-Fi, 2 UART */
constexpr uint8_t UART_INFO_WIFI_ALIVE = PURSUIT_INFO_WIFI_ALIVE;   /* a Wi-Fi command within the link timeout */
constexpr uint8_t UART_INFO_UART_ALIVE = PURSUIT_INFO_UART_ALIVE;   /* a UART command within the link timeout */

/* The payload lengths a frame may carry: the onboard ones, and the laptop packets. */
static inline bool uart_len_ok(uint8_t len)
{
    return pursuit_frame_len_ok(len) || len == sizeof(pursuit_cmd_t) || len == sizeof(pursuit_telem_t);
}

/* Writes one frame into out. Returns its size, or 0 if len is not a known payload length or cap is too small. */
size_t uart_frame_encode(uint8_t info, const void *payload, uint8_t len, uint8_t *out, size_t cap);

/* Byte-at-a-time receiver with backtracking resynchronisation. */
class UartDeframer {
public:
    /* Feed one received byte. True when it completed a frame whose FCRC checks; payload(), len() and info() then
     * describe it until the next feed(). At most one frame can complete per byte. */
    bool feed(uint8_t b);

    const uint8_t *payload() const { return out_; }
    uint8_t len() const { return out_len_; }
    uint8_t info() const { return out_info_; }

    /* The completed frame as a laptop command: true only for LEN 34 that also passes pursuit_cmd_valid(). */
    bool command(pursuit_cmd_t &c) const;
    /* The completed frame as an onboard command: true only for LEN 42 that passes pursuit_onboard_cmd_valid(). */
    bool onboard_command(pursuit_onboard_cmd_t &c) const;

    uint32_t frames() const { return frames_; }        /* frames whose FCRC passed */
    uint32_t crc_errors() const { return crc_err_; }   /* complete candidates whose FCRC failed */
    uint32_t bad_lengths() const { return bad_len_; }  /* sync word followed by an unknown LEN */
    uint32_t skipped() const { return skipped_; }      /* bytes discarded while searching */

private:
    void drop(size_t k);
    bool scan();

    uint8_t buf_[UART_MAX_FRAME];
    size_t  n_ = 0;
    uint8_t out_[UART_MAX_PAYLOAD];
    uint8_t out_len_ = 0, out_info_ = 0;
    uint32_t frames_ = 0, crc_err_ = 0, bad_len_ = 0, skipped_ = 0;
};

/* An onboard command in the companion's command struct: flags (bits 0 to 5, the gestures included), seq, the send
 * stamp, the four setpoints, the light claim. The camera frame's age and counter go beside it (CompanionInput). */
pursuit_cmd_t onboard_cmd_to_link(const pursuit_onboard_cmd_t &o);

/* Everything the onboard telemetry packet carries, in SI units and plain flags; onboard_telem_build() quantises it
 * with the header's saturating helpers and seals it. */
struct OnboardTelemIn {
    uint8_t  mode = 0, reason = 0, shield = 0, source = 0, light = 0;
    int8_t   temp_c = PURSUIT_TEMP_UNKNOWN;
    uint8_t  lq = PURSUIT_LQ_UNKNOWN;
    float    land_in_s = -1.0f;           /* negative: none pending */
    uint16_t fc_hz = 0;
    uint32_t seq = 0, clock_ms = 0, echo_t_ms = 0, echo_age_ms = 0;
    bool     height_valid = false;
    float    height_m = 0.0f, vz_ms = 0.0f;
    bool     flow_valid = false;
    float    vx_ms = 0.0f, vy_ms = 0.0f;
    float    roll_deg = 0.0f, pitch_deg = 0.0f, yaw_deg = 0.0f;
    bool     vbat_valid = false;
    float    vbat_v = 0.0f, ibat_a = 0.0f;
    float    throttle = 0.0f;
    float    range_m = 0.0f;              /* raw 3901-L0X range; <= 0 when none */
    uint16_t front = 0, rear = 0;         /* zone words */
    uint16_t status = 0;                  /* PURSUIT_ST_* */
};
void onboard_telem_build(const OnboardTelemIn &in, pursuit_onboard_telem_t *t);

#endif
