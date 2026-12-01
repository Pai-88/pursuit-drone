// Added 2026-11-18.
/* Host tests for the status light (src/companion/status_light.cpp).
 *
 * The one property that matters most: the light never says LOCKED unless the companion is in FOLLOW, acting on a
 * fresh, armed command that carries FLAG_LOCKED and no FAILSAFE. It is checked branch by branch, exhaustively over a
 * grid of inputs, and end to end through the real Companion state machine (stale command, link loss, HOLD,
 * HANDBACK, battery). The renderer is checked for the current budget, wire byte order and that each animation
 * actually animates.
 */
#include <string.h>
#include <unity.h>

#include "companion/companion.h"
#include "companion/status_light.h"

void setUp() {}
void tearDown() {}

static const uint8_t FLY = PURSUIT_FLAG_ARMED | PURSUIT_FLAG_ALT_HOLD;
static const uint8_t FLY_LOCKED = FLY | PURSUIT_FLAG_LOCKED;
static const float DT = 0.02f;

/* A healthy FOLLOW with a fresh LOCKED claim in colour 10, 200, 90. Each test changes one thing. */
static LightInput base()
{
    LightInput in{};
    in.mode = COMP_FOLLOW;
    in.have_cmd = true;
    in.cmd_age_s = 0.03f;
    in.cmd_flags = FLY_LOCKED;
    in.cmd_light = PURSUIT_LIGHT_LOCKED;
    in.rgb[0] = 10;
    in.rgb[1] = 200;
    in.rgb[2] = 90;
    in.fc_alive = true;
    in.fc_armed = true;
    return in;
}

static uint8_t show(const LightInput &in) { return light_for(in).show; }

/* ---------------- LOCKED and its demotions ---------------- */

void test_fresh_follow_locked_shows_the_target_colour()
{
    const LightShow s = light_for(base());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, s.show);
    TEST_ASSERT_EQUAL_UINT8(10, s.r);
    TEST_ASSERT_EQUAL_UINT8(200, s.g);
    TEST_ASSERT_EQUAL_UINT8(90, s.b);
}

void test_locked_without_a_colour_is_default_cyan()
{
    LightInput in = base();
    in.rgb[0] = in.rgb[1] = in.rgb[2] = 0;
    const LightShow s = light_for(in);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, s.show);
    TEST_ASSERT_EQUAL_UINT8(0, s.r);
    TEST_ASSERT_EQUAL_UINT8(255, s.g);
    TEST_ASSERT_EQUAL_UINT8(255, s.b);
}

void test_stale_command_in_follow_is_unsure_not_locked()
{
    LightInput in = base();
    in.cmd_age_s = LIGHT_FRESH_S;               /* exactly at the limit: already stale */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
    in.cmd_age_s = 0.30f;                        /* still inside the 400 ms link timeout, so FOLLOW goes on */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
}

void test_locked_claim_without_the_locked_flag_is_unsure()
{
    LightInput in = base();
    in.cmd_flags = FLY;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
}

void test_locked_claim_with_failsafe_or_without_arm_is_unsure()
{
    LightInput in = base();
    in.cmd_flags = FLY_LOCKED | PURSUIT_FLAG_FAILSAFE;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
    in.cmd_flags = PURSUIT_FLAG_ALT_HOLD | PURSUIT_FLAG_LOCKED;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
}

void test_locked_claim_before_follow_is_searching()
{
    LightInput in = base();
    in.mode = COMP_TAKEOFF;                      /* lifting off: not following anyone yet */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_SEARCHING, show(in));
    in.mode = COMP_IDLE;                         /* on the floor, Betaflight armed, props at idle */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_SEARCHING, show(in));
}

/* ---------------- the other laptop claims ---------------- */

void test_laptop_claims_map_when_the_companion_allows()
{
    LightInput in = base();
    in.cmd_flags = FLY;
    in.cmd_light = PURSUIT_LIGHT_SEARCHING;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_SEARCHING, show(in));
    in.cmd_light = PURSUIT_LIGHT_NONE;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_SEARCHING, show(in));
    in.cmd_light = PURSUIT_LIGHT_UNSURE;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
    in.cmd_light = PURSUIT_LIGHT_PILOT;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_PILOT, show(in));
    in.cmd_light = 0xEE;                         /* a code this firmware does not know: never LOCKED */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, show(in));
}

