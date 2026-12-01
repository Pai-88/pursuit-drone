/* What the companion asks the Betaflight flight controller each tick, and what it learns from the replies.
 *
 * Budget (checked against Betaflight 2026.6.2 src/main/msp/msp_serial.c): the serial task handles ONE
 * MSP command per port per run, and runs at serial_update_rate_hz (default 100, CLI range 100 to 2000). The old loop
 * sent SET_RAW_RC + STATUS + ATTITUDE + RAW_IMU every 20 ms plus ANALOG at 5 Hz, about 205 commands/s against at
 * most 100 handled: the queue grew in the UART buffer and the stick frames aged. Now each 20 ms tick sends exactly
 * two commands: SET_RAW_RC and one poll. The poll is MSP_MULTIPLE_MSP (id 230; payload = the wanted command ids, one
 * byte each; reply = for each id in order, a length byte then that command's normal reply payload), asking for
 * ATTITUDE + RAW_IMU every tick, STATUS_EX every 5th, ANALOG and RC every 25th. If the flight controller answers 230
 * with an error, the poll falls back to one plain command per tick in rotation. The CLI file also raises
 * serial_update_rate_hz to 500 so two commands per tick have margin. An arming command (MSP_SET_ARMING_DISABLED)
 * takes the poll's place on the tick it is sent.
 *
 * MSP OVERRIDE state: MSP_STATUS reports active modes as bits indexed by position in the MSP_BOXIDS
 * list, not by box id. The companion asks MSP_BOXIDS once at start (pages of 32) and finds permanent id 50
 * (MSP OVERRIDE) and 0 (ARM) in it. Until it has, override_on stays false and the companion never applies throttle.
 * If the flight controller answers MSP_BOXIDS with an error three times, the companion stops asking: the override bit
 * stays unknown (no throttle, ever, this boot) and STATUS polling carries on for the arm state.
 *
 * STATUS_EX (Betaflight 2026.6.2 msp.c, the same layout as STATUS but for bytes 13 and 14): u16 cycle time, u16 I2C
 * errors, u16 sensors, u32 mode bits (offset 6), u8 PID profile (10), u16 load, u8 PID profile count (13), u8 rate
 * profile (14), u8 extension byte count n (15), n mode bytes, u8 arming flag count, u32 arming disable flags, u8 config
 * state, u16 CPU temperature, u8 rate profile count, u8 battery profile count, u8 battery profile (26 + n). The
 * companion takes throttle only on PID, rate and battery profile 0 (review FC-04: another profile reverts the angle
 * limit to 60 deg and the output limit to 100 %).
 *
 * Free of Arduino headers: host-tested.
 */
#ifndef PURSUIT_COMPANION_FC_LINK_H
#define PURSUIT_COMPANION_FC_LINK_H

#include <stddef.h>
#include <stdint.h>

#include "companion_io.h"
#include "msp.h"

struct FcState {
    float    roll_deg = 0, pitch_deg = 0, yaw_deg = 0;
    int16_t  acc[3] = {0, 0, 0};          /* MSP_RAW_IMU raw counts (scale learned by AccScaleLearner) */
    float    gyro_dps[3] = {0, 0, 0};
    float    vbat = 0;                    /* loaded pack volts; 0 = unknown */
    float    ibat = 0;                    /* amps (MSP_ANALOG, 0.01 A) */
    float    mah = 0;                     /* drawn since Betaflight's power-up */
    uint32_t analog_ms = 0;               /* when vbat was decoded (0: never) */
    bool     status_ok = false;           /* at least one MSP_STATUS decoded */
    bool     armed = false;
    bool     override_on = false;         /* MSP OVERRIDE box active (the pilot's switch); false until boxes known */
    bool     disarmed_seen = false;       /* MSP_STATUS has shown DISARMED since boot */
    uint32_t disarmed_since_ms = 0;
    uint8_t  pid_profile = 0xFF, rate_profile = 0xFF, batt_profile = 0xFF;   /* 0xFF: not reported */
    uint32_t arming_flags = 0;            /* Betaflight's arming disable flags */
    uint16_t rc_lq_us = 0;                /* CRSF channel 15 (0: not read) */
    uint32_t rc_ms = 0;
    uint32_t attitude_ms = 0, imu_ms = 0, status_ms = 0, reply_ms = 0;
    bool     have_reply = false;
    bool     have_attitude = false;       /* at least one MSP_ATTITUDE decoded */
};

