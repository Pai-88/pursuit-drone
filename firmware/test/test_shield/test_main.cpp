/* Host tests for the shield (src/companion/shield.cpp): the speed-and-separation limit on every tilt command.
 *
 * Each rule in shield.h has a test here that fails with the rule taken out: v_max(d) and the stop distance it inverts,
 * the 1.5 m keep-out (and that it wins over braking a backward drift), backing away under 1.2 m only with a rear that
 * has room, the brake toward a wall behind (rule 2a), hold-and-land otherwise, the blind and absent sectors, the sideways cap, never braking on a guessed speed,
 * the 12 deg clamp, and the drag-model bound that stands in for flow. The numbers are the shield's est defaults.
 */
#include <initializer_list>
#include <math.h>
#include <unity.h>

#include "companion/shield.h"

void setUp() {}
void tearDown() {}

static const ShieldConfig C;

static SectorView sector(uint8_t state, float d = 1e9f, float guard = 3.0f)
{
    SectorView s;
    s.state = state;
    s.d_m = d;
    s.guard_m = guard;
    return s;
}

/* Front and rear both streaming, nothing within 4 m. */
static ShieldView open_room()
{
    ShieldView v;
    v.front = sector(SECTOR_STREAMING, 4.0f, 3.0f);
    v.rear = sector(SECTOR_STREAMING, 4.0f, 0.8f);
    return v;
}

static VelBounds measured(float vx, float vy)
{
    VelBounds b;
    b.vx_lo = b.vx_hi = vx;
    b.vy_lo = b.vy_hi = vy;
    b.measured = true;
    return b;
}

static ShieldOut apply(const ShieldView &v, const VelBounds &b, float roll, float pitch)
{
    ShieldIn in;
    in.view = v;
    in.v = b;
    in.roll_deg = roll;
    in.pitch_deg = pitch;
    return shield_apply(C, in);
}

/* ---- v_max and the stop distance ---- */

void test_vmax_is_the_speed_it_can_stop_from()
{
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 1.556f, shield_vmax(C, 1.5f));    /* calc: 2 (-0.35 + sqrt(0.1225 + 1.15)) */
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 1.963f, shield_vmax(C, 2.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.005f, 2.630f, shield_vmax(C, 3.0f));
    TEST_ASSERT_EQUAL_FLOAT(0.0f, shield_vmax(C, 0.35f));              /* at the margin: nothing */
    TEST_ASSERT_EQUAL_FLOAT(0.0f, shield_vmax(C, 0.1f));
    for (float d = 0.4f; d < 5.0f; d += 0.1f)                           /* the stop from v_max(d) is d */
        TEST_ASSERT_FLOAT_WITHIN(1e-3f, d, shield_stop_distance(C, shield_vmax(C, d)));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.4375f, shield_stop_distance(C, 1.5f));   /* the design speed: under 1.5 m */
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.5875f, shield_stop_distance(C, 0.5f));   /* backing away */
}

void test_approach_speed_is_governed_toward_a_return()
{
    /* 2 m ahead: v_max 1.96 m/s. At 2.2 m/s toward it the lean drops under the 4.5 deg that would hold 2.2 m/s even at
     * the lowest drag, so it slows; at 3.0 m/s the governor brakes outright (a nose-up) */
    ShieldView v = open_room();
    v.front.d_m = 2.0f;
    ShieldOut o = apply(v, measured(2.2f, 0.0f), 0.0f, 6.0f);
    TEST_ASSERT_TRUE(o.pitch_deg < atanf(0.35f * 2.2f / 9.80665f) * 57.29578f);
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_SPEED_CAP);
    o = apply(v, measured(3.0f, 0.0f), 0.0f, 6.0f);
    TEST_ASSERT_TRUE(o.pitch_deg < 0.0f);
    /* at rest 2 m from it: 6 deg forward is allowed (it would settle well under v_max) */
    o = apply(v, measured(0.0f, 0.0f), 0.0f, 6.0f);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 6.0f, o.pitch_deg);
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, shield_vmax(C, 2.0f), o.v_front);
}