void test_unsure_is_amber()
{
    LightInput in = base();
    in.cmd_light = PURSUIT_LIGHT_UNSURE;
    const LightShow s = light_for(in);
    TEST_ASSERT_EQUAL_UINT8(255, s.r);
    TEST_ASSERT_TRUE(s.g > 60 && s.g < 160);
    TEST_ASSERT_EQUAL_UINT8(0, s.b);
}

/* ---------------- companion states win ---------------- */

void test_link_lost_is_red_slow_pulse()
{
    LightInput in = base();
    in.cmd_age_s = PURSUIT_LINK_TIMEOUT_MS / 1000.0f;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, show(in));
    in = base();
    in.have_cmd = false;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, show(in));
}

void test_hold_descend_blind_land_are_red_pulse_whatever_the_laptop_says()
{
    const uint8_t modes[] = {COMP_HOLD, COMP_DESCEND, COMP_BLIND_LAND};
    for (uint8_t m : modes) {
        LightInput in = base();                  /* fresh LOCKED claim */
        in.mode = m;
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, show(in));
    }
}

void test_handback_is_solid_red_unless_the_fc_is_known_disarmed()
{
    LightInput in = base();
    in.mode = COMP_HANDBACK;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_HANDBACK, show(in));
    in.fc_alive = false;                         /* silent flight controller: armed or not is unknown */
    in.fc_armed = false;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_HANDBACK, show(in));
    in.fc_alive = true;                          /* answering, but the STATUS says neither (stale): not proof */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_HANDBACK, show(in));
    in.fc_disarmed = true;                       /* answering and known disarmed: the boot latch on the bench */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_GROUND, show(in));
}

void test_battery_is_fast_blink_and_beats_locked_but_not_handback()
{
    LightInput in = base();
    in.batt_cap = true;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_BATTERY, show(in));
    in.batt_cap = false;
    in.batt_land = true;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_BATTERY, show(in));
    in.mode = COMP_DESCEND;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_BATTERY, show(in));
    in.mode = COMP_HANDBACK;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_HANDBACK, show(in));
}

void test_ground_disarmed_is_dim_white_even_without_a_link()
{
    const uint8_t modes[] = {COMP_IDLE, COMP_GROUNDED, COMP_HANDBACK};
    for (uint8_t m : modes) {
        LightInput in = base();
        in.mode = m;
        in.fc_armed = false;
        in.fc_disarmed = true;
        in.have_cmd = false;
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_GROUND, show(in));
    }
}

void test_grounded_with_props_armed_or_fc_silent_is_red_pulse()
{
    LightInput in = base();
    in.mode = COMP_GROUNDED;                     /* landed, Betaflight still armed: motors at idle */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, show(in));
    in = base();
    in.mode = COMP_IDLE;
    in.fc_alive = false;
    in.fc_armed = false;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, show(in));
}

/* Every combination on a grid: LOCKED appears only for FOLLOW + fresh + armed + LOCKED flag + no FAILSAFE +
 * LOCKED claim, with the flight controller alive, no battery flag. */
void test_locked_only_ever_under_the_full_condition()
{
    const float ages[] = {0.0f, 0.1f, 0.149f, 0.15f, 0.3f, 0.399f, 0.4f, 5.0f};
    int locked_seen = 0;
    for (uint8_t mode = COMP_IDLE; mode <= COMP_BLIND_LAND; ++mode)
        for (int have = 0; have < 2; ++have)
            for (float age : ages)
                for (uint16_t flags = 0; flags < 16; ++flags)
                    for (uint8_t light = 0; light < 6; ++light)
                        for (int fc = 0; fc < 4; ++fc)
                            for (int bat = 0; bat < 3; ++bat) {
                                LightInput in = base();
                                in.mode = mode;
                                in.have_cmd = have;
                                in.cmd_age_s = age;
                                in.cmd_flags = (uint8_t)flags;
                                in.cmd_light = light;
                                in.fc_alive = fc & 1;
                                in.fc_armed = (fc & 2) != 0;
                                in.batt_cap = bat == 1;
                                in.batt_land = bat == 2;
                                const bool allowed = mode == COMP_FOLLOW && have && age < LIGHT_FRESH_S &&
                                                     (flags & PURSUIT_FLAG_ARMED) && (flags & PURSUIT_FLAG_LOCKED) &&
                                                     !(flags & PURSUIT_FLAG_FAILSAFE) &&
                                                     light == PURSUIT_LIGHT_LOCKED && in.fc_alive && bat == 0;
                                const uint8_t s = show(in);
                                if (s == PURSUIT_SHOW_LOCKED) locked_seen++;
                                if (!allowed) TEST_ASSERT_NOT_EQUAL(PURSUIT_SHOW_LOCKED, s);
                            }
    TEST_ASSERT_TRUE(locked_seen > 0);           /* and it can be shown at all */
}

