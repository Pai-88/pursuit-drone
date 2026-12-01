/* Host tests for the brushless companion (src/companion).
 *
 * The properties that matter for flight, each written so the old failure it
 * guards against would fail it:
 *   - stick signs and limits (an inverted axis or a 2000 us roll is a crash)
 *   - MSP frames byte-exact against hand-built frames
 *   - a stale laptop command is never replayed after the link drops,
 *     whatever the link-loss policy returns
 *   - no height, no altitude hold: the companion goes silent and the pilot
 *     gets the sticks
 *   - landing ends in GROUNDED and only an operator un-arm/re-arm restarts
 */
#include <math.h>
#include <string.h>
#include <unity.h>

#include "companion/companion.h"
#include "companion/msp.h"
#include "companion/estimator.h"
#include "companion/companion_io.h"
#include "companion/fc_link.h"
#include "companion/tof.h"
#include <stdio.h>
#include <stdlib.h>
#include "../test_interop/interop_vectors.h"   /* Mode-logic tests: past the boot latch (it has its own tests), and with the shield's sideways cap opened so the stick
 * values are the commands. With no side sensors the cap is 0.3 m/s, and without flow the drag-model bound takes a
 * roll command away within about a second (shield.h); the shield's own rules are tested in test_shield, and on the
 * companion with flight_cfg(), the configuration as built. */
static CompanionConfig bench_cfg()
{
    CompanionConfig c;
    c.boot_latched = false;
    c.shield.side_speed_ms = 100.0f;
    return c;
}

/* The configuration as built, past the boot latch. */
static CompanionConfig flight_cfg()
{
    CompanionConfig c;
    c.boot_latched = false;           /* the latch has its own tests */
    return c;
}

void setUp() {}
void tearDown() {}

static pursuit_cmd_t cmd(uint8_t flags, float roll, float pitch, float yaw, float alt)
{
    pursuit_cmd_t c{};
    c.magic = PURSUIT_CMD_MAGIC;
    c.version = PURSUIT_PROTOCOL_VERSION;
    c.flags = flags;
    c.roll = roll;
    c.pitch = pitch;
    c.yaw_rate = yaw;
    c.alt_sp = alt;
    return c;
}

/* A clear room for the shield and the interlock: the front sensor streaming with its nearest counted return 4 m away
 * and a guaranteed range of 3 m, and a rear sensor streaming clear at 4 m (guaranteed 0.8 m). Test numbers. */
static ShieldView clear_view()
{
    ShieldView v;
    v.front.state = SECTOR_STREAMING;
    v.front.d_m = 4.0f;
    v.front.guard_m = 3.0f;
    v.rear.state = SECTOR_STREAMING;
    v.rear.d_m = 4.0f;
    v.rear.guard_m = 0.8f;
    return v;
}

static CompanionInput in_with(bool fresh, const pursuit_cmd_t &c, float range, bool rv = true)
{
    CompanionInput in{};
    in.new_cmd = fresh;
    in.cmd = c;
    in.range_m = range;
    in.range_valid = rv;
    in.range_new = rv;
    in.att_valid = true;              /* MSP_ATTITUDE fresh */
    in.fc_armed = true;               /* flight controller armed, MSP OVERRIDE on, answering: in control */
    in.fc_override_on = true;
    in.fc_alive = true;
    in.vbat = 3.90f;                  /* a fresh, healthy cell */
    in.vbat_age_s = 0.0f;
    in.tof = clear_view();
    return in;
}

/* The same pass with Betaflight known disarmed (a fresh MSP_STATUS that says so). */
static CompanionInput disarmed(CompanionInput in)
{
    in.fc_armed = false;
    in.fc_disarmed = true;
    in.fc_disarmed_seen = true;
    return in;
}

/* The pilot's ARM edge with MSP OVERRIDE on: one pass known disarmed, then one armed, the command k and the range on
 * both. Returns the armed pass. */
static CompanionOutput arm_edge(Companion &c, const pursuit_cmd_t &k, float range = 0.0f, bool rv = false)
{
    c.step(disarmed(in_with(true, k, range, rv)), 0.02f);
    return c.step(in_with(true, k, range, rv), 0.02f);
}

/* From the floor into the air under command k (ARMED and ALT_HOLD): the ARM edge, the props at idle for
 * takeoff_delay_s, the ramp to its cap with the range blind, the hand-over at 0.12 m, then the range moves at 1 m/s to
 * h (faster than the hold's setpoint slews: the ramp's surplus at work, as in the D-01 test) and stays there 0.5 s. */
static CompanionOutput airborne(Companion &c, const pursuit_cmd_t &k, float h)
{
    CompanionOutput o = arm_edge(c, k);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    float prev = -1.0f;
    for (int i = 0; i < 300 && !(o.throttle > 0.0f && o.throttle == prev); ++i) {
        prev = o.throttle;
        o = c.step(in_with(true, k, 0.0f, false), 0.02f);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    float r = 0.12f;
    o = c.step(in_with(true, k, r), 0.02f);
    TEST_ASSERT_TRUE(o.mode == COMP_FOLLOW || o.mode == COMP_HOLD);
    while (fabsf(r - h) > 1e-4f) {
        r = r < h ? fminf(h, r + 0.02f) : fmaxf(h, r - 0.02f);
        o = c.step(in_with(true, k, r), 0.02f);
    }
    for (int i = 0; i < 25; ++i) o = c.step(in_with(true, k, h), 0.02f);
    return o;
}

static const uint8_t FLY = PURSUIT_FLAG_ARMED | PURSUIT_FLAG_ALT_HOLD;
static const float DT = 0.02f;

/* ---------------- sticks ---------------- */

void test_idle_streams_neutral_with_throttle_low()
{
    Companion c(bench_cfg());
    const CompanionOutput o = c.step(disarmed(in_with(false, pursuit_cmd_t{}, 0.0f, false)), DT);
    TEST_ASSERT_TRUE(o.stream);
    TEST_ASSERT_EQUAL_UINT8(COMP_IDLE, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[3]);
}

void test_stick_signs_follow_the_link_protocol()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    /* +roll right wing down, +pitch nose down, +yaw clockwise: all above 1500 */
    const CompanionOutput o = c.step(in_with(true, cmd(FLY, 5.0f, 5.0f, 20.0f, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1600, o.ch[0]);   /* 5/25 of 500 */
    TEST_ASSERT_EQUAL_UINT16(1600, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1550, o.ch[3]);   /* 20/200 of 500 */
}

void test_follow_envelope_clamps_angle_and_yaw()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    const CompanionOutput o = c.step(in_with(true, cmd(FLY, -40.0f, 90.0f, 500.0f, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT16(1260, o.ch[0]);   /* -12 deg */
    TEST_ASSERT_EQUAL_UINT16(1740, o.ch[1]);   /* +12 deg */
    TEST_ASSERT_EQUAL_UINT16(1615, o.ch[3]);   /* 46 deg/s */
    TEST_ASSERT_TRUE(o.ch[2] <= 1858);         /* max_throttle 0.85: 1050 + 950 x 0.85 */
}

void test_climb_command_raises_throttle_above_hover()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 0.3f), 0.3f);
    CompanionOutput o{};
    for (int i = 0; i < 25; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.3f), DT);
    TEST_ASSERT_TRUE(o.throttle > 0.45f);
}

/* ---------------- MSP framing ---------------- */

void test_set_raw_rc_frame_is_byte_exact()
{
    const uint16_t ch[4] = {1500, 1500, 1000, 1500};
    uint8_t f[32];
    const size_t n = msp_set_raw_rc(f, ch, 4);
    const uint8_t want[] = {'$', 'M', '<', 8, 200, 0xDC, 0x05, 0xDC, 0x05, 0xE8, 0x03, 0xDC, 0x05, 0};
    uint8_t ck = 8 ^ 200;
    for (int i = 5; i < 13; ++i) ck ^= want[i];
    TEST_ASSERT_EQUAL_UINT32(14, n);
    TEST_ASSERT_EQUAL_UINT8_ARRAY(want, f, 13);
    TEST_ASSERT_EQUAL_UINT8(ck, f[13]);
}

static size_t v2_frame(uint8_t *f, uint16_t cmd_id, const uint8_t *p, uint16_t len)
{
    f[0] = '$'; f[1] = 'X'; f[2] = '<'; f[3] = 0;
    f[4] = cmd_id & 0xFF; f[5] = cmd_id >> 8; f[6] = len & 0xFF; f[7] = len >> 8;
    memcpy(f + 8, p, len);
    uint8_t ck = 0;
    for (size_t i = 3; i < 8u + len; ++i) ck = msp_crc8_dvb_s2(ck, f[i]);
    f[8 + len] = ck;
    return 9u + len;
}

void test_v2_rangefinder_frame_parses_after_garbage()
{
    const uint8_t p[5] = {200, 0xE8, 0x03, 0, 0};   /* quality 200, 1000 mm */
    uint8_t f[32];
    const size_t n = v2_frame(f, MSP2_SENSOR_RANGEFINDER, p, 5);
    MspParser m;
    const uint8_t junk[] = {0x00, '$', 'Q', 0x55, '$', 'M'};
    for (uint8_t b : junk) TEST_ASSERT_FALSE(m.feed(b));
    bool done = false;
    for (size_t i = 0; i < n; ++i) done = m.feed(f[i]);
    TEST_ASSERT_TRUE(done);
    TEST_ASSERT_EQUAL_UINT16(MSP2_SENSOR_RANGEFINDER, m.command());
    TEST_ASSERT_EQUAL_INT32(1000, msp_i32(m.payload() + 1));
}

void test_v2_frame_with_bad_crc_is_dropped()
{
    const uint8_t p[5] = {200, 0xE8, 0x03, 0, 0};
    uint8_t f[32];
    const size_t n = v2_frame(f, MSP2_SENSOR_RANGEFINDER, p, 5);
    f[n - 1] ^= 0x01;
    MspParser m;
    bool done = false;
    for (size_t i = 0; i < n; ++i) done = done || m.feed(f[i]);
    TEST_ASSERT_FALSE(done);
    TEST_ASSERT_EQUAL_UINT32(1, m.dropped());
}

void test_v1_attitude_reply_parses()
{
    /* roll -12.3 deg, pitch 4.5 deg, yaw 270 deg */
    const uint8_t p[6] = {0x85, 0xFF, 0x2D, 0x00, 0x0E, 0x01};
    uint8_t f[16];
    const size_t n = msp_v1_encode(f, MSP_ATTITUDE, p, 6);
    f[2] = '>';
    MspParser m;
    bool done = false;
    for (size_t i = 0; i < n; ++i) done = m.feed(f[i]);
    TEST_ASSERT_TRUE(done);
    TEST_ASSERT_EQUAL_INT16(-123, msp_i16(m.payload()));
    TEST_ASSERT_EQUAL_INT16(45, msp_i16(m.payload() + 2));
    TEST_ASSERT_EQUAL_INT16(270, msp_i16(m.payload() + 4));
}

/* ---------------- safety behaviour ---------------- */

void test_link_loss_never_replays_the_last_command()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 10.0f, -8.0f, 30.0f, 1.0f), 1.0f);
    for (int i = 0; i < 50; ++i) c.step(in_with(true, cmd(FLY, 10.0f, -8.0f, 30.0f, 1.0f), 1.0f), DT);
    /* packets stop; keep stepping for 5 s */
    for (int i = 0; i < 250; ++i) {
        const CompanionOutput o = c.step(in_with(false, pursuit_cmd_t{}, 1.0f), DT);
        const float t = (i + 1) * DT;
        if (t > PURSUIT_LINK_TIMEOUT_MS / 1000.0f + DT) {
            TEST_ASSERT_TRUE(!o.stream || (o.ch[0] == 1500 && o.ch[1] == 1500 && o.ch[3] == 1500));
            TEST_ASSERT_NOT_EQUAL(COMP_FOLLOW, o.mode);
        }
    }
}

void test_alt_hold_without_height_and_a_silent_fc_hands_back_to_the_pilot()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
    in.fc_alive = false;
    const CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_FALSE(o.stream);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
}

void test_range_beyond_tilt_limit_is_not_a_height()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    in.roll_deg = 40.0f;
    const CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_FALSE(o.height_valid);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);      /* the range-loss landing: never a height from a slant range */
    TEST_ASSERT_TRUE(o.stream);
}

void test_unarm_lands_then_grounds_and_needs_a_rearm_cycle()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    for (int i = 0; i < 50; ++i) c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);
    /* operator releases arm: controlled descent, never a cut in the air */
    CompanionOutput o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_TRUE(o.throttle >= 0.15f);
    /* touchdown: range under 5 cm for 0.3 s */
    int steps = 0;
    while (o.mode != COMP_GROUNDED && steps++ < 40)
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 1.0f), 0.03f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_TRUE(steps >= 14 && steps <= 17);   /* 0.3 s dwell at 50 Hz */
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_TRUE(o.ground_disarm);               /* landed on the floor: the props stop (SAF-16) */
    /* ARM appearing again in the command, Betaflight still armed: stays on the ground */
    for (int i = 0; i < 10; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.03f), DT);
    TEST_ASSERT_TRUE(o.mode == COMP_GROUNDED);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
}

void test_grounded_rearm_cycle_takes_off_by_the_ramp()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 0.5f), 0.5f);
    CompanionOutput o{};
    for (int i = 0; i < 30; ++i) o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0), 0.03f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    /* the pilot's ARM cycle (disarmed, then armed): a valid 3 cm reading on the floor is under the hand-over height,
     * so the ramp takes off, not the hold */
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f), 0.03f, true);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

void test_link_returning_after_handback_does_not_resume_by_itself()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput off = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    off.fc_override_on = false;                                         /* pilot flicks override off: HANDBACK */
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, c.step(off, DT).mode);
    CompanionOutput o{};
    for (int i = 0; i < 10; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    TEST_ASSERT_FALSE(o.stream);
}

void test_vision_failsafe_levels_and_holds()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    for (int i = 0; i < 10; ++i) c.step(in_with(true, cmd(FLY, 8.0f, 8.0f, 20.0f, 1.0f), 1.0f), DT);
    const CompanionOutput o =
        c.step(in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 8.0f, 8.0f, 20.0f, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[3]);
}

/* ---------------- link-loss policy ---------------- */

