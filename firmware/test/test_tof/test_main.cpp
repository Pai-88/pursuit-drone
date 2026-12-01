/* Host tests for the time-of-flight zones (src/companion/tof.cpp): what the shield counts and what the MaixCAM gets.
 *
 * The front VL53L5CX runs 4x4 in continuous mode at 30 Hz (DECISIONS_2026-11-22.md section 4 item 2). Each rule in
 * tof.h has a test that fails with it taken out: the guaranteed-range table (the DS13754 4x4 minimums, corner zones
 * being the four corners only), the driver-to-wire zone mapping on the 4 x 4 grid, the floor geometry over a whole
 * 11.25 deg zone (where the old ray through the zone's centre would have counted the floor), a no-return counted at the
 * 4x4 guaranteed range and never as open space, an untrusted status counted the same way, the bench mask, the 30 Hz
 * timing (the front blind after two missed frames, never in the normal cadence; the rear after 100 ms), a missing
 * sensor being absent or blind as required, the rear states, the frame the MaixCAM gets, the mask capture, the frame
 * pacer that sends every 30 Hz frame inside the UART line budget, and the drive strength of the two I2C pads
 * (tof_hw.h, circuit 9 of docs/record/notes/electrical.md).
 */
#include <math.h>
#include <string.h>
#include <unity.h>

#include "companion/tof.h"
#include "companion/tof_hw.h"

void setUp() {}
void tearDown() {}

static const TofConfig C;
static const float ZONE_DEG = 45.0f / 4.0f;   /* 11.25 */

static float sind(float deg) { return sinf(deg * 0.017453293f); }

/* A front frame: every zone a valid return at mm, status 5, one target, dark ambient. */
static TofRaw room(uint32_t frame, uint32_t ms, int16_t mm)
{
    TofRaw r;
    r.front_found = r.front_ok = true;
    r.f.frame = frame;
    r.f.ms = ms;
    for (int i = 0; i < TOF_FRONT_ZONES; ++i) {
        r.f.mm[i] = mm;
        r.f.status[i] = 5;
        r.f.ntarget[i] = 1;
        r.f.ambient[i] = 1;
    }
    return r;
}

/* The driver index of the zone that lands at wire row, column. */
static int driver_zone(int row, int col)
{
    for (int i = 0; i < TOF_FRONT_ZONES; ++i)
        if (tof_wire_index(C, (uint8_t)i) == row * 4 + col) return i;
    TEST_FAIL_MESSAGE("no zone");
    return 0;
}

static uint32_t state_at(const TofResult &o, int row, int col) { return pursuit_zone_state(o.zones[row * 4 + col]); }
static uint32_t mm_at(const TofResult &o, int row, int col) { return pursuit_zone_mm(o.zones[row * 4 + col]); }

/* ---- the guaranteed range: DS13754, 4x4 continuous at 30 Hz, 17 % grey, minimum values ---- */

void test_guaranteed_range_is_the_4x4_datasheet_minimum()
{
    TEST_ASSERT_EQUAL_UINT8(30, C.front_hz);
    TEST_ASSERT_EQUAL_UINT16(1900, tof_guard_mm(C, false, 0.0f));   /* inner zone, dark (spec) */
    TEST_ASSERT_EQUAL_UINT16(1800, tof_guard_mm(C, true, 0.0f));    /* corner zone, dark */
    TEST_ASSERT_EQUAL_UINT16(900, tof_guard_mm(C, false, 40.0f));   /* 5 klx anchor */
    TEST_ASSERT_EQUAL_UINT16(850, tof_guard_mm(C, true, 40.0f));
    TEST_ASSERT_EQUAL_UINT16(1400, tof_guard_mm(C, false, 21.0f));  /* linear between the anchors */
    TEST_ASSERT_EQUAL_UINT16(450, tof_guard_mm(C, false, 80.0f));   /* past bright: falls as 1 / ambient */
    TEST_ASSERT_EQUAL_UINT16(425, tof_guard_mm(C, true, 80.0f));
    TEST_ASSERT_EQUAL_UINT16(1900, tof_guard_mm(C, false, NAN));    /* no reading: the dark value */
    /* the whole 4x4 table stays past the 1.5 m keep-out in the dark: the reason for 4x4 over 8x8 (0.6 to 0.9 m) */
    TEST_ASSERT_TRUE(tof_guard_mm(C, true, 0.0f) >= 1500 && tof_guard_mm(C, false, 0.0f) >= 1500);
}

/* "Corner" in the datasheet is the four corner zones; every other zone, the middle of each edge included, is inner. */
void test_corner_zones_are_the_four_corners_only()
{
    int n = 0;
    for (uint8_t wi = 0; wi < TOF_FRONT_ZONES; ++wi) n += tof_corner_zone(wi) ? 1 : 0;
    TEST_ASSERT_EQUAL_INT(4, n);
    TEST_ASSERT_TRUE(tof_corner_zone(0) && tof_corner_zone(3) && tof_corner_zone(12) && tof_corner_zone(15));
    TEST_ASSERT_FALSE(tof_corner_zone(1) || tof_corner_zone(4) || tof_corner_zone(7) || tof_corner_zone(13));
    /* the driver's corners (zones 0, 3, 12, 15, DS13754 Figure 17) land on wire corners however it is turned */
    for (uint8_t turns = 0; turns < 4; ++turns) {
        TofConfig c;
        c.turns_cw = turns;
        const uint8_t corners[4] = {0, 3, 12, 15};
        for (uint8_t k = 0; k < 4; ++k) TEST_ASSERT_TRUE(tof_corner_zone(tof_wire_index(c, corners[k])));
    }
    /* a no-return in an edge zone counts at the inner 1.9 m, in a corner at 1.8 m */
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    raw.f.ntarget[driver_zone(0, 1)] = 0;
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(1900, mm_at(o, 0, 1));
    raw.f.ntarget[driver_zone(0, 0)] = 0;
    raw.f.frame = 2;
    p.process(raw, 1040, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(1800, mm_at(o, 0, 0));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.8f, o.view.front.d_m);
}

/* ---- the zone mapping and the floor geometry ---- */

void test_zone_order_on_the_wire_is_row_major_from_the_top_left_4_wide()
{
    TEST_ASSERT_EQUAL_UINT32(4, PURSUIT_TOF_ROWS);
    TEST_ASSERT_EQUAL_UINT32(4, PURSUIT_TOF_COLS);
    TEST_ASSERT_EQUAL_UINT32(16, TOF_FRONT_ZONES);
    /* one quarter turn: driver row r, column c lands on wire row 3 - c, column r */
    TEST_ASSERT_EQUAL_UINT8(1, TOF_FRONT_TURNS_CW);
    TEST_ASSERT_EQUAL_UINT8(12, tof_wire_index(C, 0));       /* driver zone 0: bottom left of the aircraft's view */
    TEST_ASSERT_EQUAL_UINT8(0, tof_wire_index(C, 3));
    TEST_ASSERT_EQUAL_UINT8(9, tof_wire_index(C, 5));
    TEST_ASSERT_EQUAL_UINT8(15, tof_wire_index(C, 12));
    TEST_ASSERT_EQUAL_UINT8(3, tof_wire_index(C, 15));
    uint8_t seen[16] = {0};
    for (int i = 0; i < 16; ++i) seen[tof_wire_index(C, (uint8_t)i)]++;
    for (int i = 0; i < 16; ++i) TEST_ASSERT_EQUAL_UINT8(1, seen[i]);  /* a permutation */
    TofConfig upright = C;                                    /* the package as drawn in DS13754 Figure 17 */
    upright.turns_cw = 0;
    for (uint8_t i = 0; i < 16; ++i) TEST_ASSERT_EQUAL_UINT8(i, tof_wire_index(upright, i));
    /* a return in driver zone 0 reaches wire zone 12 */
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    raw.f.mm[0] = 1234;
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(1234, mm_at(o, 3, 0));
    TEST_ASSERT_EQUAL_UINT32(1234, pursuit_zone_mm(o.front_word));
}