/* Bit idx of the active-mode set in an MSP_STATUS payload: the u32 at offset 6 holds bits 0..31; byte 15 counts the
 * extension bytes that follow from offset 16. -1 if the payload does not carry that bit. */
int msp_status_mode_bit(const uint8_t *p, uint16_t size, int idx);

class FcLink {
public:
    static constexpr uint8_t PERMANENT_ID_ARM = 0;
    static constexpr uint8_t PERMANENT_ID_MSP_OVERRIDE = 50;
    static constexpr uint32_t ALIVE_MS = 150;
    static constexpr uint32_t ATTITUDE_FRESH_MS = 100;
    static constexpr uint8_t RC_LQ_CHANNEL = 15;    /* 1-based CRSF channel carrying ELRS uplink LQ */

    /* The one poll frame for this tick (plus nothing else). Returns its length. */
    size_t poll(uint8_t *out, size_t cap);
    /* Queue an arming command; it goes out instead of the next poll. */
    void send_arming(ArmCmd c) { if (c != ARM_CMD_NONE) arm_pending_ = c; }
    /* Feed every complete frame from the flight controller's UART. */
    void on_frame(const MspParser &m, uint32_t now_ms);

    const FcState &state() const { return st_; }
    bool alive(uint32_t now_ms) const { return st_.have_reply && (uint32_t)(now_ms - st_.reply_ms) <= ALIVE_MS; }
    /* An MSP_ATTITUDE reply within ATTITUDE_FRESH_MS. Other replies keep the link alive but say nothing about the
     * attitude, which the tilt correction and the take-off level check need. */
    bool attitude_fresh(uint32_t now_ms) const
    {
        return st_.have_attitude && (uint32_t)(now_ms - st_.attitude_ms) < ATTITUDE_FRESH_MS;
    }
    /* PID, rate and battery profile all 0 (a field Betaflight does not report does not fail it). */
    bool profiles_ok() const
    {
        return st_.pid_profile == 0 && (st_.rate_profile == 0 || st_.rate_profile == 0xFF) &&
               (st_.batt_profile == 0 || st_.batt_profile == 0xFF);
    }
    /* Box list finished, or given up after repeated error replies (then override_index() is -1). */
    bool boxes_known() const { return boxes_done_; }
    bool boxes_failed() const { return boxes_failed_; }
    int  override_index() const { return ovr_idx_; }
    bool multi_ok() const { return multi_ok_; }
    /* The last arming command Betaflight acknowledged, and how many it refused. */
    ArmCmd arming_acked() const { return arm_acked_; }
    uint16_t arming_errors() const { return arm_err_; }
    ArmCmd arming_sent() const { return arm_sent_; }
    /* Poll replies per second over the last whole second (SET_RAW_RC acknowledgements not counted): about 50 when
     * every poll is answered. Goes in telemetry loop_hz. */
    uint16_t replies_per_s(uint32_t now_ms) { return meter_.rate(now_ms); }

private:
    void decode(uint16_t cmd, const uint8_t *p, uint16_t n, uint32_t now_ms);
    void on_boxids(const uint8_t *p, uint16_t n);

    FcState  st_;
    uint32_t tick_ = 0;
    bool     multi_ok_ = true;
    uint8_t  multi_err_ = 0;
    uint8_t  req_[6] = {0, 0, 0, 0, 0, 0};   /* ids of the last MSP_MULTIPLE_MSP request, in order */
    uint8_t  n_req_ = 0;
    bool     boxes_done_ = false;
    bool     boxes_failed_ = false;
    uint8_t  box_err_ = 0;
    uint8_t  box_page_ = 0;               /* next MSP_BOXIDS page to ask for */
    int      n_boxes_ = 0;
    int      ovr_idx_ = -1, arm_idx_ = 0; /* ARM is the first box Betaflight lists; confirmed from MSP_BOXIDS */
    ArmCmd   arm_pending_ = ARM_CMD_NONE, arm_sent_ = ARM_CMD_NONE, arm_acked_ = ARM_CMD_NONE;
    uint16_t arm_err_ = 0;
    RateMeter meter_;
};

#endif