void test_policy_table()
{
    TEST_ASSERT_EQUAL_UINT8(LL_HANDBACK, link_loss_policy(0.0f, false, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(LL_HANDBACK, link_loss_policy(10.0f, false, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(LL_DESCEND, link_loss_policy(0.0f, true, 0.10f));
    TEST_ASSERT_EQUAL_UINT8(LL_HOLD, link_loss_policy(0.0f, true, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(LL_HOLD, link_loss_policy(1.99f, true, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(LL_DESCEND, link_loss_policy(2.0f, true, 1.0f));
}

static Companion flying_at(float h)
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 4.0f, 0, 0, h), h);
    for (int i = 0; i < 50; ++i) c.step(in_with(true, cmd(FLY, 4.0f, 0, 0, h), h), DT);
    return c;
}

void test_short_dropout_holds_then_resumes_follow()
{
    Companion c = flying_at(1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 50; ++i) {                     /* 1.0 s of silence */
        o = c.step(in_with(false, pursuit_cmd_t{}, 1.0f), DT);
        if ((i + 1) * DT > 0.42f) TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    }
    o = c.step(in_with(true, cmd(FLY, 4.0f, 0, 0, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1580, o.ch[0]);
}

void test_long_loss_lands_and_ignores_the_link_coming_back()
{
    Companion c = flying_at(1.0f);
    CompanionOutput o{};
    float h = 1.0f;
    int t_descend = -1;
    for (int i = 0; i < 600 && o.mode != COMP_GROUNDED; ++i) {
        const bool back = i >= 200;                    /* packets return after 4 s */
        if (o.mode == COMP_DESCEND) h = h > 0.6f * DT ? h - 0.6f * DT : 0.02f;
        o = c.step(in_with(back, cmd(FLY, 4.0f, 0, 0, 1.0f), h), DT);
        if (o.mode == COMP_DESCEND && t_descend < 0) t_descend = i;
        if (back && o.mode != COMP_GROUNDED) TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    }
    /* 0.4 s timeout + 2.0 s hold */
    TEST_ASSERT_INT_WITHIN(2, 120, t_descend);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
}

void test_loss_without_height_lands_blind_while_the_fc_answers()
{
    Companion c = flying_at(1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 30; ++i) o = c.step(in_with(false, pursuit_cmd_t{}, 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);   /* sink below hover, never the pilot's loose stick */
    TEST_ASSERT_TRUE(o.stream);
    Companion d = flying_at(1.0f);
    CompanionInput in = in_with(false, pursuit_cmd_t{}, 0.0f, false);
    in.fc_alive = false;                                /* nothing to land with: the pilot */
    for (int i = 0; i < 30; ++i) o = d.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    TEST_ASSERT_FALSE(o.stream);
}

void test_loss_near_the_floor_lands_at_once()
{
    Companion c = flying_at(0.10f);
    CompanionOutput o{};
    for (int i = 0; i < 22; ++i) o = c.step(in_with(false, pursuit_cmd_t{}, 0.10f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
}

/* ---------------- take-off and landing with the sensor blind near the floor (no legs) ---------------- */

void test_takeoff_from_the_floor_ramps_then_hands_to_alt_hold()
{
    Companion c(bench_cfg());
    const pursuit_cmd_t k = cmd(FLY, 5.0f, 5.0f, 30.0f, 1.0f);
    CompanionOutput o = arm_edge(c, k);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    float prev = -1.0f;
    for (int i = 0; i < 80; ++i) {                         /* blind on the floor: 1 s at idle, then the ramp */
        o = c.step(in_with(true, k, 0.0f, false), DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
        TEST_ASSERT_TRUE(o.stream);
        TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);          /* level, no yaw, whatever the source asks */
        TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
        TEST_ASSERT_EQUAL_UINT16(1500, o.ch[3]);
        if (i < 45) TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);   /* props idle: hands clear */
        TEST_ASSERT_TRUE(o.throttle >= prev);             /* the ramp only rises */
        TEST_ASSERT_TRUE(o.throttle <= 0.60f + 1e-6f);
        prev = o.throttle;
    }
    TEST_ASSERT_TRUE(o.throttle > 0.0f);
    o = c.step(in_with(true, k, 0.11f), DT);               /* first trusted height */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    o = c.step(in_with(true, k, 0.12f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1600, o.ch[0]);
}

void test_takeoff_without_a_height_aborts_and_ramps_down()
{
    Companion c(bench_cfg());
    CompanionOutput o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    float peak = 0.0f;
    int steps = 0;
    while (o.mode != COMP_GROUNDED && steps++ < 400) {
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);
        peak = fmaxf(peak, o.throttle);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_TRUE(peak <= 0.60f + 1e-6f);
    TEST_ASSERT_INT_WITHIN(3, 49 + 150 + 40, steps);       /* 1.0 s idle, 3.0 s ramp, then 0.8 s down */
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_TAKEOFF_ABORTED, o.reason);
    TEST_ASSERT_TRUE(o.ground_disarm);
}

void test_tipped_over_on_the_floor_never_spins_up()
{
    Companion c(bench_cfg());
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
    in.roll_deg = 25.0f;
    c.step(disarmed(in), DT);
    const CompanionOutput o = c.step(in, DT);              /* the ARM edge, tipped 25 deg */
    TEST_ASSERT_TRUE(c.takeoff_refused());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_NOT_LEVEL, c.refusal());
    TEST_ASSERT_TRUE(o.mode == COMP_IDLE || o.mode == COMP_GROUNDED);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_TRUE(o.ground_disarm);                      /* the props stop; set it upright and cycle ARM */
}

void test_landing_goes_blind_near_the_floor_and_finishes()
{
    Companion c = flying_at(0.3f);
    CompanionOutput o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.3f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    float h = 0.3f;
    while (h > 0.08f) {                                    /* descending with a valid height */
        h -= 0.6f * DT;
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), h), DT);
    }
    float prev = o.throttle;
    int steps = 0;
    while (o.mode != COMP_GROUNDED && steps++ < 100) {    /* range goes blind a few cm up */
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.0f, false), DT);
        if (o.mode == COMP_BLIND_LAND) {
            TEST_ASSERT_TRUE(o.stream);
            TEST_ASSERT_TRUE(o.throttle <= prev + 1e-6f);
            prev = o.throttle;
        }
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_INT_WITHIN(2, 41, steps);                  /* 0.8 s */
}

void test_range_lost_high_up_sinks_then_lands_blind()
{
    Companion c = flying_at(0.8f);
    CompanionOutput o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);    /* not HANDBACK: the pilot's stick is wherever it was left */
    TEST_ASSERT_TRUE(o.stream);
    const float sink = o.throttle;
    TEST_ASSERT_TRUE(sink > 0.30f && sink < 0.45f);       /* hover (about 0.45) - 0.06 */
    int steps = 1;
    while (o.mode == COMP_BLIND_LAND && steps < 200) {
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.0f, false), DT);
        if (steps < 74) TEST_ASSERT_FLOAT_WITHIN(1e-5f, sink, o.throttle);   /* 1.5 s at the sink throttle */
        steps++;
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_INT_WITHIN(3, 75 + 40, steps);            /* 1.5 s sink + 0.8 s ramp */
}

void test_rearm_after_a_floor_landing_takes_off_again()
{
    Companion c = flying_at(0.3f);
    CompanionOutput o{};
    for (float h = 0.3f; h > 0.08f; h -= 0.6f * DT)          /* released: descend on a valid height */
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), h), DT);
    for (int i = 0; i < 80 && o.mode != COMP_GROUNDED; ++i)  /* then blind for the last centimetres */
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_TRUE(o.ground_disarm);
    /* the command's ARM flag pressed again, Betaflight never disarmed: nothing */
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f));              /* the pilot's ARM cycle */
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

/* ---------------- end to end: the laptop's own packet bytes into the companion ---------------- */

static pursuit_cmd_t from_laptop(const char *name)
{
    for (int i = 0; i < INTEROP_VECTOR_COUNT; ++i) {
        if (strcmp(INTEROP_VECTORS[i].name, name) == 0) {
            TEST_ASSERT_TRUE(pursuit_cmd_valid(INTEROP_VECTORS[i].bytes, sizeof(INTEROP_VECTORS[i].bytes)));
            pursuit_cmd_t c;
            memcpy(&c, INTEROP_VECTORS[i].bytes, sizeof(c));
            return c;
        }
    }
    TEST_FAIL_MESSAGE("vector not found");
    return pursuit_cmd_t{};
}

void test_laptop_locked_packet_becomes_these_sticks()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    const CompanionOutput o = c.step(in_with(true, from_laptop("armed_locked"), 1.0f), DT);   /* roll 1.5, pitch -2.25, yaw 45 */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1530, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1455, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1613, o.ch[3]);
}

void test_laptop_failsafe_packet_holds_level()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    c.step(in_with(true, from_laptop("armed_locked"), 1.0f), DT);
    const CompanionOutput o = c.step(in_with(true, from_laptop("failsafe"), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
}

void test_laptop_disarmed_packet_lands_not_cuts()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    c.step(in_with(true, from_laptop("armed_hover"), 1.0f), DT);
    const CompanionOutput o = c.step(in_with(true, from_laptop("disarmed"), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_TRUE(o.throttle >= 0.15f);
}

void test_laptop_extreme_packet_is_clamped_to_the_envelope()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    const CompanionOutput o = c.step(in_with(true, from_laptop("extreme"), 1.0f), DT);   /* 900 deg, 9000 deg/s, 50 m */
    TEST_ASSERT_EQUAL_UINT16(1740, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1260, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1615, o.ch[3]);
    TEST_ASSERT_TRUE(o.ch[2] <= 1858);
}

/* ---------------- DSP: height Kalman filter, flow velocity, position hold ---------------- */

static uint32_t lcg = 12345u;
static float noise(float sigma)          /* deterministic, roughly normal (sum of 4 uniforms) */
{
    float s = 0.0f;
    for (int k = 0; k < 4; ++k) { lcg = lcg * 1664525u + 1013904223u; s += (lcg >> 8) / 16777216.0f - 0.5f; }
    return s * sigma * 1.732f;
}

void test_kf_cuts_range_noise_at_least_in_half()
{
    HeightKF kf; lcg = 7u;
    double se_raw = 0, se_kf = 0; int n = 0;
    for (int i = 0; i < 1000; ++i) {
        kf.predict(0.0f, 0.02f);
        const float z = 1.0f + noise(0.012f);
        kf.update(z);
        if (i > 100) { se_raw += (z - 1.0) * (z - 1.0); se_kf += (kf.h() - 1.0) * (kf.h() - 1.0); n++; }
    }
    TEST_ASSERT_TRUE(sqrt(se_kf / n) < 0.5 * sqrt(se_raw / n));
}

void test_kf_ignores_a_spike()
{
    HeightKF kf;
    for (int i = 0; i < 100; ++i) { kf.predict(0.0f, 0.02f); kf.update(1.0f); }
    kf.predict(0.0f, 0.02f);
    TEST_ASSERT_FALSE(kf.update(0.45f));                  /* dark patch / dropped return */
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 1.0f, kf.h());
}

void test_kf_accepts_a_table_edge_without_a_jump_in_climb_rate()
{
    HeightKF kf;
    for (int i = 0; i < 100; ++i) { kf.predict(0.0f, 0.02f); kf.update(1.0f); }
    for (int i = 0; i < 10; ++i) { kf.predict(0.0f, 0.02f); kf.update(0.72f); }   /* flew over a 28 cm table */
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.72f, kf.h());
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 0.0f, kf.vz());
}

void test_kf_tracks_a_climb_using_the_accelerometer()
{
    HeightKF kf; lcg = 99u;
    float h = 0.5f, v = 0.0f, err_max = 0.0f;
    kf.reset(h);
    for (int i = 0; i < 150; ++i) {                        /* 3 s: 1 m/s^2 up for 1 s, coast, then brake */
        const float a = i < 50 ? 1.0f : (i < 100 ? 0.0f : -1.0f);
        v += a * 0.02f; h += v * 0.02f;
        kf.predict(a, 0.02f);
        if (i % 2 == 0) kf.update(h + noise(0.012f));     /* range at 25 Hz */
        if (i > 10) err_max = fmaxf(err_max, fabsf(kf.h() - h));
    }
    TEST_ASSERT_TRUE(err_max < 0.03f);
}

void test_accel_up_is_zero_when_level_and_still()
{
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.0f, accel_up_ms2(1.0f, 0.0f, 0.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 0.0f, accel_up_ms2(1.0f / (cosf(0.2094f) * cosf(0.0f)), 12.0f, 0.0f));   /* hovering at 12 deg bank */
}

void test_flow_rotation_alone_is_not_velocity()
{
    FlowVelocity::Config fc; fc.scale_x = fc.scale_y = 0.001f;
    FlowVelocity f(fc);
    /* pitching at 30 deg/s: the image moves 0.5236 rad/s; counts = rate * dt / scale */
    for (int i = 0; i < 20; ++i) f.update((int32_t)lroundf(0.5236f * 0.02f / 0.001f), 0, 100, 0.0f, 30.0f, 1.0f, 0.02f);
    TEST_ASSERT_TRUE(f.valid());
    TEST_ASSERT_FLOAT_WITHIN(0.03f, 0.0f, f.vx());
}

void test_flow_translation_is_rate_times_height()
{
    FlowVelocity::Config fc; fc.scale_x = fc.scale_y = 0.0005f;
    FlowVelocity f(fc);
    /* 0.4 m/s forward at 0.8 m: 0.5 rad/s of image motion, no rotation */
    for (int i = 0; i < 40; ++i) f.update((int32_t)lroundf(0.5f * 0.02f / 0.0005f), 0, 100, 0.0f, 0.0f, 0.8f, 0.02f);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.4f, f.vx());
}

void test_flow_refuses_without_calibration_or_quality()
{
    FlowVelocity f;                                         /* scale 0: uncalibrated */
    f.update(100, 100, 200, 0, 0, 1.0f, 0.02f);
    TEST_ASSERT_FALSE(f.valid());
    FlowVelocity::Config fc; fc.scale_x = fc.scale_y = 0.001f;
    FlowVelocity g(fc);
    g.update(100, 100, 5, 0, 0, 1.0f, 0.02f);               /* poor texture */
    TEST_ASSERT_FALSE(g.valid());
}

void test_flow_scale_calibration_recovers_the_scale()
{
    FlowScaleCal cal; lcg = 3u;
    const float s_true = 0.00073f;
    for (int i = 0; i < 300; ++i) {
        const float rate = 1.5f * sinf(i * 0.05f);          /* hand rotation, rad/s */
        cal.add(rate / s_true + noise(40.0f), rate);
    }
    TEST_ASSERT_FLOAT_WITHIN(0.00002f, s_true, cal.scale());
    TEST_ASSERT_TRUE(cal.r2() > 0.9f);
}

void test_hold_leans_against_drift()
{
    CompanionConfig cfg = bench_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
    in.flow_new = true; in.flow_quality = 100; in.flow_dt_s = DT;
    in.flow_x = (int32_t)lroundf(0.3f * DT / 0.0005f);     /* drifting forward 0.3 m/s at 1 m */
    in.flow_y = -(int32_t)lroundf(0.2f * DT / 0.0005f);    /* and left 0.2 m/s */
    CompanionOutput o{};
    for (int i = 0; i < 20; ++i) o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_TRUE(o.ch[1] < 1500);                       /* nose up against forward drift */
    TEST_ASSERT_TRUE(o.ch[0] > 1500);                       /* right wing down against leftward drift */
    TEST_ASSERT_TRUE(o.ch[1] >= 1500 - 500 * 8 / 25);       /* within the 8 deg hold limit */
}

/* ---------------- boot latch, battery, raw throttle ---------------- */

void test_reboot_in_the_air_stays_silent()
{
    Companion c;                                           /* flight config: boot latch on */
    CompanionOutput o{};
    for (int i = 0; i < 100; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);   /* laptop still armed */
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    TEST_ASSERT_FALSE(o.stream);
}

void test_reboot_needs_the_pilots_arm_edge_on_the_floor()
{
    Companion c;                                            /* flight config: boot latch on */
    /* rebooted in the air with Betaflight armed: the laptop's ARM cycle does nothing */
    c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 1.0f), 1.0f), DT);
    CompanionOutput o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    /* the pilot disarms and arms again in the air: not from the floor, refused, still silent */
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f, true);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    TEST_ASSERT_FALSE(o.stream);
    TEST_ASSERT_TRUE(c.takeoff_refused());
    /* the pilot lands it (the range follows down), then the ARM edge on the floor launches it */
    for (float h = 1.0f; h > 0.06f; h -= 0.02f) c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), h), DT);
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

void test_reboot_on_the_floor_never_takes_off_by_itself()
{
    Companion c;
    CompanionOutput o{};
    for (int i = 0; i < 100; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);   /* armed at boot */
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    TEST_ASSERT_FALSE(o.stream);
    /* the command's ARM released and pressed again: still nothing */
    c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 1.0f), 0.0f, false), DT);
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f));              /* only the pilot's ARM edge */
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

void test_low_battery_caps_throttle_then_lands()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 0.4f), 0.4f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.4f), 0.4f);   /* a hard climb demand */
    in.vbat = 3.25f;
    CompanionOutput o{};
    for (int i = 0; i < 120; ++i) o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_TRUE(o.throttle <= 0.45f + 0.15f + 0.01f);   /* hover (learned, about 0.45) + 0.15 */
    in.vbat = 3.10f;
    for (int i = 0; i < 120; ++i) o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    in.vbat = 3.60f;                                        /* sag recovers under the lighter load: still lands */
    o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
}

void test_raw_throttle_is_refused_in_flight()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    for (int i = 0; i < 20; ++i) c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);
    const CompanionOutput o = c.step(in_with(true, cmd(PURSUIT_FLAG_ARMED, 0, 0, 0, 0.0f), 1.0f), DT);   /* MANUAL, throttle 0 */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_TRUE(o.throttle >= 0.15f);                  /* holds height; never drops on a raw 0 */
    CompanionConfig b = bench_cfg(); b.bench_throttle = true;
    Companion t(b);
    airborne(t, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    const CompanionOutput q = t.step(in_with(true, cmd(PURSUIT_FLAG_ARMED, 0, 0, 0, 0.3f), 1.0f), DT);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.3f, q.throttle);       /* the bench build still passes it through */
    Companion u(b);                                          /* but a raw-throttle command never takes off */
    TEST_ASSERT_TRUE(arm_edge(u, cmd(PURSUIT_FLAG_ARMED, 0, 0, 0, 0.3f)).mode != COMP_TAKEOFF);
    TEST_ASSERT_TRUE(u.takeoff_refused());
}

/* ================= fixes of 2026-11-18 (each written to fail without its fix) ================= */

/* ---------------- MSP budget: one poll per tick ---------------- */

static int frames_in(const uint8_t *buf, size_t n, MspParser &m, uint16_t *last_cmd)
{
    int k = 0;
    for (size_t i = 0; i < n; ++i) if (m.feed(buf[i])) { k++; *last_cmd = m.command(); }
    return k;
}

static void feed_reply(FcLink &fc, uint8_t cmd, const uint8_t *p, uint8_t len, uint32_t now, char dir = '>')
{
    uint8_t f[MSP_MAX_PAYLOAD + 8];
    const size_t n = msp_v1_encode(f, cmd, p, len);
    f[2] = (uint8_t)dir;
    MspParser m;
    for (size_t i = 0; i < n; ++i)
        if (m.feed(f[i])) fc.on_frame(m, now);
}

static void learn_boxes(FcLink &fc, const uint8_t *ids, int n)
{
    uint8_t f[64];
    for (int page = 0; page * 32 <= n && !fc.boxes_known(); ++page) {
        for (int k = 0; k < 5; ++k) fc.poll(f, sizeof(f));      /* the BOXIDS request goes out every 5th tick */
        const int cnt = (n - page * 32) > 32 ? 32 : (n - page * 32);
        feed_reply(fc, MSP_BOXIDS, ids + page * 32, (uint8_t)cnt, 0);
    }
}

void test_fc_poll_is_one_command_per_tick()
{
    FcLink fc;
    const uint8_t ids[3] = {0, 1, 50};
    learn_boxes(fc, ids, 3);
    TEST_ASSERT_TRUE(fc.boxes_known());
    int status = 0, analog = 0, rc = 0;
    for (int t = 0; t < 50; ++t) {                          /* one second */
        uint8_t f[64];
        const size_t n = fc.poll(f, sizeof(f));
        MspParser m; uint16_t cmd = 0;
        TEST_ASSERT_EQUAL_INT(1, frames_in(f, n, m, &cmd));    /* exactly one poll command per 20 ms tick */
        TEST_ASSERT_EQUAL_UINT16(MSP_MULTIPLE_MSP, cmd);
        TEST_ASSERT_EQUAL_UINT8(MSP_ATTITUDE, m.payload()[0]);
        TEST_ASSERT_EQUAL_UINT8(MSP_RAW_IMU, m.payload()[1]);
        for (uint16_t i = 2; i < m.size(); ++i) {
            if (m.payload()[i] == MSP_STATUS_EX) status++;
            if (m.payload()[i] == MSP_ANALOG) analog++;
            if (m.payload()[i] == MSP_RC) rc++;
        }
    }
    TEST_ASSERT_INT_WITHIN(1, 10, status);                   /* 10 Hz */
    TEST_ASSERT_INT_WITHIN(1, 2, analog);                    /* 2 Hz */
    TEST_ASSERT_INT_WITHIN(1, 2, rc);                        /* 2 Hz, for the link quality */
    /* with SET_RAW_RC: 100 commands/s, inside Betaflight's one per serial-task run at 100 Hz, and with margin at 500 */
}