/* The mount from the documents, worked here without tof_wire_index. In the view into the lens (DS13754 Figure 17) p runs
 * toward Tx and q toward the 2D-code edge; the lens sends driver column c, row r to the scene at p = 1.5 - c,
 * q = 1.5 - r (section 7.1.3). The r4 mount puts +p down and +q on the aircraft's left. */
void test_every_zone_looks_where_the_datasheet_and_the_mount_say()
{
    for (int i = 0; i < 16; ++i) {
        const float p = 1.5f - (float)(i % 4), q = 1.5f - (float)(i / 4);
        const float up = -p, left = q;
        const int row = (int)lroundf(1.5f - up), col = (int)lroundf(1.5f - left);
        TEST_ASSERT_EQUAL_UINT8(row * 4 + col, tof_wire_index(C, (uint8_t)i));
    }
}

/* A hand on one side of the aircraft: the four driver zones facing it, and only those, read near on that wire edge. */
static void check_side(const uint8_t driver[4], bool is_row, int line)
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    for (int k = 0; k < 4; ++k) raw.f.mm[driver[k]] = 400;
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    for (int r = 0; r < 4; ++r)
        for (int c = 0; c < 4; ++c)
            TEST_ASSERT_EQUAL_UINT32((is_row ? r : c) == line ? 400 : 3000, mm_at(o, r, c));
}

void test_hand_above_reads_on_the_top_row()
{
    const uint8_t z[4] = {3, 7, 11, 15};
    check_side(z, true, 0);
}

void test_hand_below_reads_on_the_bottom_row()
{
    const uint8_t z[4] = {0, 4, 8, 12};
    check_side(z, true, 3);
}

void test_hand_on_the_left_reads_on_the_left_column()
{
    const uint8_t z[4] = {0, 1, 2, 3};
    check_side(z, false, 0);
}

void test_hand_on_the_right_reads_on_the_right_column()
{
    const uint8_t z[4] = {12, 13, 14, 15};
    check_side(z, false, 3);
}

void test_floor_range_from_height_and_attitude()
{
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.0f / sind(22.5f), tof_floor_range_m(1.0f, -22.5f, 0.0f, 0, 0));
    TEST_ASSERT_TRUE(tof_floor_range_m(1.0f, 0.0f, 0.0f, 0, 0) < 0.0f);          /* level ray: never meets it */
    TEST_ASSERT_TRUE(tof_floor_range_m(1.0f, 10.0f, 0.0f, 0, 0) < 0.0f);         /* looking up */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.0f / sind(10.0f), tof_floor_range_m(1.0f, 0.0f, 0.0f, 0, 10.0f));  /* nose down */
    const float level = tof_floor_range_m(0.5f, -20.0f, 15.0f, 0, 0);
    TEST_ASSERT_TRUE(tof_floor_range_m(0.5f, -20.0f, 15.0f, 10.0f, 0) < level);  /* right wing down: right nearer */
    TEST_ASSERT_TRUE(tof_floor_range_m(0.0f, -20.0f, 0.0f, 0, 0) < 0.0f);        /* no height: none */
}

/* What one 11.25 deg zone can see of the floor, from its four corner rays. Sensor 0.53 m up (0.5 m on the flow
 * lens). */
void test_zone_floor_span_covers_the_whole_zone()
{
    const float s = 0.53f;
    TofFloorSpan b = tof_zone_floor(C, 3 * 4 + 1, s, 0, 0);   /* bottom row, level: from -11.25 to -22.5 deg */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, s / sind(22.5f), b.near_m);   /* 1.385 m */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, s / sind(11.25f), b.far_m);   /* 2.717 m */
    TofFloorSpan h = tof_zone_floor(C, 2 * 4 + 2, s, 0, 0);   /* the row under the horizon: meets it from 2.717 m out */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, s / sind(11.25f), h.near_m);
    TEST_ASSERT_TRUE(h.far_m < 0.0f);                         /* its top edge looks level: never bounded by the floor */
    TofFloorSpan u = tof_zone_floor(C, 1 * 4 + 1, s, 0, 0);   /* level or up: no floor at all */
    TEST_ASSERT_TRUE(u.near_m < 0.0f && u.far_m < 0.0f);
    /* nose down 12 deg (the follow clamp): the row under the horizon now looks at the floor from 1.34 m */
    TofFloorSpan d = tof_zone_floor(C, 2 * 4 + 1, s, 0, 12.0f);
    const float e = (11.25f + 12.0f) * 0.017453293f, p = 12.0f * 0.017453293f;
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, s / sinf(e), d.near_m);   /* the corner straight ahead: 11.25 deg below the
                                                                 sensor's axis, 23.25 deg below the horizon */
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, s / (cosf(0.19634954f) * sinf(p)), d.far_m);   /* top left: level, 11.25 aside */
}

/* ---- the processor ---- */

void test_valid_returns_are_counted_at_their_distance()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 2500);
    raw.f.mm[driver_zone(1, 2)] = 1800;                      /* someone 1.8 m ahead */
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_STREAMING, o.view.front.state);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.8f, o.view.front.d_m);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 1, 2));
    TEST_ASSERT_EQUAL_UINT32(1800, mm_at(o, 1, 2));
    TEST_ASSERT_EQUAL_UINT32(1800, pursuit_zone_mm(o.front_word));
    TEST_ASSERT_EQUAL_UINT8(16, o.front_valid_zones);
    TEST_ASSERT_TRUE(o.front_new);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.8f, o.view.front.guard_m);     /* the shortest guard: a corner, dark */
    TEST_ASSERT_EQUAL_UINT16(1800, o.front_guard_mm);
}