/* On the v_max(d) curve, closing on a measured return (a real object, taken as standing still): holding v_max as d
 * shrinks takes the deceleration a v / (v + a T) (calc, from v T + v^2 / (2 a) = d - C), and the governor now asks for
 * it, so at v = v_max the lean is nose up. Before, the bound there was the drag lean, nose down, and the brake reached
 * 2 m/s^2 only once the speed ran about 1.1 m/s over v_max (10 deg per m/s): the SIL's 12 deg charge stopped 0.091 m
 * from the wall against the 0.35 m kept (s14_charge_go, 29 Nov). A no-return counted at the guaranteed range is not an
 * object that comes closer: toward it the bound is the old one. */
void test_braking_toward_a_measured_return_follows_the_vmax_curve()
{
    const float g = 9.80665f, deg = 57.29578f;
    const float d = 1.6f, v = shield_vmax(C, d);
    ShieldView view = open_room();
    view.front.d_m = d;
    view.front.measured = true;
    ShieldOut o = apply(view, measured(v, 0.0f), 0.0f, 12.0f);
    const float a_req = v * C.a_ms2 / (v + C.a_ms2 * C.T_s);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 1.404f, a_req);                              /* calc */
    TEST_ASSERT_FLOAT_WITHIN(0.05f, atanf((C.drag_min_per_s * v - a_req) / g) * deg, o.pitch_deg);
    TEST_ASSERT_TRUE(o.pitch_deg < -4.0f);                                       /* nose up on the curve */
    view.front.measured = false;                                                 /* a no-return at 1.6 m */
    o = apply(view, measured(v, 0.0f), 0.0f, 12.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.05f, atanf(C.drag_min_per_s * v / g) * deg, o.pitch_deg);
    view.front.measured = true;                                                  /* not closing: no feed-forward */
    o = apply(view, measured(-0.2f, 0.0f), 0.0f, 3.0f);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.pitch_deg);
}

/* ---- keep-out, backing away, hold and land ---- */

void test_no_forward_command_inside_the_keep_out()
{
    ShieldView v = open_room();
    v.front.d_m = 1.45f;                                    /* the person, 1.45 m ahead */
    const ShieldOut o = apply(v, measured(0.0f, 0.0f), 0.0f, 5.0f);
    TEST_ASSERT_TRUE(o.pitch_deg <= 0.0f);
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_KEEPOUT);
    TEST_ASSERT_FALSE(o.hold_land);                          /* over 1.2 m: no landing */
    v.front.d_m = 1.55f;                                    /* just outside: forward allowed again */
    TEST_ASSERT_TRUE(apply(v, measured(0.0f, 0.0f), 0.0f, 5.0f).pitch_deg > 0.0f);
}

void test_keep_out_wins_over_braking_a_backward_drift()
{
    /* drifting backward at 0.8 m/s with the rear 0.6 m away (v_max 0.52 m/s there): the governor wants a forward lean
     * to brake it, toward a return 1.4 m ahead. The rear return is not a measured one (rule 2a needs that): the
     * keep-out wins, no forward command. */
    ShieldView v = open_room();
    v.front.d_m = 1.4f;
    v.rear.d_m = 0.6f;
    const ShieldOut o = apply(v, measured(-0.8f, 0.0f), 0.0f, 0.0f);
    TEST_ASSERT_TRUE(o.pitch_deg <= 0.0f);
    v.front.d_m = 4.0f;                                      /* nothing ahead: the brake is a forward lean */
    TEST_ASSERT_TRUE(apply(v, measured(-0.8f, 0.0f), 0.0f, 0.0f).pitch_deg > 0.5f);
}