void test_fc_multiple_reply_is_split_into_its_commands()
{
    FcLink fc;
    const uint8_t ids[3] = {0, 1, 50};
    learn_boxes(fc, ids, 3);
    uint8_t f[64];
    fc.poll(f, sizeof(f));                                   /* tick 5: ATTITUDE, RAW_IMU, STATUS */
    uint8_t p[80]; uint8_t n = 0;
    p[n++] = 6; const uint8_t att[6] = {0x85, 0xFF, 0x2D, 0x00, 0x0E, 0x01}; memcpy(p + n, att, 6); n += 6;
    p[n++] = 18; uint8_t imu[18] = {0}; imu[4] = 0x00; imu[5] = 0x08; imu[6] = 3; memcpy(p + n, imu, 18); n += 18;
    uint8_t st[22] = {0}; st[6] = 0x01 | 0x04; st[15] = 0;   /* ARM (index 0) and MSP OVERRIDE (index 2) active */
    p[n++] = 22; memcpy(p + n, st, 22); n += 22;
    feed_reply(fc, MSP_MULTIPLE_MSP, p, n, 1000);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, -12.3f, fc.state().roll_deg);
    TEST_ASSERT_EQUAL_INT16(2048, fc.state().acc[2]);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, fc.state().gyro_dps[0]);
    TEST_ASSERT_TRUE(fc.state().armed);
    TEST_ASSERT_TRUE(fc.state().override_on);
    TEST_ASSERT_TRUE(fc.alive(1100));
    TEST_ASSERT_FALSE(fc.alive(1151));                       /* 150 ms without a reply: not alive */
}

void test_fc_falls_back_to_single_polls_when_multiple_is_refused()
{
    FcLink fc;
    const uint8_t ids[1] = {0};
    learn_boxes(fc, ids, 1);
    for (int i = 0; i < 3; ++i) feed_reply(fc, MSP_MULTIPLE_MSP, nullptr, 0, 0, '!');
    TEST_ASSERT_FALSE(fc.multi_ok());
    int att = 0, imu = 0;
    for (int t = 0; t < 50; ++t) {
        uint8_t f[64];
        const size_t n = fc.poll(f, sizeof(f));
        MspParser m; uint16_t cmd = 0;
        TEST_ASSERT_EQUAL_INT(1, frames_in(f, n, m, &cmd));
        TEST_ASSERT_TRUE(cmd != MSP_MULTIPLE_MSP);
        if (cmd == MSP_ATTITUDE) att++;
        if (cmd == MSP_RAW_IMU) imu++;
    }
    TEST_ASSERT_TRUE(att >= 15 && imu >= 15);
}

void test_fc_reply_rate_is_measured_not_constant()
{
    FcLink fc;
    const uint8_t att[6] = {0};
    for (int i = 0; i < 100; ++i) feed_reply(fc, MSP_ATTITUDE, att, 6, (uint32_t)(i * 20));     /* 50/s for 2 s */
    TEST_ASSERT_INT_WITHIN(1, 50, fc.replies_per_s(2000));
    for (int i = 0; i < 25; ++i) feed_reply(fc, MSP_ATTITUDE, att, 6, (uint32_t)(2000 + i * 40)); /* FC slows to 25/s */
    TEST_ASSERT_INT_WITHIN(1, 25, fc.replies_per_s(3000));
    TEST_ASSERT_EQUAL_UINT16(0, fc.replies_per_s(5500));    /* silent */
}

/* ---------------- MSP OVERRIDE bit from MSP_BOXIDS; nothing spins without the FC in control ---------------- */

void test_status_override_bit_found_through_boxids()
{
    FcLink fc;
    uint8_t ids[40];
    for (int i = 0; i < 40; ++i) ids[i] = (uint8_t)(i == 0 ? 0 : (i == 37 ? 50 : 100 + i));   /* override at index 37 */
    learn_boxes(fc, ids, 40);
    TEST_ASSERT_TRUE(fc.boxes_known());
    TEST_ASSERT_EQUAL_INT(37, fc.override_index());
    uint8_t st[24] = {0};
    st[6] = 0x01;                 /* ARM */
    st[15] = 2;                   /* two extension bytes: bits 32..47 */
    st[16 + (37 - 32) / 8] = (uint8_t)(1 << ((37 - 32) % 8));
    feed_reply(fc, MSP_STATUS, st, 24, 0);
    TEST_ASSERT_TRUE(fc.state().armed);
    TEST_ASSERT_TRUE(fc.state().override_on);
    st[16] = 0;
    feed_reply(fc, MSP_STATUS, st, 24, 20);
    TEST_ASSERT_FALSE(fc.state().override_on);
    TEST_ASSERT_EQUAL_INT(-1, msp_status_mode_bit(st, 24, 60));   /* beyond what the payload carries */
}

void test_no_throttle_until_fc_armed_with_override_and_answering()
{
    for (int which = 0; which < 3; ++which) {
        Companion c(bench_cfg());
        const pursuit_cmd_t k = cmd(FLY, 0, 0, 0, 1.0f);
        c.step(disarmed(in_with(true, k, 0.0f, false)), DT);
        CompanionInput in = in_with(true, k, 0.0f, false);   /* on the floor, blind */
        if (which == 0) in.fc_armed = false;                  /* STATUS stale: neither armed nor disarmed */
        if (which == 1) in.fc_override_on = false;
        if (which == 2) in.fc_alive = false;
        CompanionOutput o{};
        for (int i = 0; i < 50; ++i) {
            o = c.step(in, DT);
            TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
            TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
        }
        in.fc_armed = in.fc_override_on = in.fc_alive = true;   /* all three now, but no new ARM edge: nothing */
        o = c.step(in, DT);
        TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
        o = arm_edge(c, k);
        TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    }
    Companion d(bench_cfg());                               /* sitting on a box with a valid height: no hold either */
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.5f);
    in.fc_armed = false;
    for (int i = 0; i < 50; ++i) TEST_ASSERT_EQUAL_FLOAT(0.0f, d.step(in, DT).throttle);
}

void test_losing_fc_control_in_the_air_latches_handback()
{
    for (int which = 0; which < 3; ++which) {
        Companion c = flying_at(0.8f);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
        if (which == 0) in.fc_armed = false;
        if (which == 1) in.fc_override_on = false;
        if (which == 2) in.fc_alive = false;
        CompanionOutput o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
        TEST_ASSERT_FALSE(o.stream);
        for (int i = 0; i < 20; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f), DT);   /* all back */
        TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);    /* latched: only an operator cycle resumes */
    }
}

/* ---------------- accelerometer scale learned, IMU used through Companion::step ---------------- */


void test_acc_scale_is_learned_from_raw_counts()
{
    AccScaleLearner a;
    lcg = 5u;
    for (int i = 0; i < 49; ++i) {                          /* tilted 10 deg, still, disarmed, 2048 per g */
        a.add((int16_t)lroundf(356 + noise(6)), 0, (int16_t)lroundf(2017 + noise(6)), 0.5f, -1.0f, 0.0f, true, 0.02f);
        TEST_ASSERT_FALSE(a.learned());
    }
    a.add(356, 0, 2017, 0, 0, 0, true, 0.02f);
    TEST_ASSERT_TRUE(a.learned());
    TEST_ASSERT_FLOAT_WITHIN(10.0f, 2048.0f, a.lsb_per_g());
}

void test_acc_scale_refuses_motion_arming_and_an_uncalibrated_sensor()
{
    AccScaleLearner a;
    for (int i = 0; i < 100; ++i) a.add(0, 0, 2048, (i % 2) ? 5.0f : 0.0f, 0, 0, true, 0.02f);   /* moving */
    TEST_ASSERT_FALSE(a.learned());
    for (int i = 0; i < 100; ++i) a.add(0, 0, 2048, 0, 0, 0, false, 0.02f);                    /* armed */
    TEST_ASSERT_FALSE(a.learned());
    for (int i = 0; i < 100; ++i) a.add(0, 0, 0, 0, 0, 0, true, 0.02f);   /* Betaflight holds accADC at 0 uncalibrated */
    TEST_ASSERT_FALSE(a.learned());
    TEST_ASSERT_TRUE(a.implausible());
}

/* Simulated hover: true height wanders 0.5 to 0.9 m, accelerometer with 2.5 m/s^2 vibration, range every 33 ms with
 * 2.5 cm noise (held in between). Returns the peak height error over the last 18 s. */
static float fly_noisy(Companion &c, float acc_gain, float range_noise, float vib, bool *raw_seen)
{
    lcg = 11u;
    float peak = 0.0f, next_range = 0.0f, held = 0.6f;
    for (int i = 0; i < 1000; ++i) {
        const float t = i * DT;
        const float h = 0.7f + 0.2f * sinf(0.6f * t);
        const float a = -0.2f * 0.36f * sinf(0.6f * t);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.7f), held);
        in.range_new = false;
        if (t >= next_range) {
            held = h + noise(range_noise);
            in.range_m = held;
            in.range_new = true;
            next_range += 0.033f;
        }
        in.imu_valid = true;
        in.acc_z_g = acc_gain * (1.0f + (a + noise(vib)) / 9.80665f);
        const CompanionOutput o = c.step(in, DT);
        if (raw_seen && o.height_raw) *raw_seen = true;
        if (t > 2.0f) peak = fmaxf(peak, fabsf(o.height_m - h));
    }
    return peak;
}

void test_height_filter_through_step_with_a_noisy_sensor()
{
    Companion c(bench_cfg());
    bool raw = false;
    const float peak = fly_noisy(c, 1.0f, 0.025f, 2.5f, &raw);
    TEST_ASSERT_TRUE(peak < 0.15f);                         /* no throttle step on the re-seat */
    TEST_ASSERT_TRUE(peak < 0.08f);                         /* in fact well inside it (0.05 m) */
    /* and on the filter, not on the raw fallback: with the old tuning (range 1.2 cm, accel 0.6 m/s^2) ordinary noise
     * failed the 4 cm gate so often that it fell back */
    TEST_ASSERT_FALSE(raw);
}

void test_misscaled_accelerometer_falls_back_to_the_raw_range()
{
    /* 2048 counts per g read as 512 per g: the accelerometer says 4 g. The filter must not fly on it. */
    Companion c(bench_cfg());
    bool raw = false;
    const float peak = fly_noisy(c, 4.0f, 0.025f, 2.5f, &raw);
    TEST_ASSERT_TRUE(raw);
    TEST_ASSERT_TRUE(peak < 0.25f);
}

/* ---------------- height filter details ---------------- */

void test_kf_reseat_never_carries_a_wild_climb_rate()
{
    HeightKF kf;
    kf.reset(1.0f);
    for (int i = 0; i < 10; ++i) kf.predict(30.0f, 0.02f);   /* a bad accelerometer drives vz to 6 m/s */
    for (int i = 0; i < 6; ++i) kf.update(1.0f);
    TEST_ASSERT_TRUE(fabsf(kf.vz()) <= 1.0f + 1e-6f);
}

void test_kf_takes_a_range_sample_once()
{
    /* The range is held between 33 ms samples. Fed every step, a held value counted again and again and pinned the
     * height to a stale reading during a climb the accelerometer was seeing. */
    Companion c(bench_cfg());
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.5f);
    in.imu_valid = true; in.acc_z_g = 1.0f;
    for (int i = 0; i < 100; ++i) c.step(in, DT);
    in.range_new = false;                                   /* the sensor holds 0.5 while the aircraft rises */
    in.acc_z_g = 1.0f + 3.0f / 9.80665f;
    CompanionOutput o{};
    for (int i = 0; i < 8; ++i) o = c.step(in, DT);         /* 0.16 s at 3 m/s^2: 3.8 cm */
    TEST_ASSERT_TRUE(o.height_m > 0.52f);
}

/* ---------------- flow ---------------- */

void test_flow_two_packets_in_one_tick_are_summed_over_real_time()
{
    FlowAccumulator acc;
    int32_t x, y; uint8_t q; float dt;
    acc.add(10, 0, 100, 1000000);
    TEST_ASSERT_FALSE(acc.take(x, y, q, dt));               /* first batch: no base time yet */
    acc.add(20, -4, 100, 1010000);
    acc.add(22, -6, 90, 1020000);                           /* two packets in one drain */
    TEST_ASSERT_TRUE(acc.take(x, y, q, dt));
    TEST_ASSERT_EQUAL_INT32(42, x);
    TEST_ASSERT_EQUAL_INT32(-10, y);
    TEST_ASSERT_EQUAL_UINT8(90, q);
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.020f, dt);
    TEST_ASSERT_FALSE(acc.take(x, y, q, dt));               /* nothing new */
    acc.add(5, 5, 100, 1500000);                            /* after a 480 ms stall: discarded, not divided */
    TEST_ASSERT_FALSE(acc.take(x, y, q, dt));
}

void test_flow_calibration_works_whatever_the_signs_and_axes()
{
    const float s = 0.0007f;
    for (int k = 0; k < 8; ++k) {
        const float sgx = (k & 1) ? -1.0f : 1.0f, sgy = (k & 2) ? -1.0f : 1.0f;
        const bool swap = (k & 4) != 0;
        FlowCalibrator cal; lcg = 17u + k;
        auto counts = [&](float gr, float gp, float *rx, float *ry) {   /* sensor counts/s for a body rotation */
            const float a = sgx * (gp * 0.0174533f) / s, b = sgy * (-gr * 0.0174533f) / s;
            *rx = swap ? b : a; *ry = swap ? a : b;
        };
        for (int i = 0; i < 400; ++i) {
            const float gr = 60.0f * sinf(i * 0.07f), gp = 50.0f * sinf(i * 0.05f + 1.0f);
            float rx, ry; counts(gr, gp, &rx, &ry);
            cal.add(rx + noise(30.0f), ry + noise(30.0f), gr, gp);
        }
        const FlowCalibrator::Result r = cal.result();
        TEST_ASSERT_TRUE(r.ok);
        TEST_ASSERT_EQUAL(swap, r.swap);
        /* rotation alone, through the calibrated velocity: no velocity */
        FlowVelocity::Config fc; FlowVelocity f(fc);
        f.set_calibration(r.scale_x, r.scale_y, r.swap);
        float rx, ry; counts(20.0f, -30.0f, &rx, &ry);
        for (int i = 0; i < 20; ++i) f.update((int32_t)lroundf(rx * DT), (int32_t)lroundf(ry * DT), 100, 20.0f, -30.0f, 0.8f, DT);
        TEST_ASSERT_TRUE(f.valid());
        TEST_ASSERT_FLOAT_WITHIN(0.03f, 0.0f, f.vx());
        TEST_ASSERT_FLOAT_WITHIN(0.03f, 0.0f, f.vy());
    }
}

/* ---------------- ground contact, failsafe landing, range loss high up ---------------- */

void test_descent_lands_when_the_floor_reads_above_land_height()
{
    Companion c = flying_at(0.4f);
    CompanionOutput o{};
    float h = 0.4f;
    int i = 0;
    for (; i < 500 && o.mode != COMP_GROUNDED; ++i) {
        h = fmaxf(0.07f, h - 0.5f * DT);                    /* on the floor the 3901-L0X reads 7 cm, never under 5 */
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.4f), h), DT);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_TRUE(i < 250);                              /* within 5 s */
}

void test_vision_failsafe_lands_after_10_s_with_flow_3_s_without()
{
    for (int with_flow = 0; with_flow < 2; ++with_flow) {
        CompanionConfig cfg = bench_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
        Companion c(cfg);
        airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
        CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
        if (with_flow) { in.flow_new = true; in.flow_quality = 100; in.flow_dt_s = DT; }
        CompanionOutput o{};
        int i = 0;
        for (; i < 1000 && o.mode != COMP_DESCEND; ++i) o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
        TEST_ASSERT_INT_WITHIN(2, with_flow ? 500 : 150, i);
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);   /* vision back: still lands (committed) */
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    }
}

void test_range_returning_during_the_sink_resumes_a_landing()
{
    Companion c = flying_at(0.8f);
    CompanionOutput o{};
    for (int i = 0; i < 20; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.6f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.6f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);          /* committed: does not climb back */
}

void test_altitude_ceiling_is_1_m()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 200; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.5f), 1.0f), DT);
    TEST_ASSERT_TRUE(o.throttle < 0.45f + 0.03f);           /* at 1.0 m with 1.5 m asked: no climb demand */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.0f, c.hold_setpoint_m());
}

/* ---------------- take-off after a handback, sequence restart, hand-over, throttle map, loop timing, telemetry ---------------- */

void test_takeoff_after_an_in_air_handback_once_the_fc_was_disarmed()
{
    Companion c = flying_at(0.8f);
    CompanionInput off = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
    off.fc_override_on = false;
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, c.step(off, DT).mode);     /* the pilot lands it ... */
    CompanionInput low = off;
    low.range_m = 0.06f;
    for (int i = 0; i < 5; ++i) c.step(low, DT);
    CompanionOutput o = arm_edge(c, cmd(FLY, 0, 0, 0, 0.8f));         /* ... disarms on the floor and arms again */
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    /* without the disarm, a HANDBACK on the floor stays put */
    Companion d = flying_at(0.8f);
    d.step(off, DT);
    for (int i = 0; i < 5; ++i) d.step(low, DT);
    d.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.8f), 0.0f, false), DT);
    o = d.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.0f, false), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
}

void test_seq_gate_accepts_a_restarted_laptop_after_1_s()
{
    SeqGate g;
    TEST_ASSERT_TRUE(g.accept(5000, 0));
    TEST_ASSERT_TRUE(g.accept(5001, 20));
    TEST_ASSERT_FALSE(g.accept(5001, 40));                  /* duplicate */
    TEST_ASSERT_FALSE(g.accept(1, 500));                    /* restart, but only 0.48 s of silence */
    TEST_ASSERT_FALSE(g.accept(2, 1000));
    TEST_ASSERT_TRUE(g.accept(3, 1100));                    /* over 1 s since the last accepted: new baseline */
    TEST_ASSERT_TRUE(g.accept(4, 1120));
    TEST_ASSERT_FALSE(g.accept(3, 1140));
}