/* The rule: a zone that sees nothing holds an object at the 4x4 guaranteed range, never open space. */
void test_no_return_is_an_object_at_the_4x4_guaranteed_range()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    const int z = driver_zone(1, 1);                         /* an inner zone */
    raw.f.ntarget[z] = 0;                                    /* nothing seen: dark clothes, or open space */
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_NO_RETURN, state_at(o, 1, 1));
    TEST_ASSERT_EQUAL_UINT32(1900, mm_at(o, 1, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.9f, o.view.front.d_m);          /* counted 1.9 m away */
    raw.f.ntarget[z] = 1;
    raw.f.status[z] = 255;                                   /* the other way the driver says "no target" */
    raw.f.frame = 2;
    p.process(raw, 1040, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.9f, o.view.front.d_m);
    raw.f.status[z] = 5;
    raw.f.ambient[z] = 40;                                   /* the same zone in 5 klx: 0.9 m */
    raw.f.ntarget[z] = 0;
    raw.f.frame = 3;
    p.process(raw, 1070, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.9f, o.view.front.d_m);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.9f, o.view.front.guard_m);
    /* nothing seen anywhere: the nearest is a corner at 1.8 m in the dark, not "clear" */
    TofRaw empty = room(4, 1100, 3000);
    for (int i = 0; i < TOF_FRONT_ZONES; ++i) empty.f.ntarget[i] = 0;
    p.process(empty, 1110, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.8f, o.view.front.d_m);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_NO_RETURN, pursuit_zone_state(o.front_word));
    TEST_ASSERT_EQUAL_UINT8(0, o.front_valid_zones);
}

void test_an_untrusted_status_counts_at_the_guaranteed_range_not_its_own()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    const int z = driver_zone(2, 2);
    raw.f.status[z] = 4;                                     /* not a valid status: its 3.5 m is not believed */
    raw.f.mm[z] = 3500;
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_INVALID, state_at(o, 2, 2));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.9f, o.view.front.d_m);
    raw.f.status[z] = 6;                                     /* 50 % valid (UM2884): believed */
    raw.f.frame = 2;
    p.process(raw, 1040, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.view.front.d_m);
}

void test_the_bench_mask_hides_the_guard_and_nothing_further()
{
    TofProcessor p(C);
    uint16_t mask[16] = {0};
    mask[3 * 4 + 0] = 200;                                   /* a guard in the bottom-left corner zone */
    p.set_mask(mask);
    TofRaw raw = room(1, 1000, 3000);
    const int z = driver_zone(3, 0);
    raw.f.mm[z] = 150;
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_MASKED, state_at(o, 3, 0));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.view.front.d_m);
    raw.f.mm[z] = 700;                                       /* something beyond the guard in that zone: counted */
    raw.f.frame = 2;
    p.process(raw, 1040, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.7f, o.view.front.d_m);
}

/* 0.5 m up, level. The bottom row looks 11.25 to 22.5 deg down and sees the floor from 1.326 to 2.602 m: a return just
 * past its nearest floor point is the floor. The ray through the zone's centre meets the floor at 1.75 m, and the old
 * rule built on it would have counted a 1.35 m floor return, inside the 1.5 m keep-out: no forward command at all. */
void test_the_floor_in_a_tall_zone_is_masked_from_its_nearest_point()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    const float h = 0.5f;
    for (int col = 0; col < 4; ++col) raw.f.mm[driver_zone(3, col)] = 1350;
    TofResult o;
    p.process(raw, 1010, true, true, h, true, 0, 0, o);
    for (int col = 0; col < 4; ++col) TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 3, col));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.view.front.d_m);          /* the floor is not an obstacle */
    TEST_ASSERT_TRUE(o.floor_masked);
    const float centre = tof_floor_range_m(h + C.front_above_flow_m, -22.5f + 0.5f * ZONE_DEG, 0, 0, 0);
    TEST_ASSERT_TRUE(1.35f < centre * (1.0f - C.floor_tol_frac) - C.floor_tol_m);   /* the centre ray's rule: counted */
    /* a floor return 6 % short of the nominal nearest point (range noise, a zone edge a little wider than drawn): still
     * the floor, inside the tolerance */
    raw.f.mm[driver_zone(3, 2)] = 1250;
    p.process(raw, 1010, true, true, h, true, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 3, 2));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.view.front.d_m);
    raw.f.mm[driver_zone(3, 2)] = 1350;
    /* something on the floor nearer than the nearest floor point the zone can see: counted */
    raw.f.mm[driver_zone(3, 1)] = 900;
    raw.f.frame = 2;
    p.process(raw, 1040, true, true, h, true, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 3, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.9f, o.view.front.d_m);
    /* without a height there is no floor masking: the 1.35 m floor is counted */
    raw.f.mm[driver_zone(3, 1)] = 1350;
    raw.f.frame = 3;
    p.process(raw, 1070, true, false, 0, true, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.35f, o.view.front.d_m);
    TEST_ASSERT_FALSE(o.floor_masked);
}

/* The rows that look level or up never meet the floor, so nothing in them is ever put on it; the row under the
 * horizon meets it only from 2.60 m out at 0.5 m, so a person's legs at 2 m there still count. */
void test_only_what_lies_past_the_floor_point_is_masked()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3500);
    raw.f.mm[driver_zone(1, 1)] = 600;                       /* chest height, 0.6 m */
    TofResult o;
    p.process(raw, 1010, true, true, 0.5f, true, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 1, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.6f, o.view.front.d_m);
    raw.f.mm[driver_zone(1, 1)] = 3500;
    raw.f.mm[driver_zone(2, 1)] = 2000;                      /* legs at 2 m in the row under the horizon */
    raw.f.frame = 2;
    p.process(raw, 1040, true, true, 0.5f, true, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 2, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 2.0f, o.view.front.d_m);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 2, 2));   /* 3.5 m there is past the floor point: floor */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 1, 2));   /* and the same 3.5 m one row up counts */
}

/* Following at the 12 deg clamp, nose down, 0.5 m up: the row that was under the horizon now looks at the floor from
 * 1.29 m, the bottom row from 0.90 m. Both are masked, and a person 1.3 m ahead at chest height still counts
 * (keep-out). The centre ray of that row meets the floor at 1.68 m, so the old rule would have counted a 1.32 m floor
 * return and taken every forward command away while following. */
void test_the_floor_under_a_nose_down_lean_is_masked()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    for (int col = 0; col < 4; ++col) {
        raw.f.mm[driver_zone(2, col)] = 1320;
        raw.f.mm[driver_zone(3, col)] = 950;
    }
    TofResult o;
    p.process(raw, 1010, true, true, 0.5f, true, 0.0f, 12.0f, o);
    for (int col = 0; col < 4; ++col) {
        TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 2, col));
        TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 3, col));
    }
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.view.front.d_m);
    const float centre = tof_floor_range_m(0.5f + C.front_above_flow_m, -0.5f * ZONE_DEG, -0.5f * ZONE_DEG, 0.0f, 12.0f);
    TEST_ASSERT_TRUE(1.32f < centre * (1.0f - C.floor_tol_frac) - C.floor_tol_m);   /* the centre ray's rule: counted */
    raw.f.mm[driver_zone(1, 1)] = 1300;                      /* the person, in the row that now looks just down */
    raw.f.frame = 2;
    p.process(raw, 1040, true, true, 0.5f, true, 0.0f, 12.0f, o);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 1, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.3f, o.view.front.d_m);
}

/* A zone that sees nothing is put on the floor only when the floor bounds all of its view inside the guaranteed
 * range. */