void test_backs_away_under_1_2_m_only_with_room_behind()
{
    ShieldView v = open_room();
    v.front.d_m = 1.1f;
    ShieldOut o = apply(v, measured(0.0f, 0.0f), 0.0f, 0.0f);
    TEST_ASSERT_TRUE(o.pitch_deg < 0.0f);                    /* nose up: backing */
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_BACKING);
    TEST_ASSERT_FALSE(o.hold_land);
    o = apply(v, measured(-0.5f, 0.0f), 0.0f, 0.0f);         /* already backing at 0.5 m/s: holds that speed */
    TEST_ASSERT_TRUE(fabsf(o.pitch_deg) < 2.0f);
    /* rear closer than the stop from 0.5 m/s, blind, or not fitted: hold and land */
    const SectorView rears[3] = {sector(SECTOR_STREAMING, 0.55f, 0.8f), sector(SECTOR_BLIND), sector(SECTOR_ABSENT)};
    for (const SectorView &r : rears) {
        v.rear = r;
        o = apply(v, measured(0.0f, 0.0f), 0.0f, 0.0f);
        TEST_ASSERT_TRUE(o.hold_land);
        TEST_ASSERT_FALSE(o.bits & PURSUIT_SHIELD_BACKING);
        TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_HOLD_LAND);
        TEST_ASSERT_TRUE(o.pitch_deg <= 0.0f);
    }
}

/* The rear is clear at 0.80 m, the number the vision's reverse gate uses (PURSUIT_REAR_CLEAR_MM), and never under the
 * stop from the backing speed, whatever that is set to. */
void test_the_rear_is_clear_at_the_link_constant_and_never_under_the_stop()
{
    TEST_ASSERT_EQUAL_UINT32(800, PURSUIT_REAR_CLEAR_MM);
    const float stop = shield_stop_distance(C, C.backoff_speed_ms);
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.5875f, stop);
    TEST_ASSERT_TRUE(PURSUIT_REAR_CLEAR_MM * 0.001f >= stop);
    TEST_ASSERT_TRUE(shield_rear_clear(C, sector(SECTOR_STREAMING, 0.8f, 0.8f)));
    TEST_ASSERT_TRUE(shield_rear_clear(C, sector(SECTOR_STREAMING, 800 * 0.001f, 0.8f)));
    TEST_ASSERT_FALSE(shield_rear_clear(C, sector(SECTOR_STREAMING, 0.799f, 0.8f)));
    TEST_ASSERT_FALSE(shield_rear_clear(C, sector(SECTOR_STREAMING, 0.6f, 0.8f)));
    TEST_ASSERT_FALSE(shield_rear_clear(C, sector(SECTOR_BLIND, 0.8f, 0.8f)));
    TEST_ASSERT_FALSE(shield_rear_clear(C, sector(SECTOR_ABSENT, 0.8f, 0.8f)));
    SectorView u = sector(SECTOR_STREAMING, 0.8f, 0.8f);     /* a status not trusted: the vision says not clear */
    u.untrusted = true;
    TEST_ASSERT_FALSE(shield_rear_clear(C, u));
    ShieldConfig fast;                                       /* a faster backing speed moves the stop past 0.80 m */
    fast.backoff_speed_ms = 1.0f;
    TEST_ASSERT_TRUE(shield_stop_distance(fast, 1.0f) > 0.9f);
    TEST_ASSERT_FALSE(shield_rear_clear(fast, sector(SECTOR_STREAMING, 0.85f, 0.8f)));
    TEST_ASSERT_TRUE(shield_rear_clear(fast, sector(SECTOR_STREAMING, 1.0f, 0.8f)));
}

/* ---- backing toward a wall with someone inside the keep-out (shield.h rule 2a; s13, 30 Nov) ---- */

/* A measured return behind (a wall the sensor sees): what TofProcessor gives for anything inside 0.80 m. */
static SectorView wall_behind(float d)
{
    SectorView s = sector(SECTOR_STREAMING, d, 0.8f);
    s.measured = true;
    return s;
}

static ShieldView keepout_wall(float front, float rear)
{
    ShieldView v = open_room();
    v.front.d_m = front;
    v.front.measured = true;
    v.rear = wall_behind(rear);
    return v;
}

static float stop_bound(float s_back)
{
    return atanf((s_back - C.brake_floor_ms) / (C.brake_T_s * 9.80665f)) * 57.29578f;
}