/* ---------------- through the real state machine ---------------- */

static pursuit_cmd_t locked_cmd()
{
    pursuit_cmd_t c{};
    c.magic = PURSUIT_CMD_MAGIC;
    c.version = PURSUIT_PROTOCOL_VERSION;
    c.flags = FLY_LOCKED;
    c.alt_sp = 1.0f;
    c.light = PURSUIT_LIGHT_LOCKED;
    c.light_r = 0;
    c.light_g = 200;
    c.light_b = 255;
    return c;
}

/* A clear room for the shield and the interlock (test numbers: nearest return 4 m, guaranteed ranges 3 m and 0.8 m). */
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

static CompanionInput air(bool fresh, const pursuit_cmd_t &c)
{
    CompanionInput in{};
    in.vbat = 3.90f;
    in.vbat_age_s = 0.0f;
    in.tof = clear_view();
    in.new_cmd = fresh;
    in.cmd = c;
    in.range_m = 0.8f;
    in.range_valid = true;
    in.range_new = true;
    in.att_valid = true;
    in.fc_armed = true;
    in.fc_override_on = true;
    in.fc_alive = true;
    in.fc_disarmed_seen = true;
    return in;
}

static CompanionConfig bench_cfg()
{
    CompanionConfig c;
    c.boot_latched = false;
    return c;
}

static uint8_t step_show(Companion &c, const CompanionInput &in)
{
    c.step(in, DT);
    return light_for(light_input(c, in)).show;
}

/* Into the air the only way there is: the pilot's ARM edge on the floor (disarmed, then armed with the override on),
 * the idle second and the ramp to its cap, the hand-over at 0.12 m and the climb to 0.8 m, in FOLLOW under k. */
static void fly_up(Companion &c, const pursuit_cmd_t &k)
{
    CompanionInput in = air(true, k);
    in.range_valid = in.range_new = false;       /* blind on the floor */
    in.fc_armed = false;
    in.fc_disarmed = true;
    c.step(in, DT);
    in.fc_armed = true;
    in.fc_disarmed = false;
    CompanionOutput o = c.step(in, DT);
    float prev = -1.0f;
    for (int i = 0; i < 300 && !(o.throttle > 0.0f && o.throttle == prev); ++i) {
        prev = o.throttle;
        o = c.step(in, DT);
    }
    for (float r = 0.12f; r < 0.8f; r += 0.02f) {
        CompanionInput a = air(true, k);
        a.range_m = r;
        c.step(a, DT);
    }
    for (int i = 0; i < 25; ++i) c.step(air(true, k), DT);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, c.mode());
}

void test_companion_locked_then_stale_then_link_lost()
{
    Companion c(bench_cfg());
    const pursuit_cmd_t k = locked_cmd();
    fly_up(c, k);
    for (int i = 0; i < 10; ++i) TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, step_show(c, air(true, k)));
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, c.mode());
    /* packets stop: within 150 ms it is still LOCKED, by 160 ms it is UNSURE while FOLLOW carries on */
    uint8_t s = 0;
    for (int i = 0; i < 7; ++i) s = step_show(c, air(false, k));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, s);       /* 140 ms */
    s = step_show(c, air(false, k));                         /* 160 ms */
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, c.mode());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_UNSURE, s);
    /* past the 400 ms link timeout the companion holds: red pulse */
    for (int i = 0; i < 15; ++i) s = step_show(c, air(false, k));
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, c.mode());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, s);
    /* packets return: FOLLOW resumes, and so does LOCKED */
    s = step_show(c, air(true, k));
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, c.mode());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, s);
}

void test_companion_vision_failsafe_hold_is_red_pulse()
{
    Companion c(bench_cfg());
    fly_up(c, locked_cmd());
    step_show(c, air(true, locked_cmd()));
    pursuit_cmd_t h = locked_cmd();
    h.flags = FLY | PURSUIT_FLAG_FAILSAFE;       /* what the laptop pump sends on a stall */
    h.light = PURSUIT_LIGHT_UNSURE;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, step_show(c, air(true, h)));
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, c.mode());
}