void test_a_no_return_is_the_floor_only_when_the_floor_bounds_the_whole_zone()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    for (int col = 0; col < 4; ++col) raw.f.ntarget[driver_zone(3, col)] = 0;   /* a dark floor, nothing back */
    raw.f.ntarget[driver_zone(2, 1)] = 0;
    TofResult o;
    p.process(raw, 1010, true, true, 0.10f, true, 0, 0, o);  /* 0.10 m up: the bottom row's floor ends at 0.55 m */
    for (int col = 0; col < 4; ++col) TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 3, col));
    TEST_ASSERT_EQUAL_UINT32((uint32_t)lroundf(1000.0f * (0.10f + C.front_above_flow_m) / sind(22.5f)), mm_at(o, 3, 1));   /* nearest point */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_NO_RETURN, state_at(o, 2, 1));   /* reaches the horizon: counted at 1.9 m */
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.9f, o.view.front.d_m);
    raw.f.frame = 2;
    p.process(raw, 1040, true, true, 0.5f, true, 0, 0, o);   /* 0.5 m up: the bottom row sees floor out to 2.60 m */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_NO_RETURN, state_at(o, 3, 1));
    TEST_ASSERT_EQUAL_UINT32(1900, mm_at(o, 3, 1));
    TEST_ASSERT_EQUAL_UINT32(1800, mm_at(o, 3, 0));          /* a corner */
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.8f, o.view.front.d_m);
}

/* ---- 30 Hz timing ---- */

void test_the_front_goes_blind_80_ms_after_its_last_frame()
{
    TEST_ASSERT_EQUAL_UINT32(80, C.front_silent_ms);
    TofProcessor p(C);
    const TofRaw raw = room(5, 1000, 3000);
    TofResult o;
    p.process(raw, 1080, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_STREAMING, o.view.front.state);   /* 80 ms: still used (one missed frame: 67 ms) */
    p.process(raw, 1081, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_BLIND, o.view.front.state);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_BLIND, pursuit_zone_state(o.zones[0]));
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_BLIND, pursuit_zone_state(o.zones[15]));
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_BLIND, pursuit_zone_state(o.front_word));
    TofRaw none;                                             /* no front sensor answered */
    p.process(none, 1101, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_BLIND, o.view.front.state);       /* required (the onboard build): blind */
    p.process(none, 1101, false, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_ABSENT, o.view.front.state);      /* the laptop bench build: absent */
}

/* The 30 Hz front on the 20 ms loop for 10 s: a frame every 33.3 ms, every other one read 5 ms late (the task polls
 * every 4 ms). Never blind while the frames come, nor with one missed; two missed in a row make it blind before the
 * next frame arrives. */
void test_the_30_hz_cadence_never_goes_blind_and_two_missed_frames_do()
{
    for (uint32_t miss = 0; miss <= 2; ++miss) {
        TofProcessor p(C);
        TofRaw raw = room(0, 0, 3000);
        const uint32_t gap = 150;                            /* frames 150 and 151 may go missing */
        uint32_t k = 1;
        int blind = 0, passes = 0;
        for (uint32_t now = 0; now < 10000; now += 20) {
            for (;;) {
                const uint32_t t = (uint32_t)lroundf((float)k * 1000.0f / 30.0f) + ((k & 1u) ? 5u : 0u);
                if (t > now) break;
                if (!(k >= gap && k < gap + miss)) {
                    raw.f.frame = k;
                    raw.f.ms = t;
                }
                k++;
            }
            if (raw.f.frame == 0) continue;                  /* none yet: blind at start-up */
            TofResult o;
            p.process(raw, now, true, false, 0, false, 0, 0, o);
            passes++;
            if (o.view.front.state != SECTOR_STREAMING) blind++;
        }
        TEST_ASSERT_TRUE(passes > 490);
        if (miss < 2) TEST_ASSERT_EQUAL_INT_MESSAGE(0, blind, miss ? "one missed frame" : "no missed frame");
        else TEST_ASSERT_TRUE_MESSAGE(blind >= 1 && blind <= 2, "two missed frames");
    }
}

void test_a_new_frame_is_flagged_once()
{
    TofProcessor p(C);
    const TofRaw raw = room(9, 1000, 3000);
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_TRUE(o.front_new);
    p.process(raw, 1030, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FALSE(o.front_new);                          /* the same frame on the next pass */
    TEST_ASSERT_EQUAL_UINT8(SECTOR_STREAMING, o.view.front.state);
}

void test_rear_states()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_ABSENT, o.view.rear.state);       /* not fitted (the build as ordered) */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_ABSENT, pursuit_zone_state(o.rear_word));
    raw.rear_fitted = true;                                  /* fitted but not ranging: blind */
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_BLIND, o.view.rear.state);
    raw.rear_ok = true;
    raw.r.frame = 1;
    raw.r.ms = 1000;
    raw.r.mm = 1500;
    raw.r.status = 0;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_STREAMING, o.view.rear.state);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.8f, o.view.rear.d_m);  /* never past the guaranteed range */
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_VALID, 1500), o.rear_word);   /* the wire keeps 1.5 m */
    TEST_ASSERT_TRUE(o.rear_new);
    raw.r.status = 2;                                        /* signal fail: nothing seen, counted at the rear guard */
    raw.r.frame = 2;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.8f, o.view.rear.d_m);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_NO_RETURN, pursuit_zone_state(o.rear_word));
    /* the VL53L1X ranges every 66 ms: its sector keeps the 100 ms rule (the front frame is renewed meanwhile) */
    raw.f.ms = 1100;
    p.process(raw, 1100, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_STREAMING, o.view.rear.state);
    p.process(raw, 1101, true, false, 0, false, 0, 0, o);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_BLIND, o.view.rear.state);
    TEST_ASSERT_EQUAL_UINT8(SECTOR_STREAMING, o.view.front.state);
}

/* One rear result, height and pitch known. */
static TofResult rear_at(uint16_t mm, uint8_t status, float h_m, float pitch_deg, float sigma = 0.0f)
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    raw.rear_fitted = raw.rear_ok = true;
    raw.r.frame = 1;
    raw.r.ms = 1000;
    raw.r.mm = mm;
    raw.r.status = status;
    TofResult o;
    p.process(raw, 1010, true, true, h_m, true, 0.0f, pitch_deg, o, sigma);
    return o;
}

static uint32_t rear_state_of(const TofResult &o) { return pursuit_zone_state(o.rear_word); }

/* The study's walls (REAR_SENSOR_STUDY section 5 item 2): each read FLOOR, and the rear was open without limit. */
void test_a_wall_behind_is_never_the_floor()
{
    TofResult o = rear_at(1000, 0, 0.5f, -12.0f);            /* 1.0 m away, 0.5 m up, 12 deg nose up */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, rear_state_of(o));
    TEST_ASSERT_TRUE(o.view.rear.d_m <= 0.8f + 1e-4f);
    o = rear_at(800, 0, 0.3f, -5.0f);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, rear_state_of(o));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.8f, o.view.rear.d_m);
    TEST_ASSERT_TRUE(o.view.rear.measured);
    o = rear_at(700, 0, 0.15f, 0.0f);                        /* inside the guaranteed range: at its own distance */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, rear_state_of(o));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.7f, o.view.rear.d_m);
    TEST_ASSERT_TRUE(o.view.rear.measured);
    TEST_ASSERT_FALSE(shield_rear_clear(ShieldConfig(), o.view.rear));
}