void test_brakes_a_backward_motion_toward_a_wall_inside_the_keep_out()
{
    /* the recorded draw: backing at 0.77 m/s, the wall 0.71 m behind the sensor, the person counted at 1.42 m */
    const ShieldOut o = apply(keepout_wall(1.42f, 0.71f), measured(-0.77f, 0.0f), 0.0f, 0.0f);
    TEST_ASSERT_TRUE(o.pitch_deg > 2.0f);                    /* a forward lean: without the rule it coasts in */
    TEST_ASSERT_TRUE(o.pitch_deg <= stop_bound(0.77f) + 1e-3f);
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_KEEPOUT);
    /* a +12 deg command gets the same lean, no more: what the rear distance needs, not what was asked */
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, o.pitch_deg, apply(keepout_wall(1.42f, 0.71f), measured(-0.77f, 0.0f), 0.0f, 12.0f).pitch_deg);
    /* never more than the brake the same rear gets with nothing ahead */
    ShieldView clear = keepout_wall(4.0f, 0.71f);
    TEST_ASSERT_TRUE(o.pitch_deg <= apply(clear, measured(-0.77f, 0.0f), 0.0f, 0.0f).pitch_deg + 1e-4f);
}

void test_the_keep_out_brake_ends_with_the_backward_speed()
{
    TEST_ASSERT_TRUE(apply(keepout_wall(1.3f, 0.45f), measured(-0.5f, 0.0f), 0.0f, 12.0f).pitch_deg > 2.0f);
    float prev = 100.0f;
    for (float v = -1.2f; v <= 0.5f; v += 0.01f) {
        const float p = apply(keepout_wall(1.3f, 0.36f), measured(v, 0.0f), 0.0f, 12.0f).pitch_deg;
        if (-v <= C.brake_floor_ms) TEST_ASSERT_TRUE(p <= 0.0f);
        else TEST_ASSERT_TRUE(p <= stop_bound(-v) + 1e-3f);
        if (v < 0.0f) TEST_ASSERT_TRUE(p <= prev + 1e-4f);   /* less speed, less lean */
        prev = p;
    }
    /* far enough from the wall for the speed: no forward lean */
    TEST_ASSERT_TRUE(apply(keepout_wall(1.3f, 0.79f), measured(-0.2f, 0.0f), 0.0f, 12.0f).pitch_deg <= 0.0f);
}

void test_the_keep_out_brake_fails_closed()
{
    const VelBounds b = measured(-0.7f, 0.0f);
    TEST_ASSERT_TRUE(apply(keepout_wall(1.3f, 0.5f), b, 0.0f, 12.0f).pitch_deg > 2.0f);
    VelBounds guess = b;                                     /* no flow: a bound, never braked on */
    guess.measured = false;
    TEST_ASSERT_TRUE(apply(keepout_wall(1.3f, 0.5f), guess, 0.0f, 12.0f).pitch_deg <= 0.0f);
    ShieldView v = keepout_wall(1.3f, 0.5f);
    v.rear.untrusted = true;                                 /* a status not trusted */
    TEST_ASSERT_TRUE(apply(v, b, 0.0f, 12.0f).pitch_deg <= 0.0f);
    v.rear = sector(SECTOR_STREAMING, 0.5f, 0.8f);           /* not a measured return */
    TEST_ASSERT_TRUE(apply(v, b, 0.0f, 12.0f).pitch_deg <= 0.0f);
    v.rear = sector(SECTOR_BLIND);
    TEST_ASSERT_TRUE(apply(v, b, 0.0f, 12.0f).pitch_deg <= 0.0f);
    v.rear = sector(SECTOR_ABSENT);
    TEST_ASSERT_TRUE(apply(v, b, 0.0f, 12.0f).pitch_deg <= 0.0f);
    v = keepout_wall(1.3f, 0.5f);                            /* a wall behind is no reason to lean toward a person */
    TEST_ASSERT_TRUE(apply(v, measured(0.0f, 0.0f), 0.0f, 12.0f).pitch_deg <= 0.0f);
    TEST_ASSERT_TRUE(apply(v, measured(0.4f, 0.0f), 0.0f, 12.0f).pitch_deg <= 0.0f);
}