void test_valid_range_under_10_cm_takes_off_by_the_ramp()
{
    Companion c(bench_cfg());
    const CompanionOutput o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f), 0.04f, true);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

void test_takeoff_handover_has_no_throttle_step_and_tracks_hover()
{
    CompanionConfig cfg = bench_cfg(); cfg.hover_seed = 0.50f;
    Companion c(cfg);
    CompanionOutput o = arm_edge(c, cmd(FLY, 0, 0, 0, 0.3f));
    float peak = 0.0f;
    for (int i = 0; i < 90; ++i) { o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.3f), 0.0f, false), DT); peak = fmaxf(peak, o.throttle); }
    TEST_ASSERT_TRUE(peak <= 0.65f + 1e-6f);                /* takeoff_max = hover_seed + 0.15 */
    const float before = o.throttle;
    TEST_ASSERT_TRUE(before > 0.3f);                         /* on the ramp */
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.3f), 0.11f), DT);   /* hand-over */
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.3f), 0.11f), DT);   /* first altitude-hold step */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_FLOAT_WITHIN(0.03f, before, o.throttle);    /* the bleeding feed-forward carries the ramp's surplus */
}

/* ---------------- SIL findings (sim/deploy_sil/README.md, table D) ---------------- */

void test_takeoff_surplus_bleeds_out_and_is_not_held_as_hover()
{
    /* D-01: the hand-over seeded the integrator with the ramp's whole surplus (hover_seed + 0.15 at the cap). That
     * surplus is acceleration, not a hover error, and the hold kept it: 0.3 m above a 1.0 m setpoint for seconds.
     * Here the aircraft does what the surplus makes it do: it leaves the hand-over at 1 m/s, faster than the hold's
     * setpoint slews, up to its 1.0 m target, and stays there. The throttle must then be back on hover, not 0.15
     * above it. */
    CompanionConfig cfg = bench_cfg(); cfg.hover_seed = 0.50f;
    Companion c(cfg);
    CompanionOutput o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f));
    for (int i = 0; i < 130; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.65f, o.throttle);     /* 1 s idle, 1.6 s of ramp: at its cap */
    float h = 0.12f;
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), h), DT);       /* hand-over */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.65f, o.throttle);     /* no step */
    for (int i = 0; i < 200; ++i) {                          /* 1 m/s up to 1.0 m, then held there: 4 s in all */
        h = fminf(1.0f, h + 1.0f * DT);
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), h), DT);
    }
    TEST_ASSERT_FLOAT_WITHIN(0.04f, 0.50f, o.throttle);     /* on hover_seed, not 0.15 above it */
}

void test_takeoff_surplus_stays_while_below_the_setpoint()
{
    /* The other side of D-01's fix: with hover_seed too low the surplus is hover the aircraft needs. While it is below
     * the hold's setpoint the surplus is not taken away (a bleed there sank a low-seed take-off back into the blind
     * band, SIL scenario 3 at true hover 0.575 with the seed 0.45). */
    CompanionConfig cfg = bench_cfg(); cfg.hover_seed = 0.50f;
    Companion c(cfg);
    CompanionOutput o = arm_edge(c, cmd(FLY, 0, 0, 0, 0.5f));
    for (int i = 0; i < 130; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.0f, false), DT);
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.12f), DT);   /* hand-over at 12 cm */
    for (int i = 0; i < 25; ++i) {                          /* the aircraft lags its setpoint, slewing up to 0.5 m */
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.12f), DT);
        TEST_ASSERT_TRUE(o.throttle >= 0.65f - 0.005f);
    }
}

void test_no_takeoff_until_the_accelerometer_scale_is_learned()
{
    /* D-07: with the scale never learned the height filter never runs and the hold flew the raw range (0.24 m off a
     * 0.5 m setpoint, throttle between its limits). Betaflight's arming is held disabled meanwhile, an ARM edge that
     * gets through anyway is refused and disarmed again, and a refused ARM never turns into a take-off by itself: the
     * pilot cycles ARM once the scale is learned. */
    Companion c;                                             /* boot latch on, as built */
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.0f, false);   /* floor, blind */
    in.acc_learned = false;
    CompanionOutput o = c.step(disarmed(in), DT);
    TEST_ASSERT_TRUE(o.arming_hold);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_ACC_NOT_LEARNED, c.interlock());
    o = c.step(in, DT);
    TEST_ASSERT_TRUE(c.takeoff_refused());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_ACC_NOT_LEARNED, c.refusal());
    TEST_ASSERT_TRUE(o.ground_disarm);
    for (int i = 0; i < 100; ++i) {
        o = c.step(in, DT);
        TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF && o.mode != COMP_FOLLOW);
        TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
    }
    in.acc_learned = true;                                   /* learned while still armed: still nothing */
    for (int i = 0; i < 50; ++i) {
        o = c.step(in, DT);
        TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
        TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
    }
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 0.5f));                /* the pilot's ARM cycle */
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    TEST_ASSERT_FALSE(c.takeoff_refused());
}

void test_unlatched_floor_arm_is_refused_without_the_accelerometer_scale()
{
    /* The same gate without the boot latch, blind on the floor and with a valid 4 cm reading. Refused once: no
     * take-off when the scale arrives with ARM still on. */
    for (int blind = 0; blind < 2; ++blind) {
        Companion c(bench_cfg());
        CompanionInput in = blind ? in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.0f, false)
                                  : in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.04f);
        in.acc_learned = false;
        c.step(disarmed(in), DT);
        CompanionOutput o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_IDLE, o.mode);
        TEST_ASSERT_TRUE(c.takeoff_refused());
        in.acc_learned = true;
        for (int i = 0; i < 20; ++i) { o = c.step(in, DT); TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle); }
    }
}

void test_range_loss_sink_is_below_what_the_hold_flew_on()
{
    /* D-17: the sink was hover_seed - 0.06. With hover_seed 0.10 above the real hover, before the learner had moved,
     * that is above hover: the aircraft climbed to 2.4 m during the 1.5 s "sink" and touched down at 5.7 m/s. Here the
     * hold has been flying 0.08 below the seed (the aircraft sits above its setpoint): the sink must be under that. */
    CompanionConfig cfg = bench_cfg(); cfg.hover_seed = 0.60f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
    CompanionOutput o{};
    for (int i = 0; i < 50; ++i) o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f), DT);
    float flown = 0.0f;
    int n = 0;
    for (int i = 0; i < 250; ++i) {                          /* 5 s held 0.2 m high: P and I take the throttle down */
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 1.0f), DT);
        if (i >= 200) { flown += o.throttle; ++n; }
    }
    flown /= (float)n;
    TEST_ASSERT_TRUE(flown < 0.55f);
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.0f, false), DT);   /* range lost */
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);
    TEST_ASSERT_TRUE(o.throttle <= flown - 0.05f);           /* old code: 0.60 - 0.06 = 0.54 */
}

void test_reseat_on_a_table_does_not_swing_the_throttle()
{
    /* D-08: a 0.3 m surface under the hovering aircraft re-seats the height filter; the hold read the 0.3 m step as
     * a descent of metres per second and drove the throttle to its limit. Now it restarts at the new height: no
     * throttle step at the re-seat (and no climb: the re-seat probe flies down, V-01). */
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 0.5f), 0.5f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.5f), 0.5f);
    in.imu_valid = true; in.acc_z_g = 1.0f;                  /* level and still: the filter runs */
    CompanionOutput o{};
    float before = 0.0f;
    for (int i = 0; i < 200; ++i) { o = c.step(in, DT); before = o.throttle; }
    in.range_m = 0.2f;                                       /* a table edge comes under it */
    float worst = 0.0f;
    int after = -1;                                          /* steps since the re-seat */
    for (int i = 0; i < 25; ++i) {
        o = c.step(in, DT);
        if (after < 0 && fabsf(o.height_m - 0.2f) < 0.05f) after = 0;
        if (after >= 0 && after++ < 5) worst = fmaxf(worst, fabsf(o.throttle - before));
    }
    TEST_ASSERT_TRUE(after > 0);                             /* re-seated within 0.5 s */
    TEST_ASSERT_TRUE(worst < 0.03f);                         /* old code: driven to max_throttle at once */
}

void test_throttle_us_matches_betaflight_min_check()
{
    TEST_ASSERT_EQUAL_UINT16(1000, companion_throttle_us(0.0f));
    for (float thr = 0.1f; thr <= 1.0f; thr += 0.1f) {
        const int us = companion_throttle_us(thr);
        const float bf = (us - 1050) * 1000.0f / (2000 - 1050) / 1000.0f;   /* rc.c, min_check 1050 */
        TEST_ASSERT_FLOAT_WITHIN(0.001f, thr, bf);
    }
}

void test_loop_deadline_restarts_after_a_stall()
{
    TEST_ASSERT_EQUAL_UINT32(120, loop_next(100, 105, 20));     /* on time */
    TEST_ASSERT_EQUAL_UINT32(120, loop_next(100, 155, 20));     /* 55 ms late: catches up */
    TEST_ASSERT_EQUAL_UINT32(520, loop_next(100, 500, 20));     /* 400 ms stall: from now, no burst */
}

void test_telemetry_tells_handback_from_hold()
{
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_STATE_HANDBACK, companion_telem_state(COMP_HANDBACK));
    TEST_ASSERT_TRUE(companion_telem_state(COMP_HANDBACK) != companion_telem_state(COMP_HOLD));
    for (uint8_t m = COMP_IDLE; m <= COMP_BLIND_LAND; ++m) TEST_ASSERT_TRUE(companion_telem_state(m) != PURSUIT_STATE_BOOT);
}

/* ---------------- the Betaflight CLI file against the companion's stick map ---------------- */

static FILE *open_cli()
{
    static const char *rel = "/../../../docs/deploy/betaflight_matrix1s.txt";
    char path[1024];
    const char *f = __FILE__;
    const char *slash = strrchr(f, '/');
    if (slash) {
        snprintf(path, sizeof(path), "%.*s%s", (int)(slash - f), f, rel);
        if (FILE *fp = fopen(path, "r")) return fp;
    }
    if (FILE *fp = fopen("../docs/deploy/betaflight_matrix1s.txt", "r")) return fp;
    return fopen("docs/deploy/betaflight_matrix1s.txt", "r");
}

static int cli_value(const char *name)
{
    FILE *fp = open_cli();
    TEST_ASSERT_NOT_NULL_MESSAGE(fp, "betaflight_matrix1s.txt not found");
    char line[256], want[96];
    snprintf(want, sizeof(want), "set %s = ", name);
    int v = -1;
    while (fgets(line, sizeof(line), fp))
        if (strncmp(line, want, strlen(want)) == 0) v = atoi(line + strlen(want));
    fclose(fp);
    if (v < 0) { char m[128]; snprintf(m, sizeof(m), "%s not set in the CLI file", name); TEST_FAIL_MESSAGE(m); }
    return v;
}

/* Betaflight 2026.6.2: rc.c applyActualRates, then pid.c pidLevel: angle = angle_limit x setpoint / max rate. */
static float bf_angle(uint16_t stick_us, int rc_rate, int srate, int expo, int angle_limit)
{
    const float rc = fmaxf(-1.0f, fminf(1.0f, (stick_us - 1500) / 500.0f));
    const float rca = fabsf(rc);
    auto actual = [&](float x, float xa) {
        float e = expo / 100.0f;
        e = xa * (powf(x, 5) * e + x * (1 - e));
        const float centre = rc_rate * 10.0f;
        const float move = fmaxf(0.0f, srate * 10.0f - centre);
        return x * centre + move * e;
    };
    return angle_limit * actual(rc, rca) / actual(1.0f, 1.0f);
}

void test_betaflight_default_rates_would_shrink_the_angle()
{
    /* Defaults (rc_rate 7, srate 67): the angle shrinks. Kept as a check on the formula above. */
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    const CompanionOutput o = c.step(in_with(true, cmd(FLY, 12.0f, 2.0f, 0, 1.0f), 1.0f), DT);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 6.4f, bf_angle(o.ch[0], 7, 67, 0, 25));
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.35f, bf_angle(o.ch[1], 7, 67, 0, 25));
}

void test_betaflight_cli_makes_the_stick_map_linear()
{
    const CompanionConfig cfg;
    TEST_ASSERT_EQUAL_INT((int)cfg.angle_limit_deg, cli_value("angle_limit"));
    const char *axes[2][3] = {{"roll_rc_rate", "roll_srate", "roll_expo"}, {"pitch_rc_rate", "pitch_srate", "pitch_expo"}};
    const float cmds[] = {-12.0f, -6.0f, -2.0f, 0.5f, 2.0f, 6.0f, 12.0f};
    for (int ax = 0; ax < 2; ++ax) {
        const int rr = cli_value(axes[ax][0]), sr = cli_value(axes[ax][1]), ex = cli_value(axes[ax][2]);
        for (float a : cmds) {
            Companion c(bench_cfg());
            airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
            const CompanionOutput o = c.step(in_with(true, cmd(FLY, a, a, 0, 1.0f), 1.0f), DT);
            TEST_ASSERT_FLOAT_WITHIN(0.06f, a, bf_angle(o.ch[ax], rr, sr, ex, cli_value("angle_limit")));
        }
    }
    /* yaw: rate at full stick = yaw_rc_rate x 10 when linear */
    TEST_ASSERT_EQUAL_INT(cli_value("yaw_rc_rate"), cli_value("yaw_srate"));
    TEST_ASSERT_EQUAL_INT((int)cfg.yaw_rate_full_dps, cli_value("yaw_rc_rate") * 10);
    TEST_ASSERT_EQUAL_INT(0, cli_value("yaw_expo"));
    TEST_ASSERT_TRUE(cli_value("serial_update_rate_hz") >= 200);   /* two commands per 20 ms tick, with margin */
}

/* Carrier release f: the Matrix arrow lies rear left, and the motors plug into the sockets nearest to them. The rotation is
 * Betaflight 2026.6.2's own (vector.c buildRotationMatrix, transposed product), x forward, y left. */
void test_betaflight_cli_turns_the_board_and_the_motor_order()
{
    const float a = cli_value("align_board_yaw") * 3.14159265f / 180.0f;
    auto bx = [&](float x, float y) { return cosf(a) * x + sinf(a) * y; };
    auto by = [&](float x, float y) { return -sinf(a) * x + cosf(a) * y; };
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, -0.7071f, bx(1.0f, 0.0f));      /* the board's arrow points to the rear ... */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.7071f, by(1.0f, 0.0f));       /* ... and to the left */
    TEST_ASSERT_EQUAL_INT(0, cli_value("align_board_roll"));
    TEST_ASSERT_EQUAL_INT(0, cli_value("align_board_pitch"));
    int r[4] = {-1, -1, -1, -1};
    FILE *fp = open_cli();
    TEST_ASSERT_NOT_NULL(fp);
    char line[256];
    while (fgets(line, sizeof(line), fp)) sscanf(line, "set motor_output_reordering = %d,%d,%d,%d", &r[0], &r[1], &r[2], &r[3]);
    fclose(fp);
    /* sockets on the Matrix, arrow ahead, seen from above: ESC1 rear right, ESC2 front right, ESC3 rear left, ESC4 front left */
    const float sx[4] = {-3.45f, 3.45f, -3.45f, 3.45f}, sy[4] = {-12.15f, -12.15f, 12.15f, 12.15f};
    const float mx[4] = {-40.3f, 40.3f, -40.3f, 40.3f}, my[4] = {-40.3f, -40.3f, 40.3f, 40.3f};   /* motors 1 to 4 */
    float best = 1e9f;
    int arg[4] = {0, 0, 0, 0}, p[4];
    for (p[0] = 0; p[0] < 4; ++p[0]) for (p[1] = 0; p[1] < 4; ++p[1]) for (p[2] = 0; p[2] < 4; ++p[2]) for (p[3] = 0; p[3] < 4; ++p[3]) {
        if (p[0] == p[1] || p[0] == p[2] || p[0] == p[3] || p[1] == p[2] || p[1] == p[3] || p[2] == p[3]) continue;
        float longest = 0.0f;
        for (int m = 0; m < 4; ++m)
            longest = fmaxf(longest, hypotf(bx(sx[p[m]], sy[p[m]]) - mx[m], by(sx[p[m]], sy[p[m]]) + 5.0f - my[m]));
        if (longest < best - 1e-4f) { best = longest; for (int m = 0; m < 4; ++m) arg[m] = p[m]; }
    }
    float mine = 0.0f;
    for (int m = 0; m < 4; ++m) {
        TEST_ASSERT_TRUE(r[m] >= 0 && r[m] < 4);
        mine = fmaxf(mine, hypotf(bx(sx[r[m]], sy[r[m]]) - mx[m], by(sx[r[m]], sy[r[m]]) + 5.0f - my[m]));
    }
    TEST_ASSERT_TRUE(mine <= best + 1.0f);                           /* no assignment makes the longest lead clearly shorter */
    TEST_ASSERT_EQUAL_INT(3, r[0]); TEST_ASSERT_EQUAL_INT(2, r[1]); TEST_ASSERT_EQUAL_INT(1, r[2]); TEST_ASSERT_EQUAL_INT(0, r[3]);
    (void)arg;
}

/* ================= fixes of 2026-11-19 (each written to fail without its fix) ================= */

/* Flow that stops arriving: the 3901-L0X going quiet must not leave HOLD leaning on the last velocity, and the
 * vision-failsafe landing timer must switch to the no-flow limit. */