/* The floor is called the floor where the beam meets it, inside the stated tolerances, and nowhere else. */
void test_the_rear_floor_agrees_with_height_attitude_and_beam()
{
    /* 0.5 m, 12 deg nose up: the sensor 0.505 m up (0.03 above, 0.115 behind), the cone's lower edge 25.5 deg down */
    const float h = 0.5f + 0.03f * cosf(12.0f * 0.017453293f) - 0.115f * sind(12.0f);
    const TofFloorSpan s = tof_rear_floor(C, 0.5f, 0.0f, 0.0f, -12.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.002f, h / sind(27.5f) - 0.05f, s.near_m);   /* 2 deg and 0.05 m */
    TEST_ASSERT_TRUE(s.near_m < h / sind(25.5f));
    TEST_ASSERT_TRUE(s.far_m < 0.0f);                        /* the upper edge looks over the horizon */
    const uint16_t near_mm = (uint16_t)(s.near_m * 1000.0f);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, rear_state_of(rear_at((uint16_t)(near_mm + 5), 0, 0.5f, -12.0f)));
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, rear_state_of(rear_at((uint16_t)(near_mm - 5), 0, 0.5f, -12.0f)));
    /* nose down far enough and the whole cone misses the floor, tolerance included */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, rear_state_of(rear_at(2500, 0, 0.5f, 18.0f)));
    /* nose up past the cone's upper edge: the floor has a far end too, and past it is not the floor */
    const TofFloorSpan up = tof_rear_floor(C, 1.0f, 0.0f, 0.0f, -25.0f);
    TEST_ASSERT_TRUE(up.far_m > up.near_m);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID,
                             rear_state_of(rear_at((uint16_t)(up.far_m * 1000.0f + 10.0f), 0, 1.0f, -25.0f)));
    /* an unsettled height widens the band and only relabels: the count is unchanged */
    TEST_ASSERT_TRUE(tof_rear_floor(C, 0.5f, 0.06f, 0.0f, -12.0f).near_m < s.near_m);
    const TofResult o = rear_at(1400, 0, 0.5f, -12.0f);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_FLOOR, 1400), o.rear_word);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.8f, o.view.rear.d_m);
    TEST_ASSERT_FALSE(o.view.rear.measured);
}

/* Whatever the height, attitude and status, a rear result is never counted past the guaranteed range, nor past the
 * distance it measured. */
void test_nothing_opens_the_rear_past_the_guaranteed_range()
{
    const uint8_t statuses[] = {0, 1, 2, 3, 4, 5, 6, 7, 255};
    for (float h = 0.02f; h < 1.6f; h += 0.04f)
        for (float pitch = -25.0f; pitch <= 25.0f; pitch += 2.5f)
            for (uint32_t mm = 0; mm <= 4000; mm += 50)
                for (uint8_t st : statuses) {
                    const TofResult o = rear_at((uint16_t)mm, st, h, pitch, 0.03f);
                    TEST_ASSERT_TRUE(o.view.rear.d_m <= 0.8f + 1e-4f);
                    if (rear_state_of(o) == PURSUIT_ZONE_VALID || rear_state_of(o) == PURSUIT_ZONE_FLOOR)
                        TEST_ASSERT_TRUE(o.view.rear.d_m <= mm * 0.001f + 1e-4f);
                }
}

/* The companion and the vision call the rear clear on the same words: the rule of vision/maixcam/uart_link.py
 * (rear_clear, the same table in vision/tests/test_maixcam_app.py) against the shield's, on every result. */
void test_the_companion_and_the_vision_agree_when_the_rear_is_clear()
{
    const ShieldConfig sc;
    const uint8_t statuses[] = {0, 1, 2, 3, 4, 5, 6, 7, 255};
    int clear = 0;
    const float hs[] = {0.1f, 0.3f, 0.5f, 1.0f}, pitches[] = {-12.0f, -5.0f, 0.0f, 12.0f};
    for (float h : hs)
        for (float pitch : pitches)
            for (uint32_t mm = 0; mm <= 3000; mm += 1)
                for (uint8_t st : statuses) {
                    const TofResult o = rear_at((uint16_t)mm, st, h, pitch);
                    const uint32_t s = pursuit_zone_state(o.rear_word);
                    const bool vision = (s == PURSUIT_ZONE_VALID || s == PURSUIT_ZONE_NO_RETURN ||
                                         s == PURSUIT_ZONE_FLOOR) &&
                                        pursuit_zone_mm(o.rear_word) >= PURSUIT_REAR_CLEAR_MM;
                    TEST_ASSERT_EQUAL_INT(vision, shield_rear_clear(sc, o.view.rear));
                    clear += vision;
                }
    TEST_ASSERT_TRUE(clear > 0);
    TEST_ASSERT_TRUE(shield_rear_clear(sc, rear_at(0, 2, 0.5f, 0.0f).view.rear));     /* an empty room */
    TEST_ASSERT_FALSE(shield_rear_clear(sc, rear_at(0, 5, 0.5f, 0.0f).view.rear));    /* a status not known */
    TEST_ASSERT_FALSE(shield_rear_clear(sc, rear_at(799, 0, 0.5f, 0.0f).view.rear));
}

/* ---- finding the rear sensor at boot ---- */

/* The bus: a front VL53L5CX and a rear module on XSHUT, both waking at 0x29. Two parts acknowledging one transaction is
 * the fault the sequence exists to prevent: counted. */
struct BusModel : public TofBootIo {
    bool front = true, rear = false, xshut_wired = true, front_moves = true, has_pullup = true;
    uint16_t id = TOF_REAR_MODEL_ID;
    uint8_t front_addr = TOF_ADDR_DEFAULT, rear_addr = TOF_ADDR_DEFAULT;
    int rear_boot_ms = 2;                                    /* since released */
    bool held = false;
    int up_ms = 1000, collisions = 0;

    bool rear_runs() const { return rear && up_ms >= rear_boot_ms && (!xshut_wired || (!held && has_pullup)); }
    int answers(uint8_t a) const { return (front && front_addr == a) + (rear_runs() && rear_addr == a); }
    int touch(uint8_t a)
    {
        const int n = answers(a);
        if (n > 1) collisions++;
        return n;
    }
    void rear_hold(bool off) override
    {
        if (held && !off) up_ms = 0;
        held = off;
        if (off && xshut_wired) rear_addr = TOF_ADDR_DEFAULT;    /* reset */
    }
    void wait_ms(uint32_t ms) override { up_ms += (int)ms; }
    bool probe(uint8_t a) override { return touch(a) > 0; }
    void front_move(uint8_t from, uint8_t to) override
    {
        if (touch(from) && front && front_addr == from && front_moves) front_addr = to;
    }
    uint16_t rear_model_id(uint8_t a) override
    {
        if (touch(a) != 1) return 0;
        return rear_runs() && rear_addr == a ? id : (uint16_t)0xF002;
    }
};

