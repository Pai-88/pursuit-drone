/* Small pieces of the companion's I/O loop, kept free of Arduino headers so the host tests drive them.
 *
 *   SeqGate          laptop command sequence check, with a restart rule
 *   FlowAccumulator  3901-L0X flow packets summed per loop tick over the real time they cover
 *   RangeSample      the newest 3901-L0X range, valid only for a distance >= 0 and quality > 0, and how many valid
 *                    readings in a row repeated the same millimetre value (a frozen sensor, review V-01)
 *   loop_next        50 Hz deadline that does not burst after a stall
 *   RateMeter        events per second, for the telemetry loop_hz field
 *   udp_drain        every pending datagram read whole and flushed, a bounded number per pass (review FW-03)
 *   wifi_may_run     the access point only while Betaflight reports disarmed (FRONTIER 2.3)
 *   arming_command   MSP_SET_ARMING_DISABLED: the pre-arm hold, its release, and the SAF-16 ground disarm
 *   lq_from_us       ELRS uplink link quality from CRSF channel 15 (review RF-02)
 */
#ifndef PURSUIT_COMPANION_IO_H
#define PURSUIT_COMPANION_IO_H

#include <stdint.h>

#include "pursuit_link.h"

/* Strictly-newer sequence check (pursuit_seq_newer), except that after silence_ms with nothing accepted the next
 * valid packet becomes the new baseline. A laptop restarted mid-session starts again at seq 1; without this rule
 * every packet it sends is "older" than the last one seen and the link stays locked until the XIAO is reset. */
struct SeqGate {
    uint32_t silence_ms = 1000;
    bool     have = false;
    uint32_t last_seq = 0;
    uint32_t last_ms = 0;          /* when the last packet was ACCEPTED */

    bool accept(uint32_t seq, uint32_t now_ms)
    {
        const bool silent = (uint32_t)(now_ms - last_ms) > silence_ms;
        if (have && !silent && !pursuit_seq_newer(seq, last_seq)) return false;
        have = true;
        last_seq = seq;
        last_ms = now_ms;
        return true;
    }
};

/* Sums every flow packet that arrived since the last take(). The counts in a packet cover the time since the
 * previous packet, so a batch covers (arrival of the last packet of the previous batch, arrival of its own last
 * packet]. That holds only if t_us is when the packet ARRIVED: main_companion.cpp stamps each frame in the flow
 * UART's receive callback, which runs a couple of symbol times after a burst ends (plus task wake-up latency).
 * Stamped at the loop's 20 ms drain instead, every batch spanned one loop period whatever the packets covered, so a
 * batch of two packets read as twice the speed. The counts telescope, so the long-run mean was right; each sample
 * was not. */
class FlowAccumulator {
public:
    uint32_t max_gap_us = 200000;  /* a longer gap is a stall, not a measurement: discard and rebase */

    void add(int32_t x, int32_t y, uint8_t quality, uint32_t t_us)
    {
        sx_ += x;
        sy_ += y;
        q_ = (n_ == 0 || quality < q_) ? quality : q_;
        n_++;
        t_last_ = t_us;
    }

    /* True with the batch's counts, worst quality and the time they cover; false if nothing usable. */
    bool take(int32_t &x, int32_t &y, uint8_t &quality, float &dt_s)
    {
        if (n_ == 0) return false;
        const bool have_base = based_;
        const uint32_t span = t_last_ - t_base_;
        x = sx_; y = sy_; quality = q_;
        dt_s = span * 1e-6f;
        t_base_ = t_last_;
        based_ = true;
        sx_ = sy_ = 0; n_ = 0;
        return have_base && span > 0 && span <= max_gap_us;
    }

private:
    int32_t sx_ = 0, sy_ = 0;
    uint8_t q_ = 0;
    int n_ = 0;
    uint32_t t_last_ = 0, t_base_ = 0;
    bool based_ = false;
};

/* The newest 3901-L0X range reading. An MSP2_SENSOR_RANGEFINDER frame with a negative distance means "no reading"
 * (out of range): it makes the range invalid at once and never becomes range_m. A quality-0 frame is no sample either
 * (review EC-05): it invalidates the range but is not a new sample for the height filter. Written by the flow UART's
 * receive task and read by the loop (under a lock in main_companion.cpp), so the age test is signed: a sample stamped
 * a moment after the loop read millis() is fresh, not 49 days old. */
struct RangeSample {
    float    m = 0.0f;           /* last valid distance, metres (never negative) */
    uint8_t  quality = 0;        /* of the latest frame */
    bool     no_reading = true;  /* the latest frame carried mm < 0, or none yet */
    uint32_t ms = 0;             /* arrival of the last valid distance */
    uint32_t count = 0;          /* valid distances so far: a change is a new sample for the height filter */
    int32_t  last_mm = -1;       /* the last valid distance, mm */
    uint16_t same_n = 0;         /* valid readings in a row with exactly that value (1 = it changed) */
    uint32_t frame_ms = 0;       /* arrival of the latest frame of any kind */
    bool     any_frame = false;

    void on_frame(uint8_t q, int32_t mm, uint32_t now_ms)
    {
        quality = q;
        frame_ms = now_ms;
        any_frame = true;
        no_reading = mm < 0;
        if (no_reading || q == 0) return;
        if (mm == last_mm) {
            if (same_n < 65535u) same_n++;
        } else {
            same_n = 1;
            last_mm = mm;
        }
        m = mm / 1000.0f;
        ms = now_ms;
        count++;
    }
    /* CompanionInput::range_valid: a distance >= 0, quality > 0, younger than stale_ms. */
    bool valid(uint32_t now_ms, uint32_t stale_ms) const
    {
        return !no_reading && quality > 0 && (int32_t)(now_ms - ms) < (int32_t)stale_ms;
    }
    /* The sensor is sending frames at all (a no-reading on the floor counts): the pre-arm interlock's check. */
    bool streaming(uint32_t now_ms, uint32_t stale_ms) const
    {
        return any_frame && (int32_t)(now_ms - frame_ms) < (int32_t)stale_ms;
    }
};