void test_hold_stops_leaning_when_flow_stops_arriving()
{
    CompanionConfig cfg = bench_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
    in.flow_new = true; in.flow_quality = 100; in.flow_dt_s = DT;
    in.flow_x = (int32_t)lroundf(0.3f * DT / 0.0005f);     /* drifting forward 0.3 m/s at 1 m */
    in.flow_y = -(int32_t)lroundf(0.2f * DT / 0.0005f);    /* and left 0.2 m/s */
    CompanionOutput o{};
    int i = 0;
    for (; i < 50; ++i) o = c.step(in, DT);                 /* 1 s of HOLD on live flow */
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_TRUE(o.flow_valid);
    TEST_ASSERT_TRUE(o.ch[1] < 1500 && o.ch[0] > 1500);    /* leaning against the drift */
    in.flow_new = false;                                    /* the sensor stops sending */
    for (int k = 0; k < 15; ++k, ++i) o = c.step(in, DT);  /* 0.3 s later */
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_FALSE(o.flow_valid);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);                /* level: no lean on a frozen velocity */
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
    for (; i < 1000 && o.mode != COMP_DESCEND; ++i) o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_INT_WITHIN(2, 150, i);                      /* failsafe_land_noflow_s (3 s), not 10 s */
}

/* An operator landing (ARM released) that loses the link must keep landing, never become a HOLD at a height captured
 * by some earlier HOLD (which would climb back up to it). */
void test_link_loss_during_an_operator_landing_never_climbs()
{
    Companion c(bench_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    for (int i = 0; i < 50; ++i) c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);
    for (int i = 0; i < 5; ++i) c.step(in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f), DT);
    for (int i = 0; i < 5; ++i) c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f), DT);   /* HOLD captured 1.0 m */
    CompanionOutput o{};
    float h = 1.0f;
    for (int i = 0; i < 25; ++i, h -= 0.02f) o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 1.0f), h), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);          /* down to 0.5 m */
    for (int i = 0; i < 100; ++i) {                         /* 2 s of silence */
        o = c.step(in_with(false, pursuit_cmd_t{}, 0.5f), DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    }
    o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.5f), DT);   /* the link returns, armed */
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);                  /* committed: no climb */
}

/* A flight controller that refuses MSP_BOXIDS must not starve MSP_STATUS_EX: the BOXIDS request owned every 5th tick,
 * which is the only tick that asks for it. */
void test_refused_boxids_gives_up_and_status_is_still_polled()
{
    FcLink fc;
    uint8_t f[64];
    for (int i = 0; i < 3; ++i) {
        for (int k = 0; k < 5; ++k) fc.poll(f, sizeof(f));
        feed_reply(fc, MSP_BOXIDS, nullptr, 0, 0, '!');
    }
    TEST_ASSERT_TRUE(fc.boxes_known());
    TEST_ASSERT_TRUE(fc.boxes_failed());                    /* main_companion.cpp prints the failure on this */
    TEST_ASSERT_EQUAL_INT(-1, fc.override_index());
    int status = 0, boxids = 0;
    for (int t = 0; t < 50; ++t) {
        const size_t n = fc.poll(f, sizeof(f));
        MspParser m; uint16_t cmd_id = 0;
        TEST_ASSERT_EQUAL_INT(1, frames_in(f, n, m, &cmd_id));
        if (cmd_id == MSP_BOXIDS) boxids++;
        if (cmd_id == MSP_MULTIPLE_MSP)
            for (uint16_t i = 0; i < m.size(); ++i) if (m.payload()[i] == MSP_STATUS_EX) status++;
    }
    TEST_ASSERT_EQUAL_INT(0, boxids);
    TEST_ASSERT_INT_WITHIN(1, 10, status);
    uint8_t st[22] = {0};
    st[6] = 0x01;                                           /* ARM */
    feed_reply(fc, MSP_STATUS, st, 22, 100);
    TEST_ASSERT_TRUE(fc.state().armed);                     /* arm state still known */
    TEST_ASSERT_FALSE(fc.state().override_on);              /* override never assumed */
}

/* A stale MSP_ATTITUDE: the range cannot be tilt-corrected into a height, and the aircraft is not known to be level. */
void test_stale_attitude_is_no_height_and_no_takeoff()
{
    FcLink fc;
    TEST_ASSERT_FALSE(fc.attitude_fresh(0));                /* none yet */
    const uint8_t att[6] = {0};
    feed_reply(fc, MSP_ATTITUDE, att, 6, 1000);
    TEST_ASSERT_TRUE(fc.attitude_fresh(1099));
    TEST_ASSERT_FALSE(fc.attitude_fresh(1100));
    const uint8_t imu[18] = {0};
    feed_reply(fc, MSP_RAW_IMU, imu, 18, 1150);             /* other replies keep the link alive, not the attitude */
    TEST_ASSERT_TRUE(fc.alive(1150));
    TEST_ASSERT_FALSE(fc.attitude_fresh(1150));

    Companion c = flying_at(0.8f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
    in.att_valid = false;
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);       /* no height: the range-loss sink, not FOLLOW on a guess */

    Companion d(bench_cfg());
    CompanionInput f = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);   /* on the floor, level by the numbers */
    f.att_valid = false;
    d.step(disarmed(f), DT);
    o = d.step(f, DT);                                      /* the ARM edge */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_NOT_LEVEL, d.refusal());
    for (int i = 0; i < 10; ++i) o = d.step(f, DT);
    TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
}

/* range_valid means a distance >= 0. The 3901-L0X sends a negative distance for "no reading". */
void test_range_sample_never_offers_a_negative_distance()
{
    RangeSample r;
    TEST_ASSERT_FALSE(r.valid(0, 200));
    r.on_frame(200, 800, 1000);
    TEST_ASSERT_TRUE(r.valid(1000, 200));
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.8f, r.m);
    r.on_frame(200, -1, 1020);                              /* out of range */
    TEST_ASSERT_FALSE(r.valid(1020, 200));                  /* invalid at once, not when 200 ms stale */
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.8f, r.m);             /* never becomes -0.001 m */
    TEST_ASSERT_EQUAL_UINT32(1, r.count);                   /* and is not a new sample for the height filter */
    r.on_frame(200, 700, 1040);
    TEST_ASSERT_TRUE(r.valid(1040, 200));
    r.on_frame(0, 700, 1060);                               /* quality 0 */
    TEST_ASSERT_FALSE(r.valid(1060, 200));
    r.on_frame(150, 650, 1081);                             /* stamped by the receive task just after the loop's millis() */
    TEST_ASSERT_TRUE(r.valid(1080, 200));
    TEST_ASSERT_TRUE(r.valid(1280, 200));
    TEST_ASSERT_FALSE(r.valid(1281, 200));
}


/* ================= the onboard build (FRONTIER 2.5 and 6.2, DECISIONS 2026-11-22): each fails without its rule ======= */

/* ---- UX-01 / FW-04: take-off only on the pilot's ARM edge, with the companion in control ---- */

/* Betaflight armed before the companion ever saw it disarmed (no edge), override on, on the floor: the vision computer
 * clearing FAILSAFE and taking a lock is not a take-off, nor is a gesture or the laptop's ARM key. */
void test_lock_on_the_floor_never_takes_off()
{
    Companion c(bench_cfg());
    const uint8_t seq[] = {PURSUIT_FLAG_ALT_HOLD, FLY | PURSUIT_FLAG_FAILSAFE, FLY | PURSUIT_FLAG_LOCKED, FLY,
                           FLY | PURSUIT_FLAG_REQ_HOLD, PURSUIT_FLAG_ALT_HOLD, FLY | PURSUIT_FLAG_LOCKED};
    uint32_t frame = 0;
    for (uint8_t f : seq) {
        for (int i = 0; i < 25; ++i) {
            CompanionInput in = in_with(true, cmd(f, 0, 0, 0, 1.0f), 0.0f, false);
            in.cmd_has_frame = true; in.cmd_frame = ++frame; in.cmd_frame_age_ms = 40; in.cmd_source = 2;
            const CompanionOutput o = c.step(in, DT);
            TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
            TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
        }
    }
}

void test_laptop_keys_never_take_off()
{
    Companion c(bench_cfg());
    CompanionOutput o{};
    for (int k = 0; k < 10; ++k) {                          /* ARM released and pressed, again and again */
        for (int i = 0; i < 5; ++i) o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 1.0f), 0.0f, false), DT);
        for (int i = 0; i < 5; ++i) {
            o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);
            TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
            TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
        }
    }
}

/* The pilot arms with MSP OVERRIDE off, then switches it on: no edge with the companion in control, no take-off. */
void test_override_switched_on_after_arming_never_takes_off()
{
    Companion c(bench_cfg());
    const pursuit_cmd_t k = cmd(FLY, 0, 0, 0, 1.0f);
    c.step(disarmed(in_with(true, k, 0.0f, false)), DT);
    CompanionInput in = in_with(true, k, 0.0f, false);
    in.fc_override_on = false;
    CompanionOutput o = c.step(in, DT);                     /* the ARM edge, override off */
    TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
    in.fc_override_on = true;
    for (int i = 0; i < 50; ++i) {
        o = c.step(in, DT);
        TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
        TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);         /* armed by hand: the pilot's aircraft, silent */
}

void test_refused_arm_disarms_on_the_floor_and_never_takes_off_later()
{
    Companion c(bench_cfg());
    CompanionInput in = in_with(false, pursuit_cmd_t{}, 0.0f, false);   /* no command yet */
    c.step(disarmed(in), DT);
    CompanionOutput o = c.step(in, DT);                     /* the ARM edge: refused */
    TEST_ASSERT_TRUE(c.takeoff_refused());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_NO_COMMAND, c.refusal());
    TEST_ASSERT_EQUAL_UINT8(COMP_IDLE, o.mode);
    TEST_ASSERT_TRUE(o.ground_disarm);                       /* the props stop; the pilot cycles ARM */
    for (int i = 0; i < 50; ++i) {                           /* the command arrives with ARM still on */
        o = c.step(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false), DT);
        TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
        TEST_ASSERT_TRUE(o.ground_disarm);
    }
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_NO_COMMAND, o.reason);   /* the refusal stays the reason */
    o = arm_edge(c, cmd(FLY, 0, 0, 0, 1.0f));
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

void test_gestures_and_failsafe_refuse_the_arm_edge()
{
    const uint8_t bad[] = {FLY | PURSUIT_FLAG_FAILSAFE, FLY | PURSUIT_FLAG_REQ_HOLD, FLY | PURSUIT_FLAG_REQ_LAND,
                           PURSUIT_FLAG_ALT_HOLD, PURSUIT_FLAG_ARMED};
    const uint8_t why[] = {PURSUIT_REASON_VISION_FAILSAFE, PURSUIT_REASON_HOLD_REQUESTED, PURSUIT_REASON_LAND_REQUESTED,
                           PURSUIT_REASON_RELEASED, PURSUIT_REASON_LATCHED};
    for (int k = 0; k < 5; ++k) {
        Companion c(bench_cfg());
        CompanionInput in = in_with(true, cmd(bad[k], 0, 0, 0, 1.0f), 0.0f, false);
        in.cmd_has_frame = true; in.cmd_frame = 7; in.cmd_frame_age_ms = 40; in.cmd_source = 2;   /* from the camera */
        c.step(disarmed(in), DT);
        in.cmd_frame = 8;
        const CompanionOutput o = c.step(in, DT);
        TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
        TEST_ASSERT_EQUAL_UINT8(why[k], c.refusal());
    }
}

void test_takeoff_only_with_the_onboard_source_in_control()
{
    CompanionConfig cfg = bench_cfg(); cfg.takeoff_onboard_only = true;
    Companion c(cfg);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
    in.cmd_source = 1;                                       /* the laptop over Wi-Fi */
    c.step(disarmed(in), DT);
    TEST_ASSERT_TRUE(c.step(in, DT).mode != COMP_TAKEOFF);
    TEST_ASSERT_TRUE(c.takeoff_refused());
    Companion d(cfg);
    in.cmd_source = 2;                                       /* the MaixCAM over the UART */
    d.step(disarmed(in), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, d.step(in, DT).mode);
}

void test_takeoff_waits_at_idle_until_the_access_point_is_down()
{
    CompanionConfig cfg = bench_cfg(); cfg.wifi_in_flight = false;
    Companion c(cfg);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
    in.wifi_on = true;
    c.step(disarmed(in), DT);
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    for (int i = 0; i < 75; ++i) { o = c.step(in, DT); TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle); }   /* 1.5 s: still idle */
    in.wifi_on = false;
    for (int i = 0; i < 5; ++i) o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.throttle > 0.0f);                     /* the ramp starts once the radio is off */
}

/* ---- the 3.60 V take-off minimum and the measured hover seed ---- */

void test_takeoff_refused_below_3_60_v_disarmed()
{
    const float v[] = {3.55f, 3.65f};
    for (int k = 0; k < 2; ++k) {
        Companion c(bench_cfg());
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
        in.vbat = v[k];
        const CompanionOutput d = c.step(disarmed(in), DT);
        TEST_ASSERT_EQUAL(k == 0, d.arming_hold);
        in.vbat = 3.90f;                                      /* armed: the reading that counts is the disarmed one */
        const CompanionOutput o = c.step(in, DT);
        if (k == 0) {
            TEST_ASSERT_TRUE(c.takeoff_refused());
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_BATTERY_LAND, c.refusal());
        } else {
            TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
        }
    }
    Companion s(bench_cfg());                                 /* a good disarmed reading, then none for 2.2 s */
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
    s.step(disarmed(in), DT);
    in.vbat_age_s = 3.0f;                                     /* MSP_ANALOG stopped: the 3.90 V is old news */
    for (int i = 0; i < 110; ++i) s.step(disarmed(in), DT);
    TEST_ASSERT_TRUE(s.step(in, DT).mode != COMP_TAKEOFF);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_BATTERY_LAND, s.refusal());
}

void test_no_takeoff_on_an_unmeasured_hover_seed()
{
    CompanionConfig cfg = bench_cfg(); cfg.hover_seed_measured = false;
    Companion c(cfg);
    const pursuit_cmd_t k = cmd(FLY, 0, 0, 0, 1.0f);
    CompanionOutput o = c.step(disarmed(in_with(true, k, 0.0f, false)), DT);
    TEST_ASSERT_TRUE(o.arming_hold);
    o = c.step(in_with(true, k, 0.0f, false), DT);
    TEST_ASSERT_TRUE(o.mode != COMP_TAKEOFF);
    TEST_ASSERT_TRUE(c.takeoff_refused());
    c.set_hover_seed(0.50f, true);                           /* the 'h' command after the tethered hover */
    o = arm_edge(c, k);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    float peak = 0.0f;
    for (int i = 0; i < 150; ++i) { o = c.step(in_with(true, k, 0.0f, false), DT); peak = fmaxf(peak, o.throttle); }
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.65f, peak);            /* the ramp's cap follows the seed: 0.50 + 0.15 */
}

/* ---- the pre-arm interlock (FRONTIER 2.5 item 6) ---- */

void test_interlock_holds_arming_until_everything_checks_out()
{
    for (int k = 0; k <= 11; ++k) {
        CompanionConfig cfg = bench_cfg();
        if (k == 11) cfg.hover_seed_measured = false;
        Companion c(cfg);
        CompanionInput in = disarmed(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false));
        uint8_t want = PURSUIT_REASON_NONE;
        switch (k) {
        case 1: in.fc_alive = false; want = PURSUIT_REASON_FC_SILENT; break;
        case 2: in.fc_override_known = false; want = PURSUIT_REASON_OVERRIDE_UNKNOWN; break;
        case 3: in.fc_profile_ok = false; want = PURSUIT_REASON_PROFILE; break;
        case 4: in.acc_learned = false; want = PURSUIT_REASON_ACC_NOT_LEARNED; break;
        case 5: in.tof.front.state = SECTOR_BLIND; want = PURSUIT_REASON_TOF_BLIND; break;
        case 6: in.tof.rear.state = SECTOR_BLIND; want = PURSUIT_REASON_TOF_BLIND; break;
        case 7: in.tof.front.guard_m = 1.2f; want = PURSUIT_REASON_TOF_RANGE_SHORT; break;   /* under 1.5 m: bright light */
        case 8: in.tof.rear.guard_m = 0.5f; want = PURSUIT_REASON_TOF_RANGE_SHORT; break;    /* under the 0.59 m stop */
        case 9: in.range_frames_ok = false; want = PURSUIT_REASON_NO_HEIGHT; break;
        case 10: in.vbat = 3.50f; want = PURSUIT_REASON_BATTERY_LAND; break;
        case 11: want = PURSUIT_REASON_LATCHED; break;                                       /* hover seed not measured */
        default: break;
        }
        const CompanionOutput o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(want, c.interlock());
        TEST_ASSERT_EQUAL(want != PURSUIT_REASON_NONE, o.arming_hold);
    }
    Companion a(bench_cfg());
    CompanionInput in = disarmed(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false));
    in.tof.front.state = SECTOR_ABSENT;                      /* no front sensor at all: blind for the onboard build */
    TEST_ASSERT_TRUE(a.step(in, DT).arming_hold);
    TEST_ASSERT_TRUE(a.tof_blind());
    in.tof.front.state = SECTOR_STREAMING;
    in.tof.rear.state = SECTOR_ABSENT;                       /* the rear is optional: absent is no fault */
    TEST_ASSERT_FALSE(a.step(in, DT).arming_hold);
    in.flow_streaming = false;
    TEST_ASSERT_TRUE(a.step(in, DT).arming_hold);
}

static ShieldView front_at(float d, bool rear_clear)
{
    ShieldView v = clear_view();
    v.front.d_m = d;
    if (!rear_clear) {
        v.rear.state = SECTOR_ABSENT;
        v.rear.d_m = 1e9f;
        v.rear.guard_m = 0.0f;
    }
    return v;
}

void test_takeoff_refused_with_a_return_inside_1_2_m()
{
    Companion c(bench_cfg());
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false);
    in.tof = front_at(1.0f, true);
    c.step(disarmed(in), DT);
    TEST_ASSERT_TRUE(c.step(in, DT).mode != COMP_TAKEOFF);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_KEEPOUT, c.refusal());
}