void test_a_rear_module_is_found_whatever_its_pull_up_and_never_shares_0x29()
{
    for (int boot_ms = 0; boot_ms <= 18; boot_ms += 6) {     /* a Pololu 3415 and slower ones */
        for (int warm = 0; warm < 2; ++warm) {               /* the XIAO restarted with the front already moved */
            BusModel b;
            b.rear = true;
            b.rear_boot_ms = boot_ms;
            if (warm) b.front_addr = TOF_ADDR_FRONT_MOVED;
            TEST_ASSERT_TRUE(tof_rear_detect(b));
            TEST_ASSERT_EQUAL_INT(0, b.collisions);
            TEST_ASSERT_TRUE(b.held);                        /* in reset until the front has been started */
            TEST_ASSERT_EQUAL_HEX8(warm ? TOF_ADDR_FRONT_MOVED : TOF_ADDR_DEFAULT, b.front_addr);
            TEST_ASSERT_TRUE(b.answers(TOF_ADDR_DEFAULT) <= 1);
            b.front_addr = TOF_ADDR_FRONT_MOVED;             /* the start moves the front */
            TEST_ASSERT_TRUE(tof_rear_release(b, true));
            b.wait_ms(50);
            TEST_ASSERT_EQUAL_INT(1, b.answers(TOF_ADDR_DEFAULT));   /* the rear alone, about to move to 0x31 */
            TEST_ASSERT_EQUAL_INT(0, b.collisions);
        }
    }
}

void test_no_rear_module_leaves_the_front_as_it_was_and_the_pin_low()
{
    BusModel b;
    TEST_ASSERT_FALSE(tof_rear_detect(b));
    TEST_ASSERT_EQUAL_HEX8(TOF_ADDR_DEFAULT, b.front_addr);  /* the build as ordered: the front at 0x29, as before */
    TEST_ASSERT_TRUE(b.held);
    BusModel w;
    w.front_addr = TOF_ADDR_FRONT_MOVED;
    TEST_ASSERT_FALSE(tof_rear_detect(w));
    TEST_ASSERT_EQUAL_HEX8(TOF_ADDR_FRONT_MOVED, w.front_addr);
    BusModel none;                                           /* nothing on the bus at all */
    none.front = false;
    TEST_ASSERT_FALSE(tof_rear_detect(none));
    TEST_ASSERT_TRUE(none.held);
    TEST_ASSERT_FALSE(tof_rear_release(none, false));
}

void test_any_doubt_about_the_rear_ends_with_it_held_off_and_not_fitted()
{
    BusModel m;                                              /* the front's address does not move */
    m.rear = true;
    m.front_moves = false;
    TEST_ASSERT_FALSE(tof_rear_detect(m));
    TEST_ASSERT_TRUE(m.held);
    TEST_ASSERT_EQUAL_INT(0, m.collisions);
    BusModel f;                                              /* no front: one that wakes late would wake at 0x29 */
    f.rear = true;
    f.front = false;
    TEST_ASSERT_FALSE(tof_rear_detect(f));
    TEST_ASSERT_TRUE(f.held);
    BusModel i;                                              /* another part answers */
    i.rear = true;
    i.id = 0xEEAA;
    TEST_ASSERT_FALSE(tof_rear_detect(i));
    TEST_ASSERT_TRUE(i.held);
    TEST_ASSERT_EQUAL_HEX8(TOF_ADDR_DEFAULT, i.front_addr);
    BusModel p;                                              /* no pull-up on XSHUT: it never leaves reset */
    p.rear = true;
    p.has_pullup = false;
    TEST_ASSERT_FALSE(tof_rear_detect(p));
    TEST_ASSERT_TRUE(p.held);
    BusModel x;                                              /* XSHUT not wired: cannot be held off; the front is left */
    x.rear = true;                                           /* clear of it and the rear is not used */
    x.xshut_wired = false;
    TEST_ASSERT_FALSE(tof_rear_detect(x));
    TEST_ASSERT_EQUAL_HEX8(TOF_ADDR_FRONT_MOVED, x.front_addr);
    TEST_ASSERT_EQUAL_INT(1, x.answers(TOF_ADDR_DEFAULT));
    TEST_ASSERT_FALSE(tof_rear_release(x, false));
}

void test_the_rear_is_released_only_with_the_front_off_0x29()
{
    BusModel b;
    b.rear = true;
    b.rear_hold(true);
    TEST_ASSERT_FALSE(tof_rear_release(b, true));            /* front still at 0x29, or its start failed there */
    TEST_ASSERT_TRUE(b.held);
    b.front_addr = TOF_ADDR_FRONT_MOVED;
    TEST_ASSERT_FALSE(tof_rear_release(b, false));           /* not fitted: never */
    TEST_ASSERT_TRUE(b.held);
    TEST_ASSERT_TRUE(tof_rear_release(b, true));
    TEST_ASSERT_FALSE(b.held);
    BusModel gone;                                           /* the front is gone: it may come back at 0x29 */
    gone.rear = true;
    gone.front = false;
    gone.rear_hold(true);
    TEST_ASSERT_FALSE(tof_rear_release(gone, true));
    /* running: the rear at 0x31, so a front that resets in flight wakes at 0x29 alone */
    b.rear_addr = TOF_ADDR_REAR_MOVED;
    b.front_addr = TOF_ADDR_DEFAULT;
    TEST_ASSERT_EQUAL_INT(1, b.answers(TOF_ADDR_DEFAULT));
    TEST_ASSERT_TRUE(TOF_ADDR_REAR_MOVED != TOF_ADDR_FRONT_MOVED && TOF_ADDR_REAR_MOVED != TOF_ADDR_DEFAULT);
}

/* ---- the frame the MaixCAM gets ---- */

void test_frame_is_sealed_and_valid_and_carries_the_16_zones()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 2000);
    raw.f.ntarget[driver_zone(0, 0)] = 0;
    TofResult o;
    p.process(raw, 1010, true, false, 0, false, 0, 0, o);
    pursuit_tof_t f;
    tof_frame_build(o, 42, 3, &f);
    TEST_ASSERT_EQUAL_UINT32(58, sizeof(f));
    TEST_ASSERT_TRUE(pursuit_tof_valid((const uint8_t *)&f, sizeof(f)));
    TEST_ASSERT_EQUAL_UINT32(42, f.seq);
    TEST_ASSERT_EQUAL_UINT16(3, f.i2c_errors);
    TEST_ASSERT_EQUAL_UINT32(1000, f.clock_ms);              /* when the results were read */
    TEST_ASSERT_TRUE(f.flags & PURSUIT_TOF_FRONT_NEW);
    TEST_ASSERT_EQUAL_UINT16(0, f.rear_guard_mm);            /* no rear sensor */
    TEST_ASSERT_EQUAL_UINT16(1800, f.front_guard_mm);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_NO_RETURN, 1800), f.front[0]);   /* a corner, dark */
    TEST_ASSERT_EQUAL_UINT32(2000, pursuit_zone_mm(f.front[5]));
    TEST_ASSERT_EQUAL_UINT32(2000, pursuit_zone_mm(f.front[15]));
    f.front[5] ^= 1;                                         /* one bit: caught */
    TEST_ASSERT_FALSE(pursuit_tof_valid((const uint8_t *)&f, sizeof(f)));
}