/* The s13 case closed over a point-mass plant: the person walks at the aircraft at 1.6 m/s, the follow asks -12 deg
 * while the rear is clear and 0 after (the vision's reverse gate), a 66 ms rear sensor 35 ms old and capped at 0.80 m,
 * flow 50 ms old and 10 % low or high, 60 ms of dead time and 80 ms of attitude lag, drag 0.35 to 1.0 per s (est). */
static void backing_run(float start, float drag, float fe, float *gap, float *vfwd)
{
    const float dt = 0.005f;
    static float vh[2000], xh[2000], uh[2000];
    float x = start, v = 0.0f, th = 0.0f, u = 0.0f, person = 3.0f + start, tf = 0.0f;
    *gap = 9.0f;
    *vfwd = -9.0f;
    SectorView rear = sector(SECTOR_STREAMING, 0.8f, 0.8f);
    for (int i = 0; i < 1000; ++i) {                         /* 5 s */
        person -= 1.6f * dt;
        if (person < 0.3f) person = 0.3f;
        vh[i] = v;
        xh[i] = x;
        if (i * dt >= tf) {
            tf += 0.066f;
            const float d = xh[i >= 7 ? i - 7 : 0];
            rear.measured = d > 0.0f && d <= 0.8f;
            rear.d_m = rear.measured ? d : 0.8f;
        }
        if (i % 4 == 0) {
            ShieldIn in;
            in.view.rear = rear;
            in.view.front = sector(SECTOR_STREAMING, 1.8f, 1.8f);
            if (person - x < 1.8f) {
                in.view.front.d_m = fmaxf(person - x, 0.02f);
                in.view.front.measured = true;
            }
            const float vm = vh[i >= 10 ? i - 10 : 0] * (1.0f + fe);
            in.v = measured(vm, 0.0f);
            in.pitch_deg = shield_rear_clear(C, rear) ? -12.0f : 0.0f;
            u = shield_apply(C, in).pitch_deg;
        }
        uh[i] = u;
        th += dt / 0.08f * (uh[i >= 12 ? i - 12 : 0] - th);
        v += dt * (9.80665f * tanf(th / 57.29578f) - drag * v);
        x += dt * v;
        if (x < *gap) *gap = x;
        if (person - x < 1.5f && v > *vfwd) *vfwd = v;
    }
}

void test_backing_from_a_person_stops_short_of_a_wall_behind()
{
    for (float start = 1.0f; start < 2.6f; start += 0.25f)
        for (float drag : {0.35f, 0.6f, 1.0f})
            for (float fe : {-0.1f, 0.0f, 0.1f}) {
                float gap, vfwd;
                backing_run(start, drag, fe, &gap, &vfwd);
                TEST_ASSERT_TRUE_MESSAGE(gap > 0.15f, "ran at the wall");
                TEST_ASSERT_TRUE_MESSAGE(vfwd < 0.03f, "moved toward the person");
            }
}

/* Random states, the rules as bounds: inside the keep-out a forward lean only with flow, a measured and trusted rear
 * return and a backward speed over the floor, and never over the bound that is 0 there. */
void test_random_states_keep_the_forward_bound()
{
    uint32_t r = 12345u;
    auto rnd = [&r](float lo, float hi) {
        r = r * 1664525u + 1013904223u;
        return lo + (hi - lo) * (float)(r >> 8) / 16777215.0f;
    };
    int braked = 0;
    for (int i = 0; i < 200000; ++i) {
        ShieldIn in;
        in.view.front = sector((uint8_t)rnd(0.0f, 2.99f), rnd(0.02f, 4.0f), 1.8f);
        in.view.rear = sector((uint8_t)rnd(0.0f, 2.99f), rnd(0.02f, 1.0f), 0.8f);
        in.view.front.measured = rnd(0.0f, 1.0f) > 0.3f;
        in.view.rear.measured = rnd(0.0f, 1.0f) > 0.3f;
        in.view.rear.untrusted = rnd(0.0f, 1.0f) > 0.8f;
        in.v = measured(rnd(-1.5f, 1.5f), rnd(-1.0f, 1.0f));
        in.v.measured = rnd(0.0f, 1.0f) > 0.2f;
        in.pitch_deg = rnd(-15.0f, 15.0f);
        in.roll_deg = rnd(-15.0f, 15.0f);
        const ShieldOut o = shield_apply(C, in);
        const float s = -in.v.vx_lo;
        if (!(o.bits & PURSUIT_SHIELD_KEEPOUT) || o.pitch_deg <= 0.0f) continue;
        ++braked;
        TEST_ASSERT_TRUE(in.v.measured && in.view.rear.state == SECTOR_STREAMING && in.view.rear.measured &&
                         !in.view.rear.untrusted && s > C.brake_floor_ms);
        TEST_ASSERT_TRUE(o.pitch_deg <= stop_bound(s) + 1e-3f);
    }
    TEST_ASSERT_TRUE(braked > 1000);
}