/* The front sector as the 4x4 sensor delivers it (tof.cpp), on the floor with the landed lens height, into the pre-arm
 * interlock. In the dark every zone is guaranteed to 1.8 m or more (the corners; DS13754 4x4 minimums), past the 1.5 m
 * the interlock needs, so arming is released; at 5 klx the corners fall to 0.85 m and arming is held
 * (TOF_RANGE_SHORT). With the 8x8 minimums (0.6 m at the corners even in the dark) it could never be released: the
 * reason the build runs 4x4 (DECISIONS_2026-11-22.md section 4 item 2). */
void test_the_4x4_front_releases_arming_in_the_dark_and_holds_it_in_bright_light()
{
    for (int k = 0; k < 3; ++k) {
        TofConfig tc;
        if (k == 2) {                                        /* the 8x8, 15 Hz minimums, for comparison */
            tc.guard_inner_dark_mm = 900;
            tc.guard_inner_bright_mm = 600;
            tc.guard_corner_dark_mm = 600;
            tc.guard_corner_bright_mm = 400;
        }
        TofProcessor p(tc);
        TofRaw raw;
        raw.front_found = raw.front_ok = true;
        raw.f.frame = 1;
        raw.f.ms = 1000;
        for (int i = 0; i < TOF_FRONT_ZONES; ++i) {          /* a room 3.5 m deep */
            raw.f.mm[i] = 3500;
            raw.f.status[i] = 5;
            raw.f.ntarget[i] = 1;
            raw.f.ambient[i] = (k == 1) ? 40u : 1u;          /* 40 kcps/SPAD: the 5 klx anchor (est) */
        }
        TofResult r;
        p.process(raw, 1010, true, true, 0.0034f, true, 0.0f, 0.0f, r);
        Companion c(bench_cfg());
        CompanionInput in = disarmed(in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.0f, false));
        in.tof = r.view;                                     /* no rear sensor: absent */
        const CompanionOutput o = c.step(in, DT);
        if (k == 0) {
            TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.8f, r.view.front.guard_m);
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_NONE, c.interlock());
            TEST_ASSERT_FALSE(o.arming_hold);
        } else {
            TEST_ASSERT_FLOAT_WITHIN(1e-4f, k == 1 ? 0.85f : 0.6f, r.view.front.guard_m);
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_TOF_RANGE_SHORT, c.interlock());
            TEST_ASSERT_TRUE(o.arming_hold);
        }
    }
}

/* ---- V-01: a frozen range, and a re-seat that can never command a climb ---- */

static void kf_on(CompanionInput &in)
{
    in.imu_valid = true;
    in.acc_z_g = 1.0f;
}

/* Flying at h on the height filter for n passes; the last throttle. */
static float steady_on_the_filter(Companion &c, float h, int n = 250)
{
    CompanionOutput o{};
    for (int i = 0; i < n; ++i) {
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, h), h);
        kf_on(in);
        o = c.step(in, DT);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    return o.throttle;
}

void test_frozen_range_is_lost_at_once()
{
    Companion c = flying_at(0.6f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.6f);
    in.range_same_n = 14;                                    /* 14 identical millimetre readings: still a height */
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.height_valid);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    in.range_same_n = 15;                                    /* 0.5 s frozen to the millimetre: a stuck sensor */
    o = c.step(in, DT);
    TEST_ASSERT_FALSE(o.height_valid);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);         /* the range-loss landing */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_RANGE_LOST, o.reason);
}

void test_reseat_followed_by_the_range_is_a_real_surface()
{
    Companion c = flying_at(0.6f);
    steady_on_the_filter(c, 0.6f);
    CompanionOutput o{};
    for (int i = 0; i < 6; ++i) {                            /* a 0.3 m table comes under it */
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.3f); kf_on(in);
        o = c.step(in, DT);
    }
    TEST_ASSERT_TRUE(c.reseat_probe_active());
    TEST_ASSERT_FLOAT_WITHIN(0.03f, -0.3f, c.floor_offset_m());   /* still 0.6 m above the take-off floor */
    float r = 0.3f;
    for (int i = 0; i < 40; ++i) {                           /* the probe's descent, and the range follows it */
        r = fmaxf(0.22f, r - 0.002f);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), r); kf_on(in);
        o = c.step(in, DT);
    }
    TEST_ASSERT_FALSE(c.reseat_probe_active());
    TEST_ASSERT_TRUE(o.height_valid);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
}

/* A strap tail or a hand under the lens: the range is valid but wrong, and stays put while the aircraft sinks. */
void test_reseat_the_range_does_not_follow_loses_the_range()
{
    Companion c = flying_at(0.6f);
    steady_on_the_filter(c, 0.6f);
    CompanionOutput o{};
    int i = 0;
    for (; i < 100 && o.mode != COMP_BLIND_LAND; ++i) {
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.3f); kf_on(in);
        o = c.step(in, DT);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);         /* lost for the rest of the flight: the range-loss landing */
    TEST_ASSERT_INT_WITHIN(3, 53, i);                        /* three samples to re-seat, then the 1 s probe */
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.6f); kf_on(in);
    o = c.step(in, DT);
    TEST_ASSERT_FALSE(o.height_valid);                       /* untrusted until the ground, whatever it reads */
}

/* While a re-seat is unconfirmed the hold's target never rises above the height at the re-seat, even if the command
 * asks for more height at that moment, and the throttle stays under what it was flying on. */
void test_reseat_never_commands_a_climb()
{
    Companion c = flying_at(0.6f);
    const float flown = steady_on_the_filter(c, 0.6f);
    float sp_peak = 0.0f, thr_peak = 0.0f;
    int probing = 0;
    for (int i = 0; i < 45; ++i) {                           /* the table, then a climb asked to 1.0 m */
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, i < 3 ? 0.6f : 1.0f), 0.3f); kf_on(in);
        const CompanionOutput o = c.step(in, DT);
        if (c.reseat_probe_active()) {
            probing++;
            sp_peak = fmaxf(sp_peak, c.hold_setpoint_m());
            thr_peak = fmaxf(thr_peak, o.throttle);
        }
    }
    TEST_ASSERT_TRUE(probing > 30);
    TEST_ASSERT_TRUE(sp_peak <= 0.3f + 0.02f);               /* old target: 1.0 - 0.3 - 0.08 = 0.62 */
    TEST_ASSERT_TRUE(thr_peak <= flown + 0.01f);
}

/* SAF-R07: over a table the 1.0 m ceiling stays a height above the take-off floor, not above the table. */
void test_ceiling_over_a_table_stays_1_m_above_the_takeoff_floor()
{
    Companion c = flying_at(0.6f);
    steady_on_the_filter(c, 0.6f);
    for (int i = 0; i < 6; ++i) {                            /* a 0.3 m table */
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.3f); kf_on(in);
        c.step(in, DT);
    }
    float r = 0.3f;
    for (int i = 0; i < 40; ++i) {                           /* a real surface: the range follows the probe */
        r = fmaxf(0.22f, r - 0.002f);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), r); kf_on(in);
        c.step(in, DT);
    }
    TEST_ASSERT_FALSE(c.reseat_probe_active());
    CompanionOutput o{};
    for (int i = 0; i < 100; ++i) {                          /* 0.6 m asked: 0.3 m above the table */
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), r); kf_on(in);
        o = c.step(in, DT);
    }
    TEST_ASSERT_FLOAT_WITHIN(0.03f, 0.3f, c.hold_setpoint_m());
    for (int i = 0; i < 150; ++i) {                          /* 1.5 m asked for 3 s */
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.5f), r); kf_on(in);
        o = c.step(in, DT);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_FLOAT_WITHIN(0.03f, 0.7f, c.hold_setpoint_m());   /* 1.0 m above the floor = 0.7 m above the table */
}

/* ---- EC-05: a missing sample rides the filter for 150 ms; EC-01: a sample is moved to now ---- */

void test_one_missing_range_sample_rides_the_filter()
{
    Companion c = flying_at(0.6f);
    steady_on_the_filter(c, 0.6f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.0f, false); kf_on(in);   /* a no-reading frame */
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.height_valid);                        /* on the filter's prediction */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.6f, o.height_m);
    int i = 0;
    for (; i < 20 && o.mode == COMP_FOLLOW; ++i) o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);         /* over 0.15 s: lost */
    TEST_ASSERT_TRUE(i >= 5 && i <= 8);
}

void test_range_sample_is_moved_to_now_on_the_climb_rate()
{
    float lead[2] = {0.0f, 0.0f};
    for (int k = 0; k < 2; ++k) {
        Companion c = flying_at(0.4f);
        steady_on_the_filter(c, 0.4f, 100);
        CompanionOutput o{};
        float r = 0.4f;
        for (int i = 0; i < 60; ++i) {                       /* climbing at 0.5 m/s, a sample every pass */
            r += 0.5f * DT;
            CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), r); kf_on(in);
            in.range_age_s = k ? 0.10f : 0.0f;
            o = c.step(in, DT);
        }
        lead[k] = o.height_m - r;
    }
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.5f * 0.10f, lead[1] - lead[0]);   /* 0.1 s older: carried 5 cm further */
}

/* ---- FW-01 / SAF-R01: a link-loss HOLD never hands back on one bad range frame ---- */

void test_link_loss_hold_with_a_bad_range_frame_lands_never_hands_back()
{
    Companion c = flying_at(1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 30; ++i) o = c.step(in_with(false, pursuit_cmd_t{}, 1.0f), DT);   /* link lost: HOLD */
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    o = c.step(in_with(false, pursuit_cmd_t{}, 0.0f, false), DT);                          /* one no-reading frame */
    TEST_ASSERT_TRUE(o.stream);                              /* never the pilot's loose throttle stick */
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);
    for (int i = 0; i < 5; ++i) o = c.step(in_with(false, pursuit_cmd_t{}, 1.0f), DT);      /* the range is back */
    TEST_ASSERT_TRUE(o.mode == COMP_BLIND_LAND || o.mode == COMP_DESCEND);   /* a landing either way */
    TEST_ASSERT_TRUE(o.stream);
}

/* ---- the frame-age HOLD (FRONTIER 2.5 item 4) ---- */

static CompanionInput onboard(const pursuit_cmd_t &k, float range, uint32_t frame, uint32_t age_ms)
{
    CompanionInput in = in_with(true, k, range);
    in.cmd_has_frame = true;
    in.cmd_frame = frame;
    in.cmd_frame_age_ms = age_ms;
    in.cmd_source = 2;
    return in;
}

void test_old_camera_frame_is_a_hold_then_a_landing()
{
    Companion c = flying_at(1.0f);
    CompanionOutput o{};
    uint32_t f = 100;
    for (int i = 0; i < 10; ++i) o = c.step(onboard(cmd(FLY, 3.0f, 0, 0, 1.0f), 1.0f, ++f, 120), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);             /* 120 ms old: still following */
    o = c.step(onboard(cmd(FLY, 3.0f, 0, 0, 1.0f), 1.0f, ++f, 200), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);               /* 200 ms old: a frozen pipeline is not followed */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_FRAME_STALE, o.reason);
    TEST_ASSERT_TRUE(c.frame_stale());
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    for (int i = 0; i < 200 && o.mode == COMP_HOLD; ++i) o = c.step(onboard(cmd(FLY, 3.0f, 0, 0, 1.0f), 1.0f, ++f, 200), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);            /* the failsafe timer: 3 s without flow */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_FRAME_STALE, o.reason);
}

void test_frozen_frame_counter_is_a_hold()
{
    Companion c = flying_at(1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 6; ++i) o = c.step(onboard(cmd(FLY, 3.0f, 0, 0, 1.0f), 1.0f, 500, 40), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);             /* the same frame for 0.1 s: still fine */
    for (int i = 0; i < 4; ++i) o = c.step(onboard(cmd(FLY, 3.0f, 0, 0, 1.0f), 1.0f, 500, 40), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);               /* fresh sequence numbers, one frame for 0.18 s */
    TEST_ASSERT_TRUE(c.frame_stale());
}

/* ---- gestures, from the camera only ---- */

void test_land_gesture_lands_and_stops_the_props()
{
    Companion c = flying_at(0.6f);
    uint32_t f = 10;
    CompanionOutput o = c.step(onboard(cmd(FLY | PURSUIT_FLAG_REQ_LAND, 0, 0, 0, 0.6f), 0.6f, ++f, 40), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_LAND_REQUESTED, o.reason);
    float h = 0.6f;
    for (int i = 0; i < 400 && o.mode != COMP_GROUNDED; ++i) {   /* the gesture dropped, still armed: committed */
        h = fmaxf(0.03f, h - 0.5f * DT);
        o = c.step(onboard(cmd(FLY, 0, 0, 0, 0.6f), h, ++f, 40), DT);
        TEST_ASSERT_TRUE(o.mode != COMP_FOLLOW);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_TRUE(o.ground_disarm);                        /* perched: the props stop */
}

void test_hold_gesture_holds_with_no_landing_timer()
{
    Companion c = flying_at(0.6f);
    CompanionOutput o{};
    uint32_t f = 10;
    for (int i = 0; i < 750; ++i) {                           /* 15 s */
        o = c.step(onboard(cmd(FLY | PURSUIT_FLAG_REQ_HOLD, 4.0f, 0, 0, 0.6f), 0.6f, ++f, 40), DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    }
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_HOLD_REQUESTED, o.reason);
    TEST_ASSERT_TRUE(o.land_in_s < 0.0f);
    o = c.step(onboard(cmd(FLY, 4.0f, 0, 0, 0.6f), 0.6f, ++f, 40), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);             /* released: following again */
}

void test_gesture_flags_from_the_laptop_are_ignored()
{
    Companion c = flying_at(0.6f);
    CompanionOutput o = c.step(in_with(true, cmd(FLY | PURSUIT_FLAG_REQ_LAND, 0, 0, 0, 0.6f), 0.6f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    o = c.step(in_with(true, cmd(FLY | PURSUIT_FLAG_REQ_HOLD, 0, 0, 0, 0.6f), 0.6f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
}

/* ---- SAF-16: the ground disarm; FW-02 and CB-03: upsets ---- */

void test_ground_disarm_only_on_the_floor_never_in_the_air()
{
    /* a cut in the air (inverted) at 0.6 m: throttle low at once, but no disarm until it is on the floor */
    Companion c = flying_at(0.6f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.6f);
    in.roll_deg = 120.0f;
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_FALSE(o.ground_disarm);                       /* last trusted height 0.6 m, not at rest */
    in.roll_deg = 0.0f;                                       /* on the floor now: still, 1 g, range blind */
    kf_on(in);
    in.range_valid = in.range_new = false;
    for (int i = 0; i < 20; ++i) { o = c.step(in, DT); TEST_ASSERT_FALSE(o.ground_disarm); }   /* 0.4 s */
    for (int i = 0; i < 10; ++i) o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.ground_disarm);                        /* at rest for 0.5 s: on the floor */
}

/* The pilot flying by hand (override off) and landing: never the companion's aircraft to disarm. */
void test_ground_disarm_never_in_handback()
{
    Companion c = flying_at(0.6f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.6f), 0.6f);
    in.fc_override_on = false;
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    in.range_m = 0.03f;                                       /* landed by the pilot, armed, then tipped */
    for (int i = 0; i < 10; ++i) { o = c.step(in, DT); TEST_ASSERT_FALSE(o.ground_disarm); }
    in.roll_deg = 40.0f;
    for (int i = 0; i < 10; ++i) { o = c.step(in, DT); TEST_ASSERT_FALSE(o.ground_disarm); }
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
    /* landed by the companion, its disarm still pending (Betaflight armed), then the pilot takes the override back */
    Companion d = flying_at(0.3f);
    o = d.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.3f), DT);
    for (int i = 0; i < 60 && o.mode != COMP_GROUNDED; ++i)
        o = d.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.03f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_TRUE(o.ground_disarm);
    CompanionInput back = in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.03f);
    back.fc_override_on = false;
    for (int i = 0; i < 10; ++i) {
        o = d.step(back, DT);
        TEST_ASSERT_FALSE(o.ground_disarm);                   /* the pilot's aircraft from here */
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, o.mode);
}

void test_crash_on_the_floor_disarms_at_once()
{
    Companion c(bench_cfg());
    const pursuit_cmd_t k = cmd(FLY, 0, 0, 0, 1.0f);
    CompanionOutput o = arm_edge(c, k);
    for (int i = 0; i < 60; ++i) o = c.step(in_with(true, k, 0.0f, false), DT);   /* on the ramp */
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    TEST_ASSERT_TRUE(o.throttle > 0.0f);
    CompanionInput in = in_with(true, k, 0.0f, false);
    in.roll_deg = 35.0f;                                     /* a prop caught on something: over 25 deg */
    o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);            /* one pass is a jolt */
    o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_TRUE(o.ground_disarm);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_TIPOVER, o.reason);
}

void test_tumble_in_the_air_cuts_a_bump_does_not()
{
    Companion c = flying_at(0.8f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
    in.roll_deg = 65.0f;                                     /* over 60 deg for 0.2 s: a bump */
    CompanionOutput o{};
    for (int i = 0; i < 10; ++i) o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.mode != COMP_GROUNDED);
    in.roll_deg = 0.0f;
    for (int i = 0; i < 5; ++i) o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.stream && o.throttle > 0.0f);
    in.roll_deg = 65.0f;                                     /* 0.3 s: a tumble */
    for (int i = 0; i < 16; ++i) o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1000, o.ch[2]);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_TIPOVER, o.reason);
}

void test_guard_strike_starts_a_landing()
{
    for (int k = 0; k < 2; ++k) {
        Companion c = flying_at(0.8f);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
        kf_on(in);
        CompanionOutput o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        in.acc_x_g = k == 0 ? 1.5f : 0.0f;                    /* inside the band: 0.8 g from 1 g, or 300 deg/s */
        in.gyro_yaw_dps = k == 1 ? 300.0f : 0.0f;
        o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        in.acc_x_g = k == 0 ? 3.0f : 0.0f;                    /* a strike: 2.2 g from 1 g, or 450 deg/s */
        in.gyro_yaw_dps = k == 1 ? 450.0f : 0.0f;
        o = c.step(in, DT);
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_CONTACT, o.reason);
        in.acc_x_g = 0.0f;
        in.gyro_yaw_dps = 0.0f;
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, c.step(in, DT).mode);   /* committed */
    }
}