/* Next deadline of a fixed-period loop. After a stall of more than three periods it restarts from now instead of
 * running the missed ticks back to back: those passes would see dt near zero, which the altitude hold replaces by
 * 30 ms each, so a burst over-counted time in the integrator. */
static inline uint32_t loop_next(uint32_t next, uint32_t now, uint32_t period)
{
    if ((int32_t)(now - next) > (int32_t)(3 * period)) return now + period;
    return next + period;
}

/* Counts events in whole one-second windows; rate() is the count of the last complete window. */
class RateMeter {
public:
    void tick(uint32_t now_ms)
    {
        if (!started_) { started_ = true; t0_ = now_ms; }
        while ((uint32_t)(now_ms - t0_) >= 1000u) {
            rate_ = (uint16_t)(count_ > 65535u ? 65535u : count_);
            count_ = 0;
            t0_ += 1000u;
            if ((uint32_t)(now_ms - t0_) >= 1000u) { rate_ = 0; t0_ = now_ms; }   /* a long gap: nothing counted */
        }
    }
    void event(uint32_t now_ms) { tick(now_ms); count_++; }
    uint16_t rate(uint32_t now_ms) { tick(now_ms); return rate_; }

private:
    bool started_ = false;
    uint32_t t0_ = 0, count_ = 0;
    uint16_t rate_ = 0;
};

/* Every pending datagram on the command port, a bounded number per pass. Each is read into a buffer of the largest
 * datagram (cap) and flushed, so an oversize one never stays half-read: Arduino core 2.0.17's parsePacket() returns 0
 * while bytes of the last datagram remain (WiFiUdp.cpp), and one 65-byte datagram used to stop every later command
 * read until a reboot (review FW-03). on_command(buf, len) gets each datagram of the command size; the rest are
 * counted in foreign. Returns the number of datagrams read. Udp needs parsePacket(), read(buf, n) and flush(). */
template <class Udp, class F>
int udp_drain(Udp &u, uint8_t *buf, int cap, int max_per_pass, uint32_t &foreign, F on_command)
{
    int k = 0;
    while (k < max_per_pass) {
        const int n = u.parsePacket();
        if (n <= 0) break;
        const int len = u.read(buf, cap);
        u.flush();
        k++;
        if (len != n || len != (int)sizeof(pursuit_cmd_t)) {
            foreign++;
            continue;
        }
        on_command(buf, len);
    }
    return k;
}

/* The companion's access point may run. Always in the laptop bench build (in_flight_allowed); otherwise only while
 * Betaflight positively reports disarmed in a fresh STATUS, has done so for settle_ms, and the companion is on the
 * ground: no Wi-Fi beside the ELRS receiver while the aircraft can fly (FRONTIER section 2.3, review RF-01). */
static inline bool wifi_may_run(bool in_flight_allowed, bool fc_known_disarmed, uint32_t disarmed_for_ms,
                                bool companion_on_ground, uint32_t settle_ms = 2000)
{
    if (in_flight_allowed) return true;
    return fc_known_disarmed && companion_on_ground && disarmed_for_ms >= settle_ms;
}

/* MSP_SET_ARMING_DISABLED, payload 1 or 0 (Betaflight 2026.6.2 msp.c: 1 sets ARMING_DISABLED_MSP for this port and
 * disarms at once if armed; 0 clears it for this port). The companion never arms: the most it can do is let the
 * pilot's switch arm again. */
enum ArmCmd : uint8_t { ARM_CMD_NONE = 0, ARM_CMD_HOLD, ARM_CMD_RELEASE };

/* What to send this pass. While Betaflight is known armed, only the ground disarm (disarm_now, which the companion
 * raises on the floor or below 0.3 m only, SAF-16), repeated every disarm_repeat_ms until it is seen disarmed; never a
 * hold, which would disarm it in the air. While known disarmed, the interlock's hold or its release, on a change and
 * every refresh_ms (a rebooted Betaflight forgets it). While not known (a stale STATUS), nothing. */
static inline ArmCmd arming_command(bool known_armed, bool known_disarmed, bool hold_wanted, bool disarm_now,
                                    ArmCmd last_sent, uint32_t since_ms, uint32_t refresh_ms = 1000,
                                    uint32_t disarm_repeat_ms = 100)
{
    if (known_armed) {
        if (!disarm_now) return ARM_CMD_NONE;
        return (last_sent != ARM_CMD_HOLD || since_ms >= disarm_repeat_ms) ? ARM_CMD_HOLD : ARM_CMD_NONE;
    }
    if (!known_disarmed) return ARM_CMD_NONE;
    const ArmCmd want = hold_wanted ? ARM_CMD_HOLD : ARM_CMD_RELEASE;
    return (want != last_sent || since_ms >= refresh_ms) ? want : ARM_CMD_NONE;
}

/* ELRS uplink link quality, %, from CRSF channel 15 in microseconds (ExpressLRS 3.x outside 16-channel full
 * resolution: 988 us = 0 %, 2012 us = 100 %). 255 (PURSUIT_LQ_UNKNOWN) for no reading. */
static inline uint8_t lq_from_us(uint16_t us)
{
    if (us < 900 || us > 2100) return (uint8_t)PURSUIT_LQ_UNKNOWN;
    const float q = (us - 988.0f) / 10.24f;
    return (uint8_t)(q <= 0.0f ? 0 : (q >= 100.0f ? 100 : (int)(q + 0.5f)));
}

#endif