void test_mask_capture_masks_what_the_empty_room_shows_close()
{
    TofProcessor p(C);
    TofMaskCapture cap(500, 50);
    for (uint32_t k = 1; k <= 20; ++k) {
        TofRaw raw = room(k, 1000 + 33 * k, 3000);
        raw.f.mm[driver_zone(3, 0)] = (int16_t)(140 + (k % 3) * 5);   /* the guard, 140 to 150 mm */
        TofResult o;
        p.process(raw, 1000 + 33 * k, true, false, 0, false, 0, 0, o);
        cap.add(o);
    }
    TofResult blind;                                         /* a pass with the sensor blind: not a frame of the room */
    cap.add(blind);
    TEST_ASSERT_EQUAL_INT(20, cap.frames());
    uint16_t mask[16];
    TEST_ASSERT_EQUAL_INT(1, cap.result(mask));
    TEST_ASSERT_EQUAL_UINT16(200, mask[3 * 4 + 0]);          /* the farthest, 150 mm, plus 50 */
    TEST_ASSERT_EQUAL_UINT16(0, mask[0]);
}

/* ---- the frame pacer: every 30 Hz frame on the UART, never more than 30 a second ---- */

void test_frame_pacer_sends_every_30_hz_frame_and_never_more_than_30_a_second()
{
    TEST_ASSERT_EQUAL_UINT32(30, PURSUIT_TOF_HZ);
    /* the 30 Hz front read on a 20 ms loop: new results 20 or 40 ms apart; every one goes out, none merged */
    TofFramePacer pacer;
    TofResult r;
    int sent = 0, newresults = 0;
    uint32_t k = 1;
    for (uint32_t t = 0; t < 10000; t += 20) {
        r.front_new = false;
        if (t >= (uint32_t)lroundf((float)k * 1000.0f / 30.0f)) {
            r.front_new = true;
            newresults++;
            k++;
        }
        pursuit_tof_t f;
        if (pacer.pass(r, t, 0, f)) {
            sent++;
            TEST_ASSERT_TRUE(pursuit_tof_valid((const uint8_t *)&f, sizeof(f)));
        }
    }
    TEST_ASSERT_TRUE(newresults >= 298);
    TEST_ASSERT_EQUAL_INT(newresults, sent);
    TEST_ASSERT_EQUAL_UINT32(0, pacer.merged());
    /* the 4x4 maximum of 60 Hz (a new result every pass) and a rear sensor on its own phase: capped at 30 a second,
     * the NEW flags merged */
    TofFramePacer fast;
    int out = 0;
    bool saw_both = false;
    for (uint32_t t = 0; t < 10000; t += 20) {
        TofResult q;
        q.front_new = true;
        q.rear_new = (t % 60) == 40;
        pursuit_tof_t f;
        if (fast.pass(q, t, 0, f)) {
            out++;
            if ((f.flags & PURSUIT_TOF_FRONT_NEW) && (f.flags & PURSUIT_TOF_REAR_NEW)) saw_both = true;
        }
    }
    TEST_ASSERT_TRUE(out <= 300 + 2);
    TEST_ASSERT_TRUE(out >= 298);
    TEST_ASSERT_TRUE(fast.merged() > 150);
    TEST_ASSERT_TRUE(saw_both);
    /* the sequence numbers count frames sent */
    TofFramePacer s;
    TofResult q;
    q.front_new = true;
    pursuit_tof_t f;
    TEST_ASSERT_TRUE(s.pass(q, 0, 0, f));
    TEST_ASSERT_EQUAL_UINT32(0, f.seq);
    TEST_ASSERT_TRUE(s.pass(q, 33, 0, f));
    TEST_ASSERT_EQUAL_UINT32(1, f.seq);
    q.front_new = false;
    TEST_ASSERT_FALSE(s.pass(q, 67, 0, f));                  /* nothing new: nothing sent */
}

/* The pass the take-off hands over: the previous pass was still blind (no trusted height), the aircraft is 10 cm up and
 * its lower rows see the floor. On the landed height the floor is masked; with no height at all it was counted, under
 * 0.5 m away, and the shield's hold-and-land fired at once. */
void test_the_floor_at_the_take_off_hand_over_is_not_an_obstacle()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    for (int row = 2; row < 4; ++row)
        for (int col = 0; col < 4; ++col) {
            const float e = 22.5f - (row + 0.5f) * ZONE_DEG;
            const float a = -22.5f + (col + 0.5f) * ZONE_DEG;
            const float df = tof_floor_range_m(0.10f + C.front_above_flow_m, e, a, 0, 0);
            if (df > 0.0f && df < 3.0f) raw.f.mm[driver_zone(row, col)] = (int16_t)lroundf(1000.0f * df);
        }
    float h = -1.0f;
    TEST_ASSERT_TRUE(tof_floor_height(false, 0.0f, true, 0.0034f, h));       /* still blind, in the take-off */
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.0034f, h);
    TofResult o;
    p.process(raw, 1010, true, true, h, true, 0, 0, o);
    TEST_ASSERT_TRUE(o.view.front.d_m > 1.2f);                               /* no hold-and-land at the hand-over */
    TEST_ASSERT_FALSE(tof_floor_height(false, 0.0f, false, 0.0034f, h));     /* in flight with no height: none */
    TEST_ASSERT_TRUE(tof_floor_height(true, 0.62f, false, 0.0034f, h));      /* a trusted height wins */
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.62f, h);
    raw.f.frame = 2;
    p.process(raw, 1040, true, false, 0.0f, true, 0, 0, o);                  /* without it, as before */
    TEST_ASSERT_TRUE(o.view.front.d_m < 0.5f);
}

/* The take-off hand-over on curve b in the SIL (s01_gate3_b, 29 Nov): the height filter, seeded from the first range
 * samples, read 0.148 m with the lens 0.089 m up. The row under the horizon then sees the floor from 0.50 m where the
 * height says 0.80 m (calc), the old test counted it inside 1.2 m, and the shield landed. With the filter's own sigma
 * (3 cm as seeded, est) the floor's nearest point is taken at the low end of the height: the floor stays the floor, and
 * a box nearer than that still counts. On a settled filter (1.7 cm or less) the test is the old one. */
void test_the_floor_on_a_freshly_seeded_height_is_not_an_obstacle()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    const float h_true = 0.089f, h_est = 0.148f;
    for (int row = 2; row < 4; ++row) {
        const float e_low = 22.5f - (row + 1) * ZONE_DEG;        /* the zone's lowest rays: its nearest floor */
        for (int col = 0; col < 4; ++col)
            raw.f.mm[driver_zone(row, col)] =
                (int16_t)lroundf(1000.0f * tof_floor_range_m(h_true + C.front_above_flow_m, e_low, 0, 0, 0));
    }
    TofResult o;
    p.process(raw, 1010, true, true, h_est, true, 0, 0, o);           /* the height taken as exact: the old failure */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 2, 1));
    TEST_ASSERT_TRUE(o.view.front.d_m < 1.2f);
    raw.f.frame = 2;
    p.process(raw, 1040, true, true, h_est, true, 0, 0, o, 0.030f);   /* with the filter's sigma as seeded */
    for (int col = 0; col < 4; ++col) {
        TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 2, col));
        TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 3, col));
    }
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 3.0f, o.view.front.d_m);          /* the room's 3 m returns, not the floor */
    raw.f.mm[driver_zone(2, 1)] = 200;                                 /* a box 0.2 m ahead in that row */
    raw.f.frame = 3;
    p.process(raw, 1070, true, true, h_est, true, 0, 0, o, 0.030f);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 2, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.2f, o.view.front.d_m);
    TEST_ASSERT_TRUE(o.view.front.measured);
    TEST_ASSERT_EQUAL_UINT32(3, o.view.front.frame);
    /* settled: legs at 2 m in the row under the horizon, 0.5 m up, count with sigma 1.7 cm as with none */
    TofRaw legs = room(4, 1100, 3500);
    legs.f.mm[driver_zone(2, 1)] = 2000;
    p.process(legs, 1110, true, true, 0.5f, true, 0, 0, o, C.floor_settled_sigma_m);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_VALID, state_at(o, 2, 1));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 2.0f, o.view.front.d_m);
}