void test_companion_override_lost_in_air_is_solid_red()
{
    Companion c(bench_cfg());
    fly_up(c, locked_cmd());
    CompanionInput in = air(true, locked_cmd());
    in.fc_override_on = false;                   /* pilot flipped MSP OVERRIDE off */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_HANDBACK, step_show(c, in));
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, c.mode());
}

void test_companion_boot_latch_on_the_bench_is_dim_white()
{
    Companion c;                                 /* boot latched: HANDBACK until proven */
    CompanionInput in{};
    in.fc_alive = true;                          /* Betaflight answering, known disarmed */
    in.fc_disarmed = true;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_GROUND, step_show(c, in));
    TEST_ASSERT_EQUAL_UINT8(COMP_HANDBACK, c.mode());
}

void test_companion_low_battery_blinks_after_the_hold_time()
{
    Companion c(bench_cfg());
    fly_up(c, locked_cmd());
    CompanionInput in = air(true, locked_cmd());
    in.vbat = 3.25f;                             /* under the 3.30 V cap, over the 3.15 V land */
    uint8_t s = step_show(c, in);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, s);   /* one low sample is not a low battery */
    for (int i = 0; i < 110; ++i) s = step_show(c, in);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_BATTERY, s);
}

/* ---------------- renderer ---------------- */

static const uint8_t ALL_SHOWS[] = {PURSUIT_SHOW_OFF,    PURSUIT_SHOW_GROUND, PURSUIT_SHOW_SEARCHING,
                                    PURSUIT_SHOW_LOCKED, PURSUIT_SHOW_UNSURE, PURSUIT_SHOW_PILOT,
                                    PURSUIT_SHOW_ALERT,  PURSUIT_SHOW_BATTERY, PURSUIT_SHOW_HANDBACK};

void test_render_never_exceeds_the_current_budget()
{
    uint8_t grb[3 * LIGHT_MAX_LEDS];
    const uint8_t counts[] = {8, 10, LIGHT_MAX_LEDS};               /* 10 is the strip fitted (200 LEDs/m) */
    for (uint8_t n : counts) {
        for (uint8_t sh : ALL_SHOWS) {
            LightShow s{sh, 255, 255, 255};      /* white is the worst case for every pattern */
            for (uint32_t t = 0; t < 6000; t += 7) {
                const float ma = light_render(s, t, n, grb, LIGHT_BUDGET_MA);
                float sum = 0.0f;
                for (int i = 0; i < 3 * n; ++i) sum += grb[i];
                TEST_ASSERT_TRUE(ma <= LIGHT_BUDGET_MA + 1e-3f);
                TEST_ASSERT_TRUE(sum * LIGHT_MA_PER_CHANNEL / 255.0f <= LIGHT_BUDGET_MA + 1e-3f);
            }
        }
    }
}

void test_render_puts_bytes_in_wire_order_grb()
{
    uint8_t grb[3 * 8];
    const LightShow s{PURSUIT_SHOW_LOCKED, 200, 0, 0};
    light_render(s, 0, 8, grb);
    for (int i = 0; i < 8; ++i) {
        TEST_ASSERT_EQUAL_UINT8(0, grb[3 * i + 0]);   /* G */
        TEST_ASSERT_TRUE(grb[3 * i + 1] > 0);         /* R */
        TEST_ASSERT_EQUAL_UINT8(0, grb[3 * i + 2]);   /* B */
    }
}

static void range_over(uint8_t sh, uint32_t span, int &lo, int &hi)
{
    uint8_t grb[3 * 8];
    lo = 1 << 30;
    hi = -1;
    const LightShow s{sh, 255, 255, 255};
    for (uint32_t t = 0; t < span; t += 10) {
        light_render(s, t, 8, grb);
        int sum = 0;
        for (int i = 0; i < 24; ++i) sum += grb[i];
        lo = sum < lo ? sum : lo;
        hi = sum > hi ? sum : hi;
    }
}

void test_animations_animate_and_steady_ones_do_not()
{
    int lo, hi;
    range_over(PURSUIT_SHOW_SEARCHING, 3000, lo, hi);
    TEST_ASSERT_TRUE(lo > 0 && hi > 3 * lo);      /* breathes, never fully dark */
    range_over(PURSUIT_SHOW_ALERT, 2000, lo, hi);
    TEST_ASSERT_TRUE(hi > 3 * lo);
    range_over(PURSUIT_SHOW_BATTERY, 1000, lo, hi);
    TEST_ASSERT_EQUAL_INT(0, lo);                 /* blinks fully off */
    TEST_ASSERT_TRUE(hi > 0);
    range_over(PURSUIT_SHOW_LOCKED, 3000, lo, hi);
    TEST_ASSERT_EQUAL_INT(lo, hi);
    range_over(PURSUIT_SHOW_GROUND, 3000, lo, hi);
    TEST_ASSERT_EQUAL_INT(lo, hi);
    TEST_ASSERT_TRUE(lo > 0);
    range_over(PURSUIT_SHOW_OFF, 1000, lo, hi);
    TEST_ASSERT_EQUAL_INT(0, hi);
}