/* ---- blind and absent sectors, the sides ---- */

void test_a_blind_front_allows_0_3_m_s_toward_it()
{
    ShieldView v = open_room();
    v.front = sector(SECTOR_BLIND);
    ShieldOut o = apply(v, measured(0.3f, 0.0f), 0.0f, 6.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.05f, atanf(0.35f * 0.3f / 9.80665f) * 57.29578f, o.pitch_deg);   /* the drag lean */
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_FRONT_BLIND);
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.3f, o.v_front);
    v.front = sector(SECTOR_ABSENT);                         /* no front sensor at all: the same */
    o = apply(v, measured(0.3f, 0.0f), 0.0f, 6.0f);
    TEST_ASSERT_TRUE(o.pitch_deg < 1.0f);
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.3f, o.v_front);
}

void test_no_rear_sensor_never_backs_away_and_only_brakes()
{
    ShieldView v = open_room();
    v.rear = sector(SECTOR_ABSENT);
    ShieldOut o = apply(v, measured(0.0f, 0.0f), 0.0f, -6.0f);   /* asked to fly backward, at rest */
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.0f, o.pitch_deg);
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_REAR_BLIND);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, o.v_rear);
    o = apply(v, measured(0.5f, 0.0f), 0.0f, -6.0f);         /* moving forward: a nose-up that brakes is allowed */
    TEST_ASSERT_TRUE(o.pitch_deg < -1.0f);
    v.rear = sector(SECTOR_BLIND);                           /* a fitted rear gone silent: 0.3 m/s */
    o = apply(v, measured(0.0f, 0.0f), 0.0f, -6.0f);
    TEST_ASSERT_TRUE(o.pitch_deg < -1.0f && o.pitch_deg > -4.0f);
}

void test_sideways_speed_is_capped_at_0_3_m_s()
{
    const ShieldView v = open_room();
    ShieldOut o = apply(v, measured(0.0f, 0.0f), 8.0f, 0.0f);   /* 8 deg roll at rest: about 3.6 deg allowed */
    TEST_ASSERT_FLOAT_WITHIN(0.05f, atanf(0.35f * 0.3f / 9.80665f) * 57.29578f + 3.0f, o.roll_deg);
    o = apply(v, measured(0.0f, 0.0f), -8.0f, 0.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.05f, -(atanf(0.35f * 0.3f / 9.80665f) * 57.29578f + 3.0f), o.roll_deg);
    o = apply(v, measured(0.0f, 0.6f), 0.0f, 0.0f);          /* sliding right at 0.6 m/s: lean left to brake it */
    TEST_ASSERT_TRUE(o.roll_deg < 0.0f);
}

/* ---- the speed it does not know ---- */

void test_never_brakes_on_a_guessed_speed()
{
    /* flow invalid: a bound that says it may be doing 1 m/s toward each side. It only removes tilt, never leans. */
    VelBounds b;
    b.vx_lo = -1.0f;
    b.vx_hi = 1.0f;
    b.vy_lo = -1.0f;
    b.vy_hi = 1.0f;
    b.measured = false;
    const ShieldOut o = apply(open_room(), b, 0.0f, 0.0f);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, o.pitch_deg);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, o.roll_deg);
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_NO_FLOW);
    const ShieldOut q = apply(open_room(), b, 6.0f, 0.0f);   /* the side cap takes the roll away, no more */
    TEST_ASSERT_EQUAL_FLOAT(0.0f, q.roll_deg);
}