/* Nose down 12 deg the sensor, 38.8 mm ahead of the lens, sits 8 mm lower than the lens height alone says (calc). A
 * dark floor under the bottom row (no return, the floor bounding the whole zone) is reported at its nearest point from
 * the sensor's own height. */
void test_the_sensor_ahead_of_the_lens_is_lower_under_a_nose_down_lean()
{
    TofProcessor p(C);
    TofRaw raw = room(1, 1000, 3000);
    const float h = 0.12f, pitch = 12.0f;
    const float hs = h + C.front_above_flow_m * cosf(pitch * 0.017453293f) - C.front_ahead_flow_m * sind(pitch);
    TEST_ASSERT_FLOAT_WITHIN(5e-4f, h - 0.0007f, hs);                  /* calc: + 7.4 mm - 8.1 mm */
    for (int col = 0; col < 4; ++col) raw.f.ntarget[driver_zone(3, col)] = 0;
    TofResult o;
    p.process(raw, 1010, true, true, h, true, 0, pitch, o);
    for (int col = 0; col < 4; ++col) {
        TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_FLOOR, state_at(o, 3, col));
        const float near_m = tof_zone_floor(C, (uint8_t)(12 + col), hs, 0, pitch).near_m;
        TEST_ASSERT_EQUAL_UINT32((uint32_t)lroundf(1000.0f * near_m), mm_at(o, 3, col));
    }
}

/* Circuit 9: the default pad strength 2 drives SCL past the VL53L5CX's -0.5 V absolute minimum; 0 and 1 clear it. */
static int drive_calls;
static int drive_gpio[4];
static uint8_t drive_level[4];

static void record_drive(int gpio, uint8_t level)
{
    if (drive_calls < 4) {
        drive_gpio[drive_calls] = gpio;
        drive_level[drive_calls] = level;
    }
    drive_calls++;
}

void test_both_i2c_pads_get_a_drive_strength_circuit_9_clears()
{
    drive_calls = 0;
    tof_i2c_apply_drive(record_drive);
    TEST_ASSERT_EQUAL_INT(2, drive_calls);                   /* those two pads and no other */
    TEST_ASSERT_EQUAL_INT(6, drive_gpio[0]);                 /* D5, SCL */
    TEST_ASSERT_EQUAL_INT(9, drive_gpio[1]);                 /* D10, SDA */
    TEST_ASSERT_EQUAL_INT(TOF_PIN_SCL, drive_gpio[0]);
    TEST_ASSERT_EQUAL_INT(TOF_PIN_SDA, drive_gpio[1]);
    TEST_ASSERT_EQUAL_UINT8(TOF_I2C_DRIVE, drive_level[0]);
    TEST_ASSERT_EQUAL_UINT8(TOF_I2C_DRIVE, drive_level[1]);
    TEST_ASSERT_TRUE(TOF_I2C_DRIVE <= 1);                    /* 2 is the default that overshoots */
}

int main(int, char **)
{
    UNITY_BEGIN();
    RUN_TEST(test_guaranteed_range_is_the_4x4_datasheet_minimum);
    RUN_TEST(test_corner_zones_are_the_four_corners_only);
    RUN_TEST(test_zone_order_on_the_wire_is_row_major_from_the_top_left_4_wide);
    RUN_TEST(test_every_zone_looks_where_the_datasheet_and_the_mount_say);
    RUN_TEST(test_hand_above_reads_on_the_top_row);
    RUN_TEST(test_hand_below_reads_on_the_bottom_row);
    RUN_TEST(test_hand_on_the_left_reads_on_the_left_column);
    RUN_TEST(test_hand_on_the_right_reads_on_the_right_column);
    RUN_TEST(test_floor_range_from_height_and_attitude);
    RUN_TEST(test_zone_floor_span_covers_the_whole_zone);
    RUN_TEST(test_valid_returns_are_counted_at_their_distance);
    RUN_TEST(test_no_return_is_an_object_at_the_4x4_guaranteed_range);
    RUN_TEST(test_an_untrusted_status_counts_at_the_guaranteed_range_not_its_own);
    RUN_TEST(test_the_bench_mask_hides_the_guard_and_nothing_further);
    RUN_TEST(test_the_floor_in_a_tall_zone_is_masked_from_its_nearest_point);
    RUN_TEST(test_only_what_lies_past_the_floor_point_is_masked);
    RUN_TEST(test_the_floor_under_a_nose_down_lean_is_masked);
    RUN_TEST(test_a_no_return_is_the_floor_only_when_the_floor_bounds_the_whole_zone);
    RUN_TEST(test_the_front_goes_blind_80_ms_after_its_last_frame);
    RUN_TEST(test_the_30_hz_cadence_never_goes_blind_and_two_missed_frames_do);
    RUN_TEST(test_a_new_frame_is_flagged_once);
    RUN_TEST(test_rear_states);
    RUN_TEST(test_a_wall_behind_is_never_the_floor);
    RUN_TEST(test_the_rear_floor_agrees_with_height_attitude_and_beam);
    RUN_TEST(test_nothing_opens_the_rear_past_the_guaranteed_range);
    RUN_TEST(test_the_companion_and_the_vision_agree_when_the_rear_is_clear);
    RUN_TEST(test_a_rear_module_is_found_whatever_its_pull_up_and_never_shares_0x29);
    RUN_TEST(test_no_rear_module_leaves_the_front_as_it_was_and_the_pin_low);
    RUN_TEST(test_any_doubt_about_the_rear_ends_with_it_held_off_and_not_fitted);
    RUN_TEST(test_the_rear_is_released_only_with_the_front_off_0x29);
    RUN_TEST(test_frame_is_sealed_and_valid_and_carries_the_16_zones);
    RUN_TEST(test_mask_capture_masks_what_the_empty_room_shows_close);
    RUN_TEST(test_frame_pacer_sends_every_30_hz_frame_and_never_more_than_30_a_second);
    RUN_TEST(test_the_floor_at_the_take_off_hand_over_is_not_an_obstacle);
    RUN_TEST(test_the_floor_on_a_freshly_seeded_height_is_not_an_obstacle);
    RUN_TEST(test_the_sensor_ahead_of_the_lens_is_lower_under_a_nose_down_lean);
    RUN_TEST(test_both_i2c_pads_get_a_drive_strength_circuit_9_clears);
    return UNITY_END();
}