void test_ground_is_dimmer_than_searching_peak_and_pilot_is_dashed()
{
    int glo, ghi, slo, shi;
    range_over(PURSUIT_SHOW_GROUND, 100, glo, ghi);
    range_over(PURSUIT_SHOW_SEARCHING, 3000, slo, shi);
    TEST_ASSERT_TRUE(ghi * 3 < shi);
    uint8_t grb[3 * 8];
    light_render(LightShow{PURSUIT_SHOW_PILOT, 255, 255, 255}, 0, 8, grb);
    for (int i = 0; i < 8; ++i) {
        const int sum = grb[3 * i] + grb[3 * i + 1] + grb[3 * i + 2];
        if (i % 2) TEST_ASSERT_EQUAL_INT(0, sum);
        else TEST_ASSERT_TRUE(sum > 0);
    }
}

/* A range sensor that stops streaming (the front, required, or a fitted rear): red slow pulse, whatever the claim. */
void test_blind_range_sensor_is_red_pulse()
{
    LightInput in = base();
    in.tof_blind = true;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, show(in));
    in.mode = COMP_IDLE;                         /* on the ground, known disarmed: the ground light (nothing can spin) */
    in.fc_armed = false;
    in.fc_disarmed = true;
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_GROUND, show(in));
}

void test_companion_front_sensor_going_blind_in_flight_is_red_pulse()
{
    Companion c(bench_cfg());
    fly_up(c, locked_cmd());
    CompanionInput in = air(true, locked_cmd());
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, step_show(c, in));
    in.tof.front.state = SECTOR_BLIND;           /* no new frame for 80 ms, or a bus fault */
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_ALERT, step_show(c, in));
    TEST_ASSERT_TRUE(c.tof_blind());
}

int main(int, char **)
{
    UNITY_BEGIN();
    RUN_TEST(test_fresh_follow_locked_shows_the_target_colour);
    RUN_TEST(test_locked_without_a_colour_is_default_cyan);
    RUN_TEST(test_stale_command_in_follow_is_unsure_not_locked);
    RUN_TEST(test_locked_claim_without_the_locked_flag_is_unsure);
    RUN_TEST(test_locked_claim_with_failsafe_or_without_arm_is_unsure);
    RUN_TEST(test_locked_claim_before_follow_is_searching);
    RUN_TEST(test_laptop_claims_map_when_the_companion_allows);
    RUN_TEST(test_unsure_is_amber);
    RUN_TEST(test_link_lost_is_red_slow_pulse);
    RUN_TEST(test_hold_descend_blind_land_are_red_pulse_whatever_the_laptop_says);
    RUN_TEST(test_handback_is_solid_red_unless_the_fc_is_known_disarmed);
    RUN_TEST(test_battery_is_fast_blink_and_beats_locked_but_not_handback);
    RUN_TEST(test_ground_disarmed_is_dim_white_even_without_a_link);
    RUN_TEST(test_grounded_with_props_armed_or_fc_silent_is_red_pulse);
    RUN_TEST(test_locked_only_ever_under_the_full_condition);
    RUN_TEST(test_companion_locked_then_stale_then_link_lost);
    RUN_TEST(test_companion_vision_failsafe_hold_is_red_pulse);
    RUN_TEST(test_companion_override_lost_in_air_is_solid_red);
    RUN_TEST(test_companion_boot_latch_on_the_bench_is_dim_white);
    RUN_TEST(test_companion_low_battery_blinks_after_the_hold_time);
    RUN_TEST(test_render_never_exceeds_the_current_budget);
    RUN_TEST(test_render_puts_bytes_in_wire_order_grb);
    RUN_TEST(test_animations_animate_and_steady_ones_do_not);
    RUN_TEST(test_ground_is_dimmer_than_searching_peak_and_pilot_is_dashed);
    RUN_TEST(test_blind_range_sensor_is_red_pulse);
    RUN_TEST(test_companion_front_sensor_going_blind_in_flight_is_red_pulse);
    return UNITY_END();
}