void test_profile_change_in_flight_lands()
{
    Companion c = flying_at(0.8f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
    in.fc_profile_ok = false;                                /* another PID, rate or battery profile: other limits */
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_PROFILE, o.reason);
    in.fc_profile_ok = true;
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, c.step(in, DT).mode);   /* committed */
}

/* ---- FW-07: battery reading faults, the cap latch, the mAh backstop ---- */

void test_battery_reading_fault_in_flight_lands_after_10_s()
{
    for (int k = 0; k < 2; ++k) {
        Companion c = flying_at(0.8f);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
        if (k == 0) in.vbat_age_s = 3.0f;                     /* MSP_ANALOG stopped */
        else in.vbat = 4.80f;                                 /* not a 1S reading */
        CompanionOutput o{};
        int i = 0;
        for (; i < 600 && o.mode != COMP_DESCEND; ++i) {
            o = c.step(in, DT);
            if (i == 30) TEST_ASSERT_TRUE(c.batt_fault());    /* the BATTERY light within 0.6 s */
        }
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_BATTERY_LAND, o.reason);
        TEST_ASSERT_INT_WITHIN(2, 500, i);
    }
}

void test_battery_cap_stays_latched_until_the_ground()
{
    Companion c = flying_at(0.4f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 0.4f);   /* a climb demand */
    in.vbat = 3.25f;
    CompanionOutput o{};
    for (int i = 0; i < 120; ++i) o = c.step(in, DT);
    TEST_ASSERT_TRUE(c.batt_cap());
    in.vbat = 3.50f;                                          /* the sag recovers under the lighter load */
    for (int i = 0; i < 200; ++i) {
        o = c.step(in, DT);
        TEST_ASSERT_TRUE(o.throttle <= 0.45f + 0.15f + 0.01f);
    }
    TEST_ASSERT_TRUE(c.batt_cap());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_BATTERY_CAP, o.reason);
}

/* PWR-08 on the two GNB packs: 84 % of 2 x 1050 mAh rated (no minimum capacity published) is 1764 mAh (est). The
 * P30B's 2450 mAh was more than the packs hold, so the backstop could never act. */
void test_mah_backstop_lands()
{
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 0.84f * 2.0f * 1050.0f, CompanionConfig().mah_land);
    Companion c = flying_at(0.8f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 0.8f), 0.8f);
    in.mah_drawn = 1700.0f;
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, c.step(in, DT).mode);
    in.mah_drawn = 1770.0f;                                   /* over 84 % of the two packs' 2100 mAh */
    const CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_BATTERY_LAND, o.reason);
}

/* ---- EC-02: leaning against drift ---- */

static void flow_at(CompanionInput &in, float vx, float vy, float h)
{
    in.flow_new = true;
    in.flow_quality = 100;
    in.flow_dt_s = DT;
    in.flow_x = (int32_t)lroundf(vx / h * DT / 0.0005f);
    in.flow_y = (int32_t)lroundf(vy / h * DT / 0.0005f);
}

void test_vision_follow_leans_against_its_own_sideways_slide()
{
    for (int pilot = 0; pilot < 2; ++pilot) {
        CompanionConfig cfg = flight_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
        Companion c(cfg);
        pursuit_cmd_t k = cmd(FLY | PURSUIT_FLAG_LOCKED, 0, 0, 0, 1.0f);
        k.light = pilot ? PURSUIT_LIGHT_PILOT : PURSUIT_LIGHT_LOCKED;
        airborne(c, k, 1.0f);
        CompanionOutput o{};
        for (int i = 0; i < 25; ++i) {                        /* sliding right at 0.2 m/s, no roll asked */
            CompanionInput in = in_with(true, k, 1.0f);
            flow_at(in, 0.0f, 0.2f, 1.0f);
            o = c.step(in, DT);
        }
        TEST_ASSERT_TRUE(o.flow_valid);
        if (pilot) TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);  /* the pilot's claim: no correction */
        else TEST_ASSERT_TRUE(o.ch[0] < 1500);               /* a lock: left wing down against the slide */
    }
}

/* EC-02 b: after a drift has stopped, HOLD still leans back toward where it began. */
void test_hold_leans_against_the_distance_drifted()
{
    CompanionConfig cfg = bench_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 75; ++i) {                            /* 1 s forward at 0.2 m/s, then 0.5 s still */
        CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
        flow_at(in, i < 50 ? 0.2f : 0.0f, 0.0f, 1.0f);
        o = c.step(in, DT);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_TRUE(fabsf(o.vx_ms) < 0.02f);
    TEST_ASSERT_TRUE(o.ch[1] < 1500 - 10);                    /* nose up, back toward the HOLD point (5 deg per m) */
}

/* ---- the shield on the companion, flight configuration ---- */

void test_shield_takes_the_forward_command_away_inside_1_5_m()
{
    Companion c(flight_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 6.0f, 0, 1.0f), 1.0f);
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.ch[1] > 1550);                         /* 4 m clear: forward allowed */
    in.tof = front_at(1.4f, true);
    o = c.step(in, DT);
    TEST_ASSERT_TRUE(o.ch[1] <= 1500);
    TEST_ASSERT_TRUE(o.shield & PURSUIT_SHIELD_KEEPOUT);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_KEEPOUT, o.reason);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
}

void test_shield_backs_away_with_the_rear_clear_and_lands_without_it()
{
    for (int rear = 0; rear < 2; ++rear) {
        Companion c(flight_cfg());
        airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
        CompanionInput in = in_with(true, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
        in.tof = front_at(1.1f, rear == 1);
        CompanionOutput o = c.step(in, DT);
        if (!rear) {                                          /* one frame: held, no forward, not yet landing */
            TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
            TEST_ASSERT_TRUE(o.ch[1] <= 1500);
            o = c.step(in, DT);                               /* no frame counter: the next pass is the next frame */
        }
        if (rear) {
            TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
            TEST_ASSERT_TRUE(o.ch[1] < 1500);                 /* nose up: backing away */
            TEST_ASSERT_TRUE(o.shield & PURSUIT_SHIELD_BACKING);
        } else {
            TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);    /* nowhere to back to: hold and land */
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_KEEPOUT_LAND, o.reason);
            TEST_ASSERT_TRUE(o.ch[1] <= 1500);
        }
    }
}

/* Rule 3's committed landing waits for two front frames in a row inside 1.2 m (shield.h): one bad frame (the floor
 * outside the floor mask at the SIL's take-off hand-over, s01_gate3_b, 29 Nov) holds but does not land. The same frame
 * seen on two passes is one frame; a clear frame between starts the count again. */
void test_keep_out_landing_needs_two_front_frames()
{
    Companion c(flight_cfg());
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionInput in = in_with(true, cmd(FLY, 0, 3.0f, 0, 1.0f), 1.0f);
    in.tof = front_at(1.1f, false);
    in.tof.front.frame = 41;
    CompanionOutput o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_TRUE(o.ch[1] <= 1500);                        /* no forward command from the first frame */
    TEST_ASSERT_TRUE(o.shield & PURSUIT_SHIELD_HOLD_LAND);
    o = c.step(in, DT);                                       /* frame 41 again */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    in.tof = front_at(4.0f, false);
    in.tof.front.frame = 42;                                  /* clear */
    o = c.step(in, DT);
    in.tof = front_at(1.1f, false);
    in.tof.front.frame = 43;
    o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    in.tof.front.frame = 44;                                  /* the second in a row */
    o = c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_KEEPOUT_LAND, o.reason);
}

/* A 200 deg/s yaw over a still floor: the lens, 34.4 mm ahead of the CG (calc), moves 0.12 m/s sideways and the flow
 * reads it. The CG does not move, and the velocity the hold and the shield use is the CG's. */
void test_flow_yaw_at_the_lens_is_not_velocity()
{
    CompanionConfig cfg = flight_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    const float r = 200.0f * 0.017453293f;
    const float v_lens = r * 0.0344f;
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 0.120f, v_lens);
    CompanionOutput o{};
    for (int i = 0; i < 25; ++i) {
        CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
        flow_at(in, 0.0f, v_lens, 1.0f);
        in.gyro_yaw_dps = 200.0f;
        o = c.step(in, DT);
    }
    TEST_ASSERT_TRUE(o.flow_valid);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, o.vy_ms);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, o.vx_ms);
}

/* HOLD braking a backward drift leans forward, toward a return 1.3 m ahead: the keep-out wins. */
void test_shield_limits_the_hold_lean_too()
{
    CompanionConfig cfg = flight_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    CompanionOutput o{};
    for (int i = 0; i < 25; ++i) {
        CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
        flow_at(in, -0.3f, 0.0f, 1.0f);
        in.tof = front_at(1.3f, true);
        o = c.step(in, DT);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_TRUE(o.ch[1] <= 1500);
    TEST_ASSERT_TRUE(o.shield & PURSUIT_SHIELD_KEEPOUT);
}

/* The HOLD lean against a 0.7 m/s backward drift, a person 1.3 m ahead and a wall 0.5 m behind: the lean that stops the
 * drift gets through (shield.h rule 2a), and is gone once the drift is. */
void test_shield_lets_hold_brake_toward_a_wall_behind()
{
    CompanionConfig cfg = flight_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    Companion c(cfg);
    airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
    for (int k = 0; k < 2; ++k) {
        CompanionOutput o{};
        for (int i = 0; i < 50; ++i) {
            CompanionInput in = in_with(true, cmd(FLY | PURSUIT_FLAG_FAILSAFE, 0, 0, 0, 1.0f), 1.0f);
            flow_at(in, k ? 0.0f : -0.7f, 0.0f, 1.0f);
            in.tof = front_at(1.3f, true);
            in.tof.rear.d_m = 0.5f;
            in.tof.rear.measured = true;
            o = c.step(in, DT);
        }
        TEST_ASSERT_TRUE(o.shield & PURSUIT_SHIELD_KEEPOUT);
        if (k == 0) TEST_ASSERT_TRUE(o.ch[1] > 1500);
        else TEST_ASSERT_TRUE(o.ch[1] <= 1500);
    }
}

void test_blind_front_caps_the_forward_speed_at_0_3_m_s()
{
    CompanionConfig cfg = flight_cfg(); cfg.flow.scale_x = cfg.flow.scale_y = 0.0005f;
    for (int blind = 0; blind < 2; ++blind) {
        Companion c(cfg);
        airborne(c, cmd(FLY, 0, 0, 0, 1.0f), 1.0f);
        CompanionOutput o{};
        for (int i = 0; i < 25; ++i) {                        /* moving forward at 0.3 m/s, 6 deg asked */
            CompanionInput in = in_with(true, cmd(FLY, 0, 6.0f, 0, 1.0f), 1.0f);
            flow_at(in, 0.3f, 0.0f, 1.0f);
            if (blind) in.tof.front.state = SECTOR_BLIND;
            o = c.step(in, DT);
        }
        if (blind) {
            TEST_ASSERT_TRUE(o.ch[1] <= 1500 + 13);           /* at 0.3 m/s already: the drag lean only, 0.6 deg */
            TEST_ASSERT_TRUE(o.shield & PURSUIT_SHIELD_FRONT_BLIND);
        } else {
            TEST_ASSERT_TRUE(o.ch[1] >= 1600);                /* 6 deg */
        }
    }
}

/* ---- the I/O pieces: arming commands, Wi-Fi, UDP, the range sample, link quality ---- */

void test_arming_command_never_holds_an_armed_flight_controller_unless_disarming()
{
    /* armed: a hold would disarm it in the air, so nothing but the ground disarm, repeated every 100 ms */
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_NONE, arming_command(true, false, true, false, ARM_CMD_NONE, 5000));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_NONE, arming_command(true, false, false, false, ARM_CMD_RELEASE, 5000));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_HOLD, arming_command(true, false, false, true, ARM_CMD_RELEASE, 0));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_NONE, arming_command(true, false, false, true, ARM_CMD_HOLD, 50));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_HOLD, arming_command(true, false, false, true, ARM_CMD_HOLD, 100));
    /* disarmed: the hold or its release, on a change and every second (a rebooted Betaflight forgets it) */
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_HOLD, arming_command(false, true, true, false, ARM_CMD_RELEASE, 0));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_NONE, arming_command(false, true, true, false, ARM_CMD_HOLD, 500));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_HOLD, arming_command(false, true, true, false, ARM_CMD_HOLD, 1000));
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_RELEASE, arming_command(false, true, false, false, ARM_CMD_HOLD, 0));
    /* not known either way (a stale STATUS): nothing */
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_NONE, arming_command(false, false, true, true, ARM_CMD_NONE, 5000));
}

void test_wifi_runs_only_while_betaflight_reports_disarmed()
{
    TEST_ASSERT_TRUE(wifi_may_run(false, true, 2000, true));
    TEST_ASSERT_FALSE(wifi_may_run(false, true, 1999, true));     /* 2 s after the disarm */
    TEST_ASSERT_FALSE(wifi_may_run(false, false, 60000, true));   /* armed, or STATUS stale */
    TEST_ASSERT_FALSE(wifi_may_run(false, true, 60000, false));   /* the companion is not on the ground */
    TEST_ASSERT_TRUE(wifi_may_run(true, false, 0, false));        /* the laptop bench build */
}

/* Arduino core 2.0.17 WiFiUDP as far as udp_drain is concerned: parsePacket() returns 0 while the last datagram has
 * unread bytes, until flush(). */
struct FakeUdp {
    uint8_t q[12][128];
    int len[12];
    int n = 0, head = 0, unread = 0;
    void push(const uint8_t *b, int l) { memcpy(q[n], b, (size_t)l); len[n++] = l; }
    int parsePacket()
    {
        if (unread > 0 || head >= n) return 0;
        unread = len[head];
        return len[head];
    }
    int read(uint8_t *b, int cap)
    {
        const int k = unread < cap ? unread : cap;
        memcpy(b, q[head], (size_t)k);
        unread -= k;
        if (unread == 0) head++;
        return k;
    }
    void flush()
    {
        if (unread > 0) { unread = 0; head++; }
    }
};

void test_udp_drain_reads_an_oversize_datagram_whole_and_the_next_command_still_arrives()
{
    FakeUdp u;
    uint8_t big[65];
    memset(big, 0x55, sizeof(big));
    pursuit_cmd_t good = cmd(FLY, 0, 0, 0, 1.0f);
    good.seq = 1;
    good.crc = pursuit_crc16((const uint8_t *)&good, sizeof(good) - 2);
    u.push(big, 65);                                          /* one datagram longer than the buffer */
    u.push((const uint8_t *)&good, (int)sizeof(good));
    uint8_t buf[64];
    uint32_t foreign = 0;
    int got = 0;
    int k = udp_drain(u, buf, (int)sizeof(buf), 8, foreign, [&](const uint8_t *, int len) {
        if (len == (int)sizeof(pursuit_cmd_t)) got++;
    });
    TEST_ASSERT_EQUAL_INT(2, k);
    TEST_ASSERT_EQUAL_INT(1, got);                            /* old code: stuck on the oversize one until a reboot */
    TEST_ASSERT_EQUAL_UINT32(1, foreign);
    for (int i = 0; i < 10; ++i) u.push((const uint8_t *)&good, (int)sizeof(good));
    k = udp_drain(u, buf, (int)sizeof(buf), 8, foreign, [&](const uint8_t *, int) { got++; });
    TEST_ASSERT_EQUAL_INT(8, k);                              /* bounded per pass */
}

void test_range_sample_counts_a_frozen_value_and_skips_quality_zero()
{
    RangeSample r;
    TEST_ASSERT_FALSE(r.streaming(0, 200));
    for (int i = 0; i < 5; ++i) r.on_frame(200, 612, (uint32_t)(i * 33));
    TEST_ASSERT_EQUAL_UINT16(5, r.same_n);
    r.on_frame(0, 612, 200);                                  /* quality 0: no sample either way */
    TEST_ASSERT_EQUAL_UINT16(5, r.same_n);
    TEST_ASSERT_EQUAL_UINT32(5, r.count);
    TEST_ASSERT_FALSE(r.valid(200, 200));
    TEST_ASSERT_TRUE(r.streaming(200, 200));                  /* but the sensor is sending */
    r.on_frame(200, 613, 233);
    TEST_ASSERT_EQUAL_UINT16(1, r.same_n);                    /* one millimetre of change: alive */
    TEST_ASSERT_FALSE(r.streaming(433, 200));
}

void test_link_quality_from_crsf_channel_15()
{
    TEST_ASSERT_EQUAL_UINT8(0, lq_from_us(988));
    TEST_ASSERT_EQUAL_UINT8(100, lq_from_us(2012));
    TEST_ASSERT_EQUAL_UINT8(50, lq_from_us(1500));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LQ_UNKNOWN, lq_from_us(0));       /* not read */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LQ_UNKNOWN, lq_from_us(2500));
}

/* ---- the flight controller's replies: STATUS_EX profiles, ANALOG, RC, the arming command ---- */