void test_the_follow_clamp_stays_12_deg()
{
    const ShieldOut o = apply(open_room(), measured(0.0f, 0.0f), 0.0f, 30.0f);
    TEST_ASSERT_TRUE(o.pitch_deg <= 12.0f + 1e-4f);
    const ShieldOut q = apply(open_room(), measured(0.0f, 0.0f), 0.0f, -30.0f);
    TEST_ASSERT_TRUE(q.pitch_deg >= -12.0f - 1e-4f);
    TEST_ASSERT_TRUE(o.bits & PURSUIT_SHIELD_ACTIVE);
}

void test_velocity_bound_grows_from_the_trim_error_and_snaps_to_flow()
{
    VelocityBound vb(C);
    for (int i = 0; i < 1000; ++i) vb.update(false, 0, 0, true, 0.0f, 0.0f, 0.02f);   /* 20 s level, no flow */
    /* steady: g tan(2 deg) / 0.35 per s = 0.98 m/s either way (the trim error at the lowest drag) */
    const float steady = 9.80665f * tanf(2.0f * 0.0174533f) / 0.35f;
    TEST_ASSERT_FLOAT_WITHIN(0.03f, steady, vb.bounds().vx_hi);
    TEST_ASSERT_FLOAT_WITHIN(0.03f, -steady, vb.bounds().vx_lo);
    TEST_ASSERT_FALSE(vb.bounds().measured);
    vb.update(true, 0.2f, -0.1f, true, 0.0f, 0.0f, 0.02f);   /* flow back: the measurement */
    TEST_ASSERT_TRUE(vb.bounds().measured);
    TEST_ASSERT_EQUAL_FLOAT(0.2f, vb.bounds().vx_lo);
    TEST_ASSERT_EQUAL_FLOAT(0.2f, vb.bounds().vx_hi);
    VelocityBound blind(C);                                  /* no attitude either: the worst lean, 14 deg */
    for (int i = 0; i < 50; ++i) blind.update(false, 0, 0, false, 0.0f, 0.0f, 0.02f);
    TEST_ASSERT_TRUE(blind.bounds().vx_hi > 1.5f);           /* 1 s at g tan(14 deg) less drag */
    vb.reset();
    TEST_ASSERT_EQUAL_FLOAT(0.0f, vb.bounds().vx_hi);
}

int main(int, char **)
{
    UNITY_BEGIN();
    RUN_TEST(test_vmax_is_the_speed_it_can_stop_from);
    RUN_TEST(test_approach_speed_is_governed_toward_a_return);
    RUN_TEST(test_braking_toward_a_measured_return_follows_the_vmax_curve);
    RUN_TEST(test_no_forward_command_inside_the_keep_out);
    RUN_TEST(test_keep_out_wins_over_braking_a_backward_drift);
    RUN_TEST(test_backs_away_under_1_2_m_only_with_room_behind);
    RUN_TEST(test_the_rear_is_clear_at_the_link_constant_and_never_under_the_stop);
    RUN_TEST(test_brakes_a_backward_motion_toward_a_wall_inside_the_keep_out);
    RUN_TEST(test_the_keep_out_brake_ends_with_the_backward_speed);
    RUN_TEST(test_the_keep_out_brake_fails_closed);
    RUN_TEST(test_backing_from_a_person_stops_short_of_a_wall_behind);
    RUN_TEST(test_random_states_keep_the_forward_bound);
    RUN_TEST(test_a_blind_front_allows_0_3_m_s_toward_it);
    RUN_TEST(test_no_rear_sensor_never_backs_away_and_only_brakes);
    RUN_TEST(test_sideways_speed_is_capped_at_0_3_m_s);
    RUN_TEST(test_never_brakes_on_a_guessed_speed);
    RUN_TEST(test_the_follow_clamp_stays_12_deg);
    RUN_TEST(test_velocity_bound_grows_from_the_trim_error_and_snaps_to_flow);
    return UNITY_END();
}