void test_fc_status_ex_reads_profiles_and_arming_flags()
{
    FcLink fc;
    const uint8_t ids[3] = {0, 1, 50};
    learn_boxes(fc, ids, 3);
    uint8_t st[27] = {0};
    st[6] = 0x01;                  /* ARM */
    st[17] = 0x04;                 /* arming disable flags (u32 at 17 with no extension bytes) */
    feed_reply(fc, MSP_STATUS_EX, st, 27, 0);
    TEST_ASSERT_TRUE(fc.state().armed);
    TEST_ASSERT_TRUE(fc.profiles_ok());
    TEST_ASSERT_EQUAL_UINT32(4, fc.state().arming_flags);
    st[14] = 1;                    /* rate profile 2 */
    feed_reply(fc, MSP_STATUS_EX, st, 27, 20);
    TEST_ASSERT_FALSE(fc.profiles_ok());
    st[14] = 0;
    st[26] = 1;                    /* battery profile 2 */
    feed_reply(fc, MSP_STATUS_EX, st, 27, 40);
    TEST_ASSERT_FALSE(fc.profiles_ok());
    st[26] = 0;
    st[10] = 2;                    /* PID profile 3 */
    feed_reply(fc, MSP_STATUS_EX, st, 27, 60);
    TEST_ASSERT_FALSE(fc.profiles_ok());
    st[10] = 0;
    feed_reply(fc, MSP_STATUS_EX, st, 27, 80);
    TEST_ASSERT_TRUE(fc.profiles_ok());
}

void test_fc_analog_reads_volts_amps_and_mah()
{
    FcLink fc;
    uint8_t p[9] = {0};
    p[0] = 38;                                 /* legacy 0.1 V */
    p[1] = 0xD0; p[2] = 0x07;                  /* 2000 mAh */
    p[5] = 0x2C; p[6] = 0x01;                  /* 300: 3.00 A */
    p[7] = 0x7A; p[8] = 0x01;                  /* 378: 3.78 V */
    feed_reply(fc, MSP_ANALOG, p, 9, 500);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.78f, fc.state().vbat);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.00f, fc.state().ibat);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 2000.0f, fc.state().mah);
    TEST_ASSERT_EQUAL_UINT32(500, fc.state().analog_ms);
}

void test_fc_rc_reads_link_quality_from_channel_15()
{
    FcLink fc;
    uint8_t p[32] = {0};
    p[28] = 0xDC; p[29] = 0x05;                /* channel 15: 1500 us */
    feed_reply(fc, MSP_RC, p, 32, 100);
    TEST_ASSERT_EQUAL_UINT16(1500, fc.state().rc_lq_us);
    TEST_ASSERT_EQUAL_UINT8(50, lq_from_us(fc.state().rc_lq_us));
}

void test_fc_arming_command_takes_the_poll_slot_and_is_acknowledged()
{
    FcLink fc;
    uint8_t f[64];
    uint16_t cmd_id = 0;
    fc.send_arming(ARM_CMD_HOLD);
    size_t n = fc.poll(f, sizeof(f));
    MspParser m;
    TEST_ASSERT_EQUAL_INT(1, frames_in(f, n, m, &cmd_id));
    TEST_ASSERT_EQUAL_UINT16(MSP_SET_ARMING_DISABLED, cmd_id);
    TEST_ASSERT_EQUAL_UINT16(1, m.size());
    TEST_ASSERT_EQUAL_UINT8(1, m.payload()[0]);
    feed_reply(fc, MSP_SET_ARMING_DISABLED, nullptr, 0, 10);
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_HOLD, fc.arming_acked());
    fc.send_arming(ARM_CMD_RELEASE);
    n = fc.poll(f, sizeof(f));
    MspParser m2;
    TEST_ASSERT_EQUAL_INT(1, frames_in(f, n, m2, &cmd_id));
    TEST_ASSERT_EQUAL_UINT8(0, m2.payload()[0]);
    feed_reply(fc, MSP_SET_ARMING_DISABLED, nullptr, 0, 20, '!');
    TEST_ASSERT_EQUAL_UINT16(1, fc.arming_errors());
    TEST_ASSERT_EQUAL_UINT8(ARM_CMD_HOLD, fc.arming_acked());   /* a refused release is not acknowledged */
    n = fc.poll(f, sizeof(f));
    MspParser m3;
    TEST_ASSERT_EQUAL_INT(1, frames_in(f, n, m3, &cmd_id));
    TEST_ASSERT_TRUE(cmd_id != MSP_SET_ARMING_DISABLED);       /* the poll carries on */
}

/* PWR-02, FC-05: the 4IN1 board reads 1S only if told, and a full 1S Li-ion cell is 4.20 V */
void test_betaflight_cli_forces_one_cell_and_the_4_30_v_full_cell()
{
    TEST_ASSERT_EQUAL_INT(1, cli_value("force_battery_cell_count"));
    TEST_ASSERT_EQUAL_INT(430, cli_value("vbat_max_cell_voltage"));
}

/* Up off the floor before the ramp could lift it (under the 0.15 in-air minimum): a hand, not a take-off. */
void test_lifted_by_hand_in_the_take_off_aborts()
{
    Companion c(bench_cfg());
    const pursuit_cmd_t k = cmd(FLY, 0, 0, 0, 1.0f);
    CompanionOutput o = arm_edge(c, k);
    for (int i = 0; i < 59; ++i) o = c.step(in_with(true, k, 0.0f, false), DT);    /* 1 s idle, the ramp at 0.10 */
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
    TEST_ASSERT_TRUE(o.throttle > 0.0f && o.throttle < 0.15f);
    o = c.step(in_with(true, k, 0.3f), DT);                 /* 30 cm up */
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, o.mode);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_TAKEOFF_ABORTED, o.reason);
    Companion d(bench_cfg());                                /* the pre-roll: the same */
    arm_edge(d, k);
    for (int i = 0; i < 10; ++i) d.step(in_with(true, k, 0.0f, false), DT);
    o = d.step(in_with(true, k, 0.3f), DT);
    TEST_ASSERT_TRUE(o.mode == COMP_BLIND_LAND || o.mode == COMP_GROUNDED);   /* nothing to ramp down from */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_TAKEOFF_ABORTED, o.reason);
}

/* An early hand-over (a low ramp) leaves a negative feed-forward; the hold's 0.15 in-air minimum still holds. */
void test_hold_never_flies_under_the_in_air_minimum()
{
    Companion c(bench_cfg());
    const pursuit_cmd_t k = cmd(FLY, 0, 0, 0, 0.3f);
    CompanionOutput o = arm_edge(c, k);
    for (int i = 0; i < 200 && o.throttle < 0.15f; ++i) o = c.step(in_with(true, k, 0.0f, false), DT);
    TEST_ASSERT_TRUE(o.throttle >= 0.15f && o.throttle < 0.17f);   /* the ramp just over 0.15 */
    o = c.step(in_with(true, k, 0.12f), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    for (int i = 0; i < 100; ++i) {                          /* well above its setpoint: the hold wants less */
        o = c.step(in_with(true, cmd(PURSUIT_FLAG_ALT_HOLD, 0, 0, 0, 0.3f), 0.9f), DT);   /* released: DESCEND */
        TEST_ASSERT_TRUE(o.throttle >= 0.15f - 1e-6f);
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
}

int main()
{
    UNITY_BEGIN();
    RUN_TEST(test_idle_streams_neutral_with_throttle_low);
    RUN_TEST(test_stick_signs_follow_the_link_protocol);
    RUN_TEST(test_follow_envelope_clamps_angle_and_yaw);
    RUN_TEST(test_climb_command_raises_throttle_above_hover);
    RUN_TEST(test_set_raw_rc_frame_is_byte_exact);
    RUN_TEST(test_v2_rangefinder_frame_parses_after_garbage);
    RUN_TEST(test_v2_frame_with_bad_crc_is_dropped);
    RUN_TEST(test_v1_attitude_reply_parses);
    RUN_TEST(test_link_loss_never_replays_the_last_command);
    RUN_TEST(test_alt_hold_without_height_and_a_silent_fc_hands_back_to_the_pilot);
    RUN_TEST(test_range_beyond_tilt_limit_is_not_a_height);
    RUN_TEST(test_unarm_lands_then_grounds_and_needs_a_rearm_cycle);
    RUN_TEST(test_grounded_rearm_cycle_takes_off_by_the_ramp);
    RUN_TEST(test_link_returning_after_handback_does_not_resume_by_itself);
    RUN_TEST(test_vision_failsafe_levels_and_holds);
    RUN_TEST(test_policy_table);
    RUN_TEST(test_short_dropout_holds_then_resumes_follow);
    RUN_TEST(test_long_loss_lands_and_ignores_the_link_coming_back);
    RUN_TEST(test_loss_without_height_lands_blind_while_the_fc_answers);
    RUN_TEST(test_loss_near_the_floor_lands_at_once);
    RUN_TEST(test_takeoff_from_the_floor_ramps_then_hands_to_alt_hold);
    RUN_TEST(test_takeoff_without_a_height_aborts_and_ramps_down);
    RUN_TEST(test_tipped_over_on_the_floor_never_spins_up);
    RUN_TEST(test_landing_goes_blind_near_the_floor_and_finishes);
    RUN_TEST(test_range_lost_high_up_sinks_then_lands_blind);
    RUN_TEST(test_rearm_after_a_floor_landing_takes_off_again);
    RUN_TEST(test_laptop_locked_packet_becomes_these_sticks);
    RUN_TEST(test_laptop_failsafe_packet_holds_level);
    RUN_TEST(test_laptop_disarmed_packet_lands_not_cuts);
    RUN_TEST(test_laptop_extreme_packet_is_clamped_to_the_envelope);
    RUN_TEST(test_kf_cuts_range_noise_at_least_in_half);
    RUN_TEST(test_kf_ignores_a_spike);
    RUN_TEST(test_kf_accepts_a_table_edge_without_a_jump_in_climb_rate);
    RUN_TEST(test_kf_tracks_a_climb_using_the_accelerometer);
    RUN_TEST(test_accel_up_is_zero_when_level_and_still);
    RUN_TEST(test_flow_rotation_alone_is_not_velocity);
    RUN_TEST(test_flow_translation_is_rate_times_height);
    RUN_TEST(test_flow_refuses_without_calibration_or_quality);
    RUN_TEST(test_flow_scale_calibration_recovers_the_scale);
    RUN_TEST(test_hold_leans_against_drift);
    RUN_TEST(test_reboot_in_the_air_stays_silent);
    RUN_TEST(test_reboot_needs_the_pilots_arm_edge_on_the_floor);
    RUN_TEST(test_reboot_on_the_floor_never_takes_off_by_itself);
    RUN_TEST(test_low_battery_caps_throttle_then_lands);
    RUN_TEST(test_raw_throttle_is_refused_in_flight);
    RUN_TEST(test_fc_poll_is_one_command_per_tick);
    RUN_TEST(test_fc_multiple_reply_is_split_into_its_commands);
    RUN_TEST(test_fc_falls_back_to_single_polls_when_multiple_is_refused);
    RUN_TEST(test_fc_reply_rate_is_measured_not_constant);
    RUN_TEST(test_status_override_bit_found_through_boxids);
    RUN_TEST(test_no_throttle_until_fc_armed_with_override_and_answering);
    RUN_TEST(test_losing_fc_control_in_the_air_latches_handback);
    RUN_TEST(test_acc_scale_is_learned_from_raw_counts);
    RUN_TEST(test_acc_scale_refuses_motion_arming_and_an_uncalibrated_sensor);
    RUN_TEST(test_height_filter_through_step_with_a_noisy_sensor);
    RUN_TEST(test_misscaled_accelerometer_falls_back_to_the_raw_range);
    RUN_TEST(test_kf_reseat_never_carries_a_wild_climb_rate);
    RUN_TEST(test_kf_takes_a_range_sample_once);
    RUN_TEST(test_flow_two_packets_in_one_tick_are_summed_over_real_time);
    RUN_TEST(test_flow_calibration_works_whatever_the_signs_and_axes);
    RUN_TEST(test_descent_lands_when_the_floor_reads_above_land_height);
    RUN_TEST(test_vision_failsafe_lands_after_10_s_with_flow_3_s_without);
    RUN_TEST(test_range_returning_during_the_sink_resumes_a_landing);
    RUN_TEST(test_altitude_ceiling_is_1_m);
    RUN_TEST(test_takeoff_after_an_in_air_handback_once_the_fc_was_disarmed);
    RUN_TEST(test_seq_gate_accepts_a_restarted_laptop_after_1_s);
    RUN_TEST(test_valid_range_under_10_cm_takes_off_by_the_ramp);
    RUN_TEST(test_takeoff_handover_has_no_throttle_step_and_tracks_hover);
    RUN_TEST(test_takeoff_surplus_bleeds_out_and_is_not_held_as_hover);
    RUN_TEST(test_takeoff_surplus_stays_while_below_the_setpoint);
    RUN_TEST(test_no_takeoff_until_the_accelerometer_scale_is_learned);
    RUN_TEST(test_unlatched_floor_arm_is_refused_without_the_accelerometer_scale);
    RUN_TEST(test_range_loss_sink_is_below_what_the_hold_flew_on);
    RUN_TEST(test_reseat_on_a_table_does_not_swing_the_throttle);
    RUN_TEST(test_throttle_us_matches_betaflight_min_check);
    RUN_TEST(test_loop_deadline_restarts_after_a_stall);
    RUN_TEST(test_telemetry_tells_handback_from_hold);
    RUN_TEST(test_betaflight_default_rates_would_shrink_the_angle);
    RUN_TEST(test_betaflight_cli_makes_the_stick_map_linear);
    RUN_TEST(test_betaflight_cli_turns_the_board_and_the_motor_order);
    RUN_TEST(test_hold_stops_leaning_when_flow_stops_arriving);
    RUN_TEST(test_link_loss_during_an_operator_landing_never_climbs);
    RUN_TEST(test_refused_boxids_gives_up_and_status_is_still_polled);
    RUN_TEST(test_stale_attitude_is_no_height_and_no_takeoff);
    RUN_TEST(test_range_sample_never_offers_a_negative_distance);
    RUN_TEST(test_lock_on_the_floor_never_takes_off);
    RUN_TEST(test_laptop_keys_never_take_off);
    RUN_TEST(test_override_switched_on_after_arming_never_takes_off);
    RUN_TEST(test_refused_arm_disarms_on_the_floor_and_never_takes_off_later);
    RUN_TEST(test_gestures_and_failsafe_refuse_the_arm_edge);
    RUN_TEST(test_takeoff_only_with_the_onboard_source_in_control);
    RUN_TEST(test_takeoff_waits_at_idle_until_the_access_point_is_down);
    RUN_TEST(test_takeoff_refused_below_3_60_v_disarmed);
    RUN_TEST(test_no_takeoff_on_an_unmeasured_hover_seed);
    RUN_TEST(test_interlock_holds_arming_until_everything_checks_out);
    RUN_TEST(test_takeoff_refused_with_a_return_inside_1_2_m);
    RUN_TEST(test_the_4x4_front_releases_arming_in_the_dark_and_holds_it_in_bright_light);
    RUN_TEST(test_frozen_range_is_lost_at_once);
    RUN_TEST(test_reseat_followed_by_the_range_is_a_real_surface);
    RUN_TEST(test_reseat_the_range_does_not_follow_loses_the_range);
    RUN_TEST(test_reseat_never_commands_a_climb);
    RUN_TEST(test_ceiling_over_a_table_stays_1_m_above_the_takeoff_floor);
    RUN_TEST(test_one_missing_range_sample_rides_the_filter);
    RUN_TEST(test_range_sample_is_moved_to_now_on_the_climb_rate);
    RUN_TEST(test_link_loss_hold_with_a_bad_range_frame_lands_never_hands_back);
    RUN_TEST(test_old_camera_frame_is_a_hold_then_a_landing);
    RUN_TEST(test_frozen_frame_counter_is_a_hold);
    RUN_TEST(test_land_gesture_lands_and_stops_the_props);
    RUN_TEST(test_hold_gesture_holds_with_no_landing_timer);
    RUN_TEST(test_gesture_flags_from_the_laptop_are_ignored);
    RUN_TEST(test_ground_disarm_only_on_the_floor_never_in_the_air);
    RUN_TEST(test_ground_disarm_never_in_handback);
    RUN_TEST(test_crash_on_the_floor_disarms_at_once);
    RUN_TEST(test_tumble_in_the_air_cuts_a_bump_does_not);
    RUN_TEST(test_guard_strike_starts_a_landing);
    RUN_TEST(test_profile_change_in_flight_lands);
    RUN_TEST(test_battery_reading_fault_in_flight_lands_after_10_s);
    RUN_TEST(test_battery_cap_stays_latched_until_the_ground);
    RUN_TEST(test_mah_backstop_lands);
    RUN_TEST(test_vision_follow_leans_against_its_own_sideways_slide);
    RUN_TEST(test_hold_leans_against_the_distance_drifted);
    RUN_TEST(test_shield_takes_the_forward_command_away_inside_1_5_m);
    RUN_TEST(test_shield_backs_away_with_the_rear_clear_and_lands_without_it);
    RUN_TEST(test_keep_out_landing_needs_two_front_frames);
    RUN_TEST(test_flow_yaw_at_the_lens_is_not_velocity);
    RUN_TEST(test_shield_limits_the_hold_lean_too);
    RUN_TEST(test_shield_lets_hold_brake_toward_a_wall_behind);
    RUN_TEST(test_blind_front_caps_the_forward_speed_at_0_3_m_s);
    RUN_TEST(test_arming_command_never_holds_an_armed_flight_controller_unless_disarming);
    RUN_TEST(test_wifi_runs_only_while_betaflight_reports_disarmed);
    RUN_TEST(test_udp_drain_reads_an_oversize_datagram_whole_and_the_next_command_still_arrives);
    RUN_TEST(test_range_sample_counts_a_frozen_value_and_skips_quality_zero);
    RUN_TEST(test_link_quality_from_crsf_channel_15);
    RUN_TEST(test_fc_status_ex_reads_profiles_and_arming_flags);
    RUN_TEST(test_fc_analog_reads_volts_amps_and_mah);
    RUN_TEST(test_fc_rc_reads_link_quality_from_channel_15);
    RUN_TEST(test_fc_arming_command_takes_the_poll_slot_and_is_acknowledged);
    RUN_TEST(test_betaflight_cli_forces_one_cell_and_the_4_30_v_full_cell);
    RUN_TEST(test_lifted_by_hand_in_the_take_off_aborts);
    RUN_TEST(test_hold_never_flies_under_the_in_air_minimum);
    return UNITY_END();
}
