/* Cross-language interoperability.
 *
 * Laptop link (protocol version 2), first half; onboard link (version 3, the MaixCAM over the UART), second half.
 *
 * Two receivers are covered. Most tests here drive FlightState, the OLD brushed firmware (src/flight_state.*), which
 * the XIAO ran when it flew the motors itself. The deployment core is the companion (src/companion), and
 * test_a_real_session_drives_the_companion below sends the same bytes through its path: CRC check, CommandArbiter
 * (liveness and sequence gate), Companion::step, the four MSP stick values. test_companion's "end to end" section
 * has more companion cases built on the same vectors.
 *
 * Everything else verifies the two ends of the link *separately*: the Python
 * tests check Python packs correctly, the firmware tests check C++ parses
 * correctly, and gen_protocol_header.py asserts the struct sizes match.
 *
 * None of that proves they actually talk to each other. Struct sizes can
 * agree while field ORDER differs; endianness can be right in one direction
 * and wrong in the other; a CRC can be computed over a different byte range
 * on each side and still be self-consistent. Every one of those bugs passes
 * both test suites and fails on the first flight.
 *
 * So these are real bytes, emitted by the actual Python vision stack
 * (tools/gen_interop_vectors.py) and parsed here by the actual firmware
 * code path the aircraft will run.
 */
#include <unity.h>

#include <cmath>
#include <cstring>

#include "companion/companion.h"
#include "companion/tof.h"
#include "companion/uart_frame.h"
#include "companion/source_arbiter.h"
#include "flight_state.h"
#include "interop_vectors.h"
#include "pursuit_link.h"

void test_python_packets_pass_firmware_validation(void)
{
    for (int i = 0; i < INTEROP_VECTOR_COUNT; i++) {
        const InteropVector &v = INTEROP_VECTORS[i];
        TEST_ASSERT_TRUE_MESSAGE(
            pursuit_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
    }
}

void test_fields_survive_the_crossing(void)
{
    /* The test that catches a field-order or endianness mismatch: sizes can
     * agree perfectly while every value lands in the wrong slot. */
    for (int i = 0; i < INTEROP_VECTOR_COUNT; i++) {
        const InteropVector &v = INTEROP_VECTORS[i];
        pursuit_cmd_t c;
        std::memcpy(&c, v.bytes, sizeof(c));

        TEST_ASSERT_EQUAL_UINT16_MESSAGE(PURSUIT_CMD_MAGIC, c.magic, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(PURSUIT_PROTOCOL_VERSION, c.version,
                                        v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.seq, c.seq, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.flags, c.flags, v.name);
        /* float32 on the wire, so compare with tolerance rather than
         * exactly: Python's doubles are wider than what is transmitted. */
        TEST_ASSERT_FLOAT_WITHIN_MESSAGE(1e-4, v.roll, c.roll, v.name);
        TEST_ASSERT_FLOAT_WITHIN_MESSAGE(1e-4, v.pitch, c.pitch, v.name);
        TEST_ASSERT_FLOAT_WITHIN_MESSAGE(1e-3, v.yaw_rate, c.yaw_rate, v.name);
        TEST_ASSERT_FLOAT_WITHIN_MESSAGE(1e-4, v.alt_sp, c.alt_sp, v.name);
        /* protocol v2: the status light and its colour */
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light, c.light, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light_r, c.light_r, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light_g, c.light_g, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light_b, c.light_b, v.name);
    }
}

void test_the_locked_vector_carries_its_colour(void)
{
    /* Hand-written expectation, not copied from the generator: LOCKED with
     * colour 0x12 0xC8 0x7F lands in light, light_r, light_g, light_b. */
    pursuit_cmd_t c;
    std::memcpy(&c, INTEROP_VECTORS[1].bytes, sizeof(c));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LIGHT_LOCKED, c.light);
    TEST_ASSERT_EQUAL_UINT8(0x12, c.light_r);
    TEST_ASSERT_EQUAL_UINT8(0xC8, c.light_g);
    TEST_ASSERT_EQUAL_UINT8(0x7F, c.light_b);
    TEST_ASSERT_EQUAL_UINT32(34, sizeof(pursuit_cmd_t));
    TEST_ASSERT_EQUAL_UINT32(38, sizeof(pursuit_telem_t));
}

void test_crc_agrees_across_languages(void)
{
    /* A CRC computed over a different byte range on each side is
     * self-consistent within each language and rejects everything across
     * the link. Recomputing Python's CRC with the C implementation is the
     * only way to see it. */
    for (int i = 0; i < INTEROP_VECTOR_COUNT; i++) {
        const InteropVector &v = INTEROP_VECTORS[i];
        pursuit_cmd_t c;
        std::memcpy(&c, v.bytes, sizeof(c));
        const uint16_t ours = pursuit_crc16(v.bytes, sizeof(c) - 2);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(c.crc, ours, v.name);
    }
}

void test_a_real_session_drives_the_state_machine(void)
{
    /* Replay the captured packets in order through the actual flight state
     * machine, exactly as the aircraft would receive them. */
    FlightState fs;
    fs.sensors_ready();

    uint32_t t = 1000;
    const InteropVector &hover = INTEROP_VECTORS[0];   /* armed, alt hold  */
    TEST_ASSERT_TRUE(fs.on_packet(hover.bytes, sizeof(hover.bytes), t));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_STATE_ARMED, fs.state());

    t += 33;
    const InteropVector &locked = INTEROP_VECTORS[1];  /* climbing, locked */
    TEST_ASSERT_TRUE(fs.on_packet(locked.bytes, sizeof(locked.bytes), t));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_STATE_FLYING, fs.state());
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 45.0f, fs.setpoint().yaw_rate_dps);
    TEST_ASSERT_TRUE(fs.setpoint().locked);

    t += 33;
    const InteropVector &fail = INTEROP_VECTORS[2];    /* target lost      */
    TEST_ASSERT_TRUE(fs.on_packet(fail.bytes, sizeof(fail.bytes), t));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_STATE_FAILSAFE, fs.state());
    TEST_ASSERT_EQUAL_FLOAT(0.0f, fs.setpoint().yaw_rate_dps);

    t += 33;
    const InteropVector &off = INTEROP_VECTORS[3];     /* deadman released */
    TEST_ASSERT_TRUE(fs.on_packet(off.bytes, sizeof(off.bytes), t));
    TEST_ASSERT_FALSE(fs.motors_enabled());

    TEST_ASSERT_EQUAL_UINT32(4, fs.accepted());
    TEST_ASSERT_EQUAL_UINT32(0, fs.rejected());
}

void test_python_extremes_are_clamped_not_obeyed(void)
{
    /* The vision stack clamps before sending, but the firmware must not rely
     * on that: a hostile or buggy sender is the same as a corrupted one. */
    FlightState fs;
    fs.sensors_ready();
    const InteropVector &ext = INTEROP_VECTORS[5];     /* 900 deg, 9000 dps */
    TEST_ASSERT_TRUE(fs.on_packet(ext.bytes, sizeof(ext.bytes), 1000));
    TEST_ASSERT_TRUE(fabsf(fs.setpoint().roll_deg) <= 25.001f);
    TEST_ASSERT_TRUE(fabsf(fs.setpoint().pitch_deg) <= 25.001f);
    TEST_ASSERT_TRUE(fabsf(fs.setpoint().yaw_rate_dps) <= 180.001f);
}

void test_a_duplicate_command_is_not_reapplied(void)
{
    /* The Python link sends each command several times so a burst of WiFi
     * loss cannot gap it. A non-strict sequence comparison would treat every
     * copy as fresh and re-apply the same setpoint, which was a real bug
     * here until redundancy exposed it. */
    FlightState fs;
    fs.sensors_ready();
    const InteropVector &v = INTEROP_VECTORS[0];

    TEST_ASSERT_TRUE(fs.on_packet(v.bytes, sizeof(v.bytes), 1000));
    for (int i = 0; i < 4; i++)
        TEST_ASSERT_FALSE(fs.on_packet(v.bytes, sizeof(v.bytes), 1000 + i));

    TEST_ASSERT_EQUAL_UINT32(1, fs.accepted());
    TEST_ASSERT_EQUAL_UINT32(4, fs.stale());
}

void test_corrupting_a_python_packet_is_caught(void)
{
    for (int i = 0; i < INTEROP_VECTOR_COUNT; i++) {
        const InteropVector &v = INTEROP_VECTORS[i];
        for (size_t b = 0; b < sizeof(v.bytes); b++) {
            uint8_t buf[sizeof(pursuit_cmd_t)];
            std::memcpy(buf, v.bytes, sizeof(buf));
            buf[b] ^= 0x40;
            TEST_ASSERT_FALSE_MESSAGE(pursuit_cmd_valid(buf, sizeof(buf)),
                                      v.name);
        }
    }
}

/* The companion path, as main_companion.cpp's read_command() feeds it: laptop datagrams on Wi-Fi, framed onboard
 * commands on the UART, the arbiter in front of the companion. */
struct CompanionRig {
    Companion comp;
    CommandArbiter arb;
    UartDeframer de;
    uint32_t now = 1000;
    bool accepted = false;

    static CompanionConfig cfg()
    {
        CompanionConfig c;
        c.boot_latched = false;     /* past the post-reset latch; the latch has its own tests */
        c.shield.side_speed_ms = 100.0f;   /* the stick values are the commands (the shield: test_companion) */
        return c;
    }
    CompanionRig() : comp(cfg()) {}

    /* Betaflight armed, MSP OVERRIDE on, answering; a healthy cell; a clear room for the range sensors (test
     * numbers: nearest return 4 m, guaranteed ranges 3 m and 0.8 m). */
    static CompanionInput base(float height_m, bool valid = true)
    {
        CompanionInput in{};
        in.range_m = height_m;
        in.range_valid = valid;
        in.range_new = valid;
        in.att_valid = true;
        in.fc_armed = true;
        in.fc_override_on = true;
        in.fc_alive = true;
        in.fc_disarmed_seen = true;
        in.vbat = 3.9f;
        in.tof.front.state = SECTOR_STREAMING;
        in.tof.front.d_m = 4.0f;
        in.tof.front.guard_m = 3.0f;
        in.tof.rear.state = SECTOR_STREAMING;
        in.tof.rear.d_m = 4.0f;
        in.tof.rear.guard_m = 0.8f;
        return in;
    }

    CompanionOutput wifi(const pursuit_cmd_t &c, CompanionInput in)
    {
        ArbEvent ev;
        accepted = arb.offer(SRC_WIFI, c, now, comp.mode(), ev);
        in.new_cmd = accepted;
        in.cmd = c;
        in.cmd_source = (uint8_t)arb.active();
        now += 20;
        return comp.step(in, 0.02f);
    }

    CompanionOutput packet(const InteropVector &v, float height_m)
    {
        TEST_ASSERT_TRUE_MESSAGE(pursuit_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
        pursuit_cmd_t c;
        std::memcpy(&c, v.bytes, sizeof(c));
        return wifi(c, base(height_m));
    }

    /* One UART frame's bytes through the receiver; the onboard command it carries (if any) to the arbiter. */
    CompanionOutput uart(const uint8_t *frame, size_t n, CompanionInput in)
    {
        accepted = false;
        for (size_t i = 0; i < n; i++) {
            pursuit_onboard_cmd_t oc;
            if (!de.feed(frame[i]) || !de.onboard_command(oc)) continue;
            ArbEvent ev;
            const pursuit_cmd_t c = onboard_cmd_to_link(oc);
            accepted = arb.offer(SRC_UART, c, now, comp.mode(), ev);
            if (accepted) {
                in.new_cmd = true;
                in.cmd = c;
                in.cmd_has_frame = true;
                in.cmd_frame_age_ms = pursuit_onboard_frame_age_ms(&oc);
                in.cmd_frame = oc.frame;
            }
        }
        in.cmd_source = (uint8_t)arb.active();
        now += 20;
        return comp.step(in, 0.02f);
    }

    /* Into the air the only way there is: the pilot's ARM edge on the floor, the idle second and the ramp to its cap,
     * the hand-over at 0.12 m and a 1 m/s climb to h, under armed altitude-hold commands from one source whose
     * sequence numbers come before the vectors' (just under the wrap, so the vectors' 1 or 101 onward are newer). */
    CompanionOutput take_off(CmdSource s, float h)
    {
        uint32_t seq = 0xFFFFFF00u;
        uint32_t frame = 1000;
        auto send = [&](CompanionInput in) {
            if (s == SRC_WIFI) {
                pursuit_cmd_t c{};
                c.magic = PURSUIT_CMD_MAGIC;
                c.version = PURSUIT_PROTOCOL_VERSION;
                c.flags = PURSUIT_FLAG_ARMED | PURSUIT_FLAG_ALT_HOLD;
                c.seq = seq++;
                c.t_ms = now;
                c.alt_sp = h;
                c.crc = pursuit_crc16((const uint8_t *)&c, sizeof(c) - 2);
                return wifi(c, in);
            }
            pursuit_onboard_cmd_t o{};
            o.flags = PURSUIT_FLAG_ARMED | PURSUIT_FLAG_ALT_HOLD;
            o.seq = seq++;
            o.t_ms = now + 50000u;
            o.exposure_ms = o.t_ms - 40u;
            o.frame = frame++;
            o.alt_sp = h;
            pursuit_onboard_cmd_seal(&o);
            uint8_t f[UART_MAX_FRAME];
            const size_t n = uart_frame_encode(0, &o, (uint8_t)sizeof(o), f, sizeof(f));
            return uart(f, n, in);
        };
        CompanionInput off = base(0.0f, false);
        off.fc_armed = false;
        off.fc_disarmed = true;
        send(off);
        CompanionOutput o = send(base(0.0f, false));
        TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
        float prev = -1.0f;
        for (int i = 0; i < 300 && !(o.throttle > 0.0f && o.throttle == prev); i++) {
            prev = o.throttle;
            o = send(base(0.0f, false));
        }
        for (float r = 0.12f; r < h; r += 0.02f) send(base(r));
        for (int i = 0; i < 25; i++) o = send(base(h));
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        return o;
    }
};

void test_a_real_session_drives_the_companion(void)
{
    CompanionRig r;
    r.take_off(SRC_WIFI, 1.0f);                                /* the pilot's ARM edge first: the only take-off */
    CompanionOutput o = r.packet(INTEROP_VECTORS[0], 1.2f);   /* armed, alt hold */
    TEST_ASSERT_TRUE(r.accepted);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_TRUE(o.stream);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[3]);

    o = r.packet(INTEROP_VECTORS[1], 1.4f);                   /* locked: roll 1.5, pitch -2.25, yaw 45 */
    TEST_ASSERT_TRUE(r.accepted);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1530, o.ch[0]);                  /* 1500 + 500 x 1.5 / 25 */
    TEST_ASSERT_EQUAL_UINT16(1455, o.ch[1]);                  /* 1500 - 500 x 2.25 / 25 */
    TEST_ASSERT_EQUAL_UINT16(1613, o.ch[3]);                  /* 1500 + 500 x 45 / 200 */

    o = r.packet(INTEROP_VECTORS[1], 1.4f);                   /* the link's redundant copy */
    TEST_ASSERT_FALSE(r.accepted);                            /* same seq: not a new command */
    TEST_ASSERT_EQUAL_UINT16(1530, o.ch[0]);

    o = r.packet(INTEROP_VECTORS[2], 1.4f);                   /* target lost: vision FAILSAFE */
    TEST_ASSERT_TRUE(r.accepted);
    TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1500, o.ch[3]);

    o = r.packet(INTEROP_VECTORS[3], 1.4f);                   /* deadman released: a landing, never a cut */
    TEST_ASSERT_TRUE(r.accepted);
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
    TEST_ASSERT_TRUE(o.throttle >= 0.15f);

    o = r.packet(INTEROP_VECTORS[5], 1.4f);                   /* re-armed with 900 deg, 9000 deg/s: the envelope */
    TEST_ASSERT_TRUE(r.accepted);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    TEST_ASSERT_EQUAL_UINT16(1740, o.ch[0]);                  /* 12 deg */
    TEST_ASSERT_EQUAL_UINT16(1260, o.ch[1]);
    TEST_ASSERT_EQUAL_UINT16(1615, o.ch[3]);                  /* 46 deg/s */
}

/* ======================= onboard link (protocol version 3) =======================
 *
 * The MaixCAM's commands and the companion's telemetry and ToF frames. Commands are packed in Python and parsed
 * here; telemetry and ToF frames go the other way in flight, so for those the C side packs the same values with the
 * header's own helpers and must produce exactly the bytes protocol.py did (which its pytest suite decodes). */

static const OnboardCmdVector &cmd_vector(const char *name)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++)
        if (std::strcmp(ONBOARD_CMD_VECTORS[i].name, name) == 0) return ONBOARD_CMD_VECTORS[i];
    TEST_FAIL_MESSAGE(name);
    return ONBOARD_CMD_VECTORS[0];
}

static void fill_onboard_cmd(const OnboardCmdVector &v, pursuit_onboard_cmd_t &c)
{
    std::memset(&c, 0, sizeof(c));
    c.flags = v.flags;
    c.seq = v.seq;
    c.t_ms = v.t_ms;
    c.exposure_ms = v.exposure_ms;
    c.frame = v.frame_no;
    c.roll = v.roll;
    c.pitch = v.pitch;
    c.yaw_rate = v.yaw_rate;
    c.alt_sp = v.alt_sp;
    c.light = v.light;
    c.light_r = v.light_r;
    c.light_g = v.light_g;
    c.light_b = v.light_b;
    pursuit_onboard_cmd_seal(&c);
}

static void fill_onboard_telem(const OnboardTelemVector &v, pursuit_onboard_telem_t &t)
{
    std::memset(&t, 0, sizeof(t));
    t.mode = v.mode;
    t.seq = v.seq;
    t.clock_ms = v.clock_ms;
    t.echo_t_ms = v.echo_t_ms;
    t.echo_age_ms = v.echo_age_ms;
    t.reason = v.reason;
    t.height_mm = pursuit_milli_i16(v.height_m);
    t.vz_mms = pursuit_milli_i16(v.vz_mps);
    t.vx_mms = pursuit_milli_i16(v.vx_mps);
    t.vy_mms = pursuit_milli_i16(v.vy_mps);
    t.roll_cdeg = pursuit_centi_i16(v.roll_deg);
    t.pitch_cdeg = pursuit_centi_i16(v.pitch_deg);
    t.yaw_cdeg = pursuit_heading_cdeg(v.yaw_deg);
    t.vbat_mv = pursuit_milli_u16(v.vbat_v);
    t.ibat_ca = pursuit_centi_i16(v.ibat_a);
    t.throttle_pm = pursuit_permille(v.throttle);
    t.range_mm = pursuit_milli_u16(v.range_m);
    t.front = pursuit_zone_word(v.front_state, v.front_mm);
    t.rear = pursuit_zone_word(v.rear_state, v.rear_mm);
    t.status = v.status;
    t.shield = v.shield;
    t.source = v.source;
    t.light = v.light;
    t.temp_c = v.temp_c;
    t.lq = v.lq;
    t.land_in_ds = pursuit_land_in_ds(v.land_in_s);
    t.fc_hz = v.fc_hz;
    pursuit_onboard_telem_seal(&t);
}

static void fill_tof(const TofVector &v, pursuit_tof_t &f)
{
    std::memset(&f, 0, sizeof(f));
    f.flags = v.flags;
    f.seq = v.seq;
    f.clock_ms = v.clock_ms;
    f.front_guard_mm = v.front_guard_mm;
    f.rear_guard_mm = v.rear_guard_mm;
    f.front_ambient = v.front_ambient;
    f.rear_ambient = v.rear_ambient;
    f.rear = pursuit_zone_word(v.rear_state, v.rear_mm);
    f.i2c_errors = v.i2c_errors;
    for (uint32_t i = 0; i < PURSUIT_TOF_ZONES; i++) f.front[i] = pursuit_zone_word(v.state[i], v.mm[i]);
    pursuit_tof_seal(&f);
}

void test_onboard_sizes_match_the_frame_lengths(void)
{
    TEST_ASSERT_EQUAL_UINT32(42, sizeof(pursuit_onboard_cmd_t));
    TEST_ASSERT_EQUAL_UINT32(55, sizeof(pursuit_onboard_telem_t));
    TEST_ASSERT_EQUAL_UINT32(58, sizeof(pursuit_tof_t));          /* 4 x 4 zones: 26 bytes of header and CRC, 32 of zones */
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ONBOARD_CMD_LEN, sizeof(pursuit_onboard_cmd_t));
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ONBOARD_TELEM_LEN, sizeof(pursuit_onboard_telem_t));
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_TOF_LEN, sizeof(pursuit_tof_t));
    TEST_ASSERT_EQUAL_UINT32(sizeof(ONBOARD_CMD_VECTORS[0].bytes), sizeof(pursuit_onboard_cmd_t));
    TEST_ASSERT_EQUAL_UINT32(sizeof(ONBOARD_TELEM_VECTORS[0].bytes), sizeof(pursuit_onboard_telem_t));
    TEST_ASSERT_EQUAL_UINT32(sizeof(TOF_VECTORS[0].bytes), sizeof(pursuit_tof_t));
}

void test_onboard_commands_pass_firmware_validation(void)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        TEST_ASSERT_TRUE_MESSAGE(pursuit_onboard_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
    }
}

void test_onboard_command_fields_survive_the_crossing(void)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        pursuit_onboard_cmd_t c;
        std::memcpy(&c, v.bytes, sizeof(c));
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(PURSUIT_CMD_MAGIC, c.magic, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(PURSUIT_ONBOARD_VERSION, c.version, v.name);
        TEST_ASSERT_EQUAL_HEX8_MESSAGE(v.flags, c.flags, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.seq, c.seq, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.t_ms, c.t_ms, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.exposure_ms, c.exposure_ms, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.frame_no, c.frame, v.name);
        /* the vector's literals are the exact float32 values Python put on the wire: compare bits, not values */
        const float got[4] = {c.roll, c.pitch, c.yaw_rate, c.alt_sp};
        const float want[4] = {v.roll, v.pitch, v.yaw_rate, v.alt_sp};
        TEST_ASSERT_EQUAL_MEMORY_MESSAGE(want, got, sizeof(want), v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light, c.light, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light_r, c.light_r, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light_g, c.light_g, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light_b, c.light_b, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.age_ms, pursuit_onboard_frame_age_ms(&c), v.name);
    }
}

void test_c_seals_the_same_onboard_command_bytes_as_python(void)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        pursuit_onboard_cmd_t c;
        fill_onboard_cmd(v, c);
        TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(v.bytes, (const uint8_t *)&c, sizeof(c), v.name);
    }
}

void test_onboard_frame_age_and_gesture_flags(void)
{
    /* Hand-written expectations, not copied from the generator. */
    TEST_ASSERT_EQUAL_UINT32(45, cmd_vector("follow_locked").age_ms);
    pursuit_onboard_cmd_t c;
    std::memcpy(&c, cmd_vector("stale_frame").bytes, sizeof(c));
    TEST_ASSERT_EQUAL_UINT32(180, pursuit_onboard_frame_age_ms(&c));
    TEST_ASSERT_TRUE(pursuit_onboard_frame_age_ms(&c) > PURSUIT_FRAME_AGE_MAX_MS);   /* well formed, but a frozen frame */
    std::memcpy(&c, cmd_vector("clock_wrap").bytes, sizeof(c));
    TEST_ASSERT_EQUAL_UINT32(36, pursuit_onboard_frame_age_ms(&c));                 /* across the MaixCAM clock wrap */
    TEST_ASSERT_EQUAL_UINT32(0xFFFFFFFFu, c.frame);
    std::memcpy(&c, cmd_vector("land_gesture").bytes, sizeof(c));
    TEST_ASSERT_TRUE(c.flags & PURSUIT_FLAG_REQ_LAND);
    TEST_ASSERT_TRUE(c.flags & PURSUIT_FLAG_REQ_HOLD);                                /* both sent: LAND wins */
    std::memcpy(&c, cmd_vector("hold_gesture").bytes, sizeof(c));
    TEST_ASSERT_EQUAL_HEX8(PURSUIT_FLAG_ARMED | PURSUIT_FLAG_ALT_HOLD | PURSUIT_FLAG_LOCKED | PURSUIT_FLAG_REQ_HOLD,
                           c.flags);
    std::memcpy(&c, cmd_vector("released").bytes, sizeof(c));
    TEST_ASSERT_EQUAL_HEX8(PURSUIT_FLAG_ALT_HOLD, c.flags);                            /* no ARM: the companion lands */
}

void test_c_packs_the_same_telemetry_bytes_as_python(void)
{
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; i++) {
        const OnboardTelemVector &v = ONBOARD_TELEM_VECTORS[i];
        pursuit_onboard_telem_t t;
        fill_onboard_telem(v, t);
        TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(v.bytes, (const uint8_t *)&t, sizeof(t), v.name);
        TEST_ASSERT_TRUE_MESSAGE(pursuit_onboard_telem_valid(v.bytes, sizeof(v.bytes)), v.name);
    }
}

void test_python_telemetry_reads_as_the_wire_integers(void)
{
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; i++) {
        const OnboardTelemVector &v = ONBOARD_TELEM_VECTORS[i];
        pursuit_onboard_telem_t t;
        std::memcpy(&t, v.bytes, sizeof(t));
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(PURSUIT_TELEM_MAGIC, t.magic, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(PURSUIT_ONBOARD_VERSION, t.version, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.mode, t.mode, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.seq, t.seq, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.clock_ms, t.clock_ms, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.echo_t_ms, t.echo_t_ms, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.echo_age_ms, t.echo_age_ms, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.reason, t.reason, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.height_mm, t.height_mm, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.vz_mms, t.vz_mms, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.vx_mms, t.vx_mms, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.vy_mms, t.vy_mms, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.roll_cdeg, t.roll_cdeg, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.pitch_cdeg, t.pitch_cdeg, v.name);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(v.yaw_cdeg, t.yaw_cdeg, v.name);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(v.vbat_mv, t.vbat_mv, v.name);
        TEST_ASSERT_EQUAL_INT16_MESSAGE(v.ibat_ca, t.ibat_ca, v.name);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(v.throttle_pm, t.throttle_pm, v.name);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(v.range_mm, t.range_mm, v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.front_state, pursuit_zone_state(t.front), v.name);
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.rear_state, pursuit_zone_state(t.rear), v.name);
        TEST_ASSERT_EQUAL_HEX16_MESSAGE(v.status, t.status, v.name);
        TEST_ASSERT_EQUAL_HEX8_MESSAGE(v.shield, t.shield, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.source, t.source, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light, t.light, v.name);
        TEST_ASSERT_EQUAL_INT8_MESSAGE(v.temp_c, t.temp_c, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.lq, t.lq, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.land_in_ds, t.land_in_ds, v.name);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.fc_hz, t.fc_hz, v.name);
    }
}

void test_telemetry_saturates_rather_than_wraps(void)
{
    /* Hand-written: the "saturating" vector holds 40 m, -50 m/s, 400 deg, 70 V, -400 A, throttle 1.7 and 80 m. */
    const OnboardTelemVector *s = nullptr;
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; i++)
        if (std::strcmp(ONBOARD_TELEM_VECTORS[i].name, "saturating") == 0) s = &ONBOARD_TELEM_VECTORS[i];
    TEST_ASSERT_NOT_NULL(s);
    pursuit_onboard_telem_t t;
    std::memcpy(&t, s->bytes, sizeof(t));
    TEST_ASSERT_EQUAL_INT16(32767, t.height_mm);
    TEST_ASSERT_EQUAL_INT16(-32768, t.vz_mms);
    TEST_ASSERT_EQUAL_INT16(32767, t.roll_cdeg);
    TEST_ASSERT_EQUAL_INT16(-32768, t.pitch_cdeg);
    TEST_ASSERT_EQUAL_UINT16(27000, t.yaw_cdeg);                                       /* -90 deg wraps to 270 */
    TEST_ASSERT_EQUAL_UINT16(65535, t.vbat_mv);
    TEST_ASSERT_EQUAL_INT16(-32768, t.ibat_ca);
    TEST_ASSERT_EQUAL_UINT16(1000, t.throttle_pm);
    TEST_ASSERT_EQUAL_UINT16(65535, t.range_mm);
    TEST_ASSERT_EQUAL_UINT8(254, t.land_in_ds);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LQ_UNKNOWN, t.lq);
    TEST_ASSERT_EQUAL_INT8(PURSUIT_TEMP_UNKNOWN, t.temp_c);
}

void test_quantisers_round_saturate_and_refuse_nan(void)
{
    TEST_ASSERT_EQUAL_INT16(3, pursuit_q_i16(2.5f));                  /* halves away from zero, as lroundf */
    TEST_ASSERT_EQUAL_INT16(-3, pursuit_q_i16(-2.5f));
    TEST_ASSERT_EQUAL_INT16(0, pursuit_q_i16(0.49999997f));
    TEST_ASSERT_EQUAL_INT16(0, pursuit_q_i16(NAN));                    /* the ST_* bit says it is not a value */
    TEST_ASSERT_EQUAL_INT16(32767, pursuit_q_i16(INFINITY));
    TEST_ASSERT_EQUAL_INT16(-32768, pursuit_q_i16(-INFINITY));
    TEST_ASSERT_EQUAL_INT16(-32768, pursuit_q_i16(-32767.5f));
    TEST_ASSERT_EQUAL_UINT16(0, pursuit_q_u16(-1.0f));
    TEST_ASSERT_EQUAL_UINT16(65535, pursuit_q_u16(70000.0f));
    TEST_ASSERT_EQUAL_UINT8(255, pursuit_q_u8(254.5f));
    TEST_ASSERT_EQUAL_UINT8(255, pursuit_q_u8(1000.0f));
    TEST_ASSERT_EQUAL_INT16(610, pursuit_milli_i16(0.61f));
    TEST_ASSERT_EQUAL_INT16(-13, pursuit_centi_i16(-0.125f));
    TEST_ASSERT_EQUAL_UINT16(1000, pursuit_permille(1.7f));
    TEST_ASSERT_EQUAL_UINT16(0, pursuit_permille(-0.2f));
    TEST_ASSERT_EQUAL_UINT16(27000, pursuit_heading_cdeg(-90.0f));
    TEST_ASSERT_EQUAL_UINT16(500, pursuit_heading_cdeg(725.0f));
    TEST_ASSERT_EQUAL_UINT16(0, pursuit_heading_cdeg(359.996f));      /* 35999.6 rounds to a full turn */
    TEST_ASSERT_EQUAL_UINT16(0, pursuit_heading_cdeg(NAN));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LAND_IN_NONE, pursuit_land_in_ds(NAN));
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LAND_IN_NONE, pursuit_land_in_ds(-1.0f));
    TEST_ASSERT_EQUAL_UINT8(16, pursuit_land_in_ds(1.6f));
    TEST_ASSERT_EQUAL_UINT8(254, pursuit_land_in_ds(99.0f));
}

void test_zone_words_pack_state_above_millimetres(void)
{
    TEST_ASSERT_EQUAL_HEX16(3020, pursuit_zone_word(PURSUIT_ZONE_VALID, 3020));
    TEST_ASSERT_EQUAL_HEX16((1u << 13) | 2600u, pursuit_zone_word(PURSUIT_ZONE_NO_RETURN, 2600));
    TEST_ASSERT_EQUAL_HEX16(0xC000, pursuit_zone_word(PURSUIT_ZONE_ABSENT, 0));
    TEST_ASSERT_EQUAL_HEX16(8191, pursuit_zone_word(PURSUIT_ZONE_VALID, 9000));        /* saturates */
    const uint16_t w = pursuit_zone_word(PURSUIT_ZONE_INVALID, 3480);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_INVALID, pursuit_zone_state(w));
    TEST_ASSERT_EQUAL_UINT32(3480, pursuit_zone_mm(w));
}

void test_c_packs_the_same_tof_frames_as_python(void)
{
    for (int i = 0; i < TOF_VECTOR_COUNT; i++) {
        const TofVector &v = TOF_VECTORS[i];
        pursuit_tof_t f;
        fill_tof(v, f);
        TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(v.bytes, (const uint8_t *)&f, sizeof(f), v.name);
        TEST_ASSERT_TRUE_MESSAGE(pursuit_tof_valid(v.bytes, sizeof(v.bytes)), v.name);
    }
}

void test_tof_zone_order_is_row_major_from_the_top_left(void)
{
    /* Hand-written, from the "room_person" picture on the 4 x 4 grid: the person in the middle two columns of rows 1
     * and 2, the top row counted at the dark guaranteed range (1900 mm inner, 1800 mm in the corner), the floor in the
     * bottom row with the guard zones masked in its corners, the top-left zone a wrap-around reading saturated at
     * 8191. */
    pursuit_tof_t f;
    std::memcpy(&f, TOF_VECTORS[0].bytes, sizeof(f));
    TEST_ASSERT_EQUAL_STRING("room_person", TOF_VECTORS[0].name);
    TEST_ASSERT_EQUAL_UINT32(4, PURSUIT_TOF_COLS);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_VALID, 3015), f.front[1 * 4 + 1]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_VALID, 3020), f.front[2 * 4 + 2]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_VALID, 3921), f.front[2 * 4 + 3]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_INVALID, 3480), f.front[1 * 4 + 3]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_FLOOR, 1430), f.front[3 * 4 + 1]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_MASKED, 45), f.front[3 * 4 + 0]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_MASKED, 47), f.front[3 * 4 + 3]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_INVALID, 8191), f.front[0]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_NO_RETURN, 1900), f.front[1]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_NO_RETURN, 1800), f.front[3]);
    TEST_ASSERT_EQUAL_HEX16(pursuit_zone_word(PURSUIT_ZONE_ABSENT, 0), f.rear);
    TEST_ASSERT_EQUAL_UINT16(1800, f.front_guard_mm);
    TEST_ASSERT_EQUAL_HEX8(PURSUIT_TOF_FRONT_NEW | PURSUIT_TOF_FLOOR_MASKED, f.flags);
}

void test_corrupting_an_onboard_packet_is_caught(void)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        for (size_t b = 0; b < sizeof(v.bytes); b++) {
            uint8_t buf[sizeof(v.bytes)];
            std::memcpy(buf, v.bytes, sizeof(buf));
            buf[b] ^= 0x40;
            TEST_ASSERT_FALSE_MESSAGE(pursuit_onboard_cmd_valid(buf, sizeof(buf)), v.name);
        }
    }
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; i++) {
        const OnboardTelemVector &v = ONBOARD_TELEM_VECTORS[i];
        for (size_t b = 0; b < sizeof(v.bytes); b++) {
            uint8_t buf[sizeof(v.bytes)];
            std::memcpy(buf, v.bytes, sizeof(buf));
            buf[b] ^= 0x40;
            TEST_ASSERT_FALSE_MESSAGE(pursuit_onboard_telem_valid(buf, sizeof(buf)), v.name);
        }
    }
    for (int i = 0; i < TOF_VECTOR_COUNT; i++) {
        const TofVector &v = TOF_VECTORS[i];
        for (size_t b = 0; b < sizeof(v.bytes); b++) {
            uint8_t buf[sizeof(v.bytes)];
            std::memcpy(buf, v.bytes, sizeof(buf));
            buf[b] ^= 0x40;
            TEST_ASSERT_FALSE_MESSAGE(pursuit_tof_valid(buf, sizeof(buf)), v.name);
        }
    }
}

template <typename T> static int resealed_ok(T copy, int (*valid)(const uint8_t *, uint32_t), void (*seal)(T *))
{
    seal(&copy);
    return valid((const uint8_t *)&copy, sizeof(copy));
}

void test_onboard_validators_refuse_unknown_codes(void)
{
    /* Each edit is resealed with a correct CRC: what refuses it is the code check, not the CRC. */
    pursuit_onboard_cmd_t c;
    std::memcpy(&c, ONBOARD_CMD_VECTORS[0].bytes, sizeof(c));
    TEST_ASSERT_TRUE(resealed_ok(c, pursuit_onboard_cmd_valid, pursuit_onboard_cmd_seal));
    pursuit_onboard_cmd_t m = c;
    m.flags |= 0x40;
    TEST_ASSERT_FALSE(resealed_ok(m, pursuit_onboard_cmd_valid, pursuit_onboard_cmd_seal));
    m = c;
    m.flags |= 0x80;
    TEST_ASSERT_FALSE(resealed_ok(m, pursuit_onboard_cmd_valid, pursuit_onboard_cmd_seal));
    m = c;
    m.light = PURSUIT_LIGHT_PILOT + 1;
    TEST_ASSERT_FALSE(resealed_ok(m, pursuit_onboard_cmd_valid, pursuit_onboard_cmd_seal));
    m = c;
    m.exposure_ms = m.t_ms + 1u;                                              /* exposed after it was sent */
    TEST_ASSERT_FALSE(resealed_ok(m, pursuit_onboard_cmd_valid, pursuit_onboard_cmd_seal));
    m = c;
    m.roll = NAN;
    TEST_ASSERT_FALSE(resealed_ok(m, pursuit_onboard_cmd_valid, pursuit_onboard_cmd_seal));
    m = c;
    m.version = PURSUIT_PROTOCOL_VERSION;                                     /* a laptop version byte */
    m.crc = pursuit_crc16((const uint8_t *)&m, sizeof(m) - 2);
    TEST_ASSERT_FALSE(pursuit_onboard_cmd_valid((const uint8_t *)&m, sizeof(m)));

    pursuit_onboard_telem_t t;
    std::memcpy(&t, ONBOARD_TELEM_VECTORS[0].bytes, sizeof(t));
    TEST_ASSERT_TRUE(resealed_ok(t, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    pursuit_onboard_telem_t u = t;
    u.mode = PURSUIT_MODE_COUNT;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.reason = PURSUIT_REASON_COUNT;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.source = PURSUIT_SRC_UART + 1;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.light = PURSUIT_SHOW_HANDBACK + 1;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.yaw_cdeg = 36000;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.throttle_pm = 1001;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.lq = 101;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.lq = PURSUIT_LQ_UNKNOWN;
    TEST_ASSERT_TRUE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.front = (uint16_t)((PURSUIT_ZONE_RESERVED << 13) | 100u);
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));
    u = t;
    u.rear = 0xFFFF;
    TEST_ASSERT_FALSE(resealed_ok(u, pursuit_onboard_telem_valid, pursuit_onboard_telem_seal));

    pursuit_tof_t f;
    std::memcpy(&f, TOF_VECTORS[0].bytes, sizeof(f));
    TEST_ASSERT_TRUE(resealed_ok(f, pursuit_tof_valid, pursuit_tof_seal));
    pursuit_tof_t g = f;
    g.flags |= 0x08;
    TEST_ASSERT_FALSE(resealed_ok(g, pursuit_tof_valid, pursuit_tof_seal));
    g = f;
    g.rear = 0xE000;
    TEST_ASSERT_FALSE(resealed_ok(g, pursuit_tof_valid, pursuit_tof_seal));
    g = f;
    g.front[PURSUIT_TOF_ZONES - 1] = (uint16_t)((PURSUIT_ZONE_RESERVED << 13) | 5u);
    TEST_ASSERT_FALSE(resealed_ok(g, pursuit_tof_valid, pursuit_tof_seal));
}

void test_onboard_and_laptop_packets_never_cross(void)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        TEST_ASSERT_FALSE_MESSAGE(pursuit_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
        TEST_ASSERT_FALSE_MESSAGE(pursuit_onboard_telem_valid(v.bytes, sizeof(v.bytes)), v.name);
        TEST_ASSERT_FALSE_MESSAGE(pursuit_tof_valid(v.bytes, sizeof(v.bytes)), v.name);
    }
    for (int i = 0; i < INTEROP_VECTOR_COUNT; i++) {
        const InteropVector &v = INTEROP_VECTORS[i];
        TEST_ASSERT_FALSE_MESSAGE(pursuit_onboard_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
        /* the same laptop command padded to the onboard length still fails: wrong version and CRC */
        uint8_t padded[sizeof(pursuit_onboard_cmd_t)] = {0};
        std::memcpy(padded, v.bytes, sizeof(v.bytes));
        TEST_ASSERT_FALSE_MESSAGE(pursuit_onboard_cmd_valid(padded, sizeof(padded)), v.name);
    }
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; i++) {
        const OnboardTelemVector &v = ONBOARD_TELEM_VECTORS[i];
        TEST_ASSERT_FALSE_MESSAGE(pursuit_onboard_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
        TEST_ASSERT_FALSE_MESSAGE(pursuit_cmd_valid(v.bytes, sizeof(v.bytes)), v.name);
    }
}

/* The MaixCAM's own frames (protocol.py's bytes) through the companion's UART path: the receiver, the conversion
 * with the camera frame, the arbiter, Companion::step. Three short sessions, each from the floor by the pilot's ARM
 * edge, because a committed landing ends a session. */
static const OnboardCmdVector &cmd_vec(const char *name)
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; i++)
        if (std::strcmp(ONBOARD_CMD_VECTORS[i].name, name) == 0) return ONBOARD_CMD_VECTORS[i];
    TEST_FAIL_MESSAGE(name);
    return ONBOARD_CMD_VECTORS[0];
}

static CompanionOutput board(CompanionRig &r, const char *name, float h = 0.8f)
{
    const OnboardCmdVector &v = cmd_vec(name);
    const CompanionOutput o = r.uart(v.frame, sizeof(v.frame), CompanionRig::base(h));
    TEST_ASSERT_TRUE_MESSAGE(r.accepted, name);
    return o;
}

void test_an_onboard_session_drives_the_companion(void)
{
    {   /* following, a gesture HOLD, then a gesture LAND: committed */
        CompanionRig r;
        r.take_off(SRC_UART, 0.8f);
        CompanionOutput o = board(r, "follow_locked");             /* roll 1.5, pitch -2.25, yaw 45, frame 45 ms old */
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        TEST_ASSERT_EQUAL_UINT16(1530, o.ch[0]);
        TEST_ASSERT_EQUAL_UINT16(1455, o.ch[1]);
        TEST_ASSERT_EQUAL_UINT16(1613, o.ch[3]);
        TEST_ASSERT_EQUAL_UINT8(SRC_UART, r.arb.active());
        o = board(r, "searching");
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        o = board(r, "hold_gesture");
        TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_HOLD_REQUESTED, o.reason);
        o = board(r, "land_gesture");                              /* LAND and HOLD both set: LAND wins */
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_LAND_REQUESTED, o.reason);
        o = board(r, "target_lost");
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);             /* committed */
    }
    {   /* the target lost, then a frame 180 ms old: a HOLD either way, never a follow on a frozen pipeline */
        CompanionRig r;
        r.take_off(SRC_UART, 0.8f);
        board(r, "follow_locked");
        CompanionOutput o = board(r, "target_lost");
        TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
        o = board(r, "stale_frame");                               /* roll 2, pitch 3 asked, but the frame is stale */
        TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
        TEST_ASSERT_EQUAL_UINT8(PURSUIT_REASON_FRAME_STALE, o.reason);
        TEST_ASSERT_EQUAL_UINT16(1500, o.ch[0]);
    }
    {   /* across the MaixCAM clock wrap; released (a landing, never a cut); armed again with extreme values */
        CompanionRig r;
        r.take_off(SRC_UART, 0.8f);
        board(r, "follow_locked");
        CompanionOutput o = board(r, "clock_wrap");                /* 36 ms old across the wrap: fresh */
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        o = board(r, "released");
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
        TEST_ASSERT_TRUE(o.throttle >= 0.15f);
        o = board(r, "extreme");                                   /* 900 deg, 9000 deg/s, 50 m: the envelope */
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        TEST_ASSERT_EQUAL_UINT16(1740, o.ch[0]);
        TEST_ASSERT_EQUAL_UINT16(1260, o.ch[1]);
        TEST_ASSERT_EQUAL_UINT16(1615, o.ch[3]);
    }
}

/* The companion's own telemetry builder (uart_frame.cpp onboard_telem_build), fed what each vector says the companion
 * holds, packs exactly the bytes protocol.py did. The builder sends 0 in every field whose validity bit is clear; the
 * "saturating" vector carries saturated values with those bits clear (it exercises the quantisers), so it is the one
 * vector the companion could never send and is left out. */
static bool consistent_with_the_validity_bits(const OnboardTelemVector &v)
{
    if (!(v.status & PURSUIT_ST_HEIGHT_VALID) && (v.height_mm || v.vz_mms)) return false;
    if (!(v.status & PURSUIT_ST_FLOW_VALID) && (v.vx_mms || v.vy_mms)) return false;
    if (!(v.status & PURSUIT_ST_ATT_VALID) && (v.roll_cdeg || v.pitch_cdeg || v.yaw_cdeg)) return false;
    if (!(v.status & PURSUIT_ST_VBAT_VALID) && (v.vbat_mv || v.ibat_ca)) return false;
    return true;
}

void test_the_companions_builder_packs_pythons_telemetry_bytes(void)
{
    int compared = 0;
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; i++) {
        const OnboardTelemVector &v = ONBOARD_TELEM_VECTORS[i];
        if (!consistent_with_the_validity_bits(v)) {
            TEST_ASSERT_EQUAL_STRING("saturating", v.name);
            continue;
        }
        compared++;
        OnboardTelemIn in;
        in.mode = v.mode;
        in.reason = v.reason;
        in.shield = v.shield;
        in.source = v.source;
        in.light = v.light;
        in.temp_c = v.temp_c;
        in.lq = v.lq;
        in.land_in_s = v.land_in_s;
        in.fc_hz = v.fc_hz;
        in.seq = v.seq;
        in.clock_ms = v.clock_ms;
        in.echo_t_ms = v.echo_t_ms;
        in.echo_age_ms = v.echo_age_ms;
        in.height_valid = (v.status & PURSUIT_ST_HEIGHT_VALID) != 0;
        in.height_m = v.height_m;
        in.vz_ms = v.vz_mps;
        in.flow_valid = (v.status & PURSUIT_ST_FLOW_VALID) != 0;
        in.vx_ms = v.vx_mps;
        in.vy_ms = v.vy_mps;
        in.roll_deg = v.roll_deg;
        in.pitch_deg = v.pitch_deg;
        in.yaw_deg = v.yaw_deg;
        in.vbat_valid = (v.status & PURSUIT_ST_VBAT_VALID) != 0;
        in.vbat_v = v.vbat_v;
        in.ibat_a = v.ibat_a;
        in.throttle = v.throttle;
        in.range_m = v.range_m;
        in.front = pursuit_zone_word(v.front_state, v.front_mm);
        in.rear = pursuit_zone_word(v.rear_state, v.rear_mm);
        in.status = v.status;
        pursuit_onboard_telem_t t;
        onboard_telem_build(in, &t);
        TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(v.bytes, (const uint8_t *)&t, sizeof(t), v.name);
        uint8_t f[UART_MAX_FRAME];
        TEST_ASSERT_EQUAL_UINT32_MESSAGE(sizeof(v.frame), uart_frame_encode(v.info, &t, (uint8_t)sizeof(t), f, sizeof(f)),
                                         v.name);
        TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(v.frame, f, sizeof(v.frame), v.name);
    }
    TEST_ASSERT_EQUAL_INT(ONBOARD_TELEM_VECTOR_COUNT - 1, compared);
}

/* The companion's own ToF frame (tof.cpp tof_frame_build) from a pass's result holding each vector's zones packs
 * exactly the bytes protocol.py did. */
void test_the_companions_tof_frame_packs_pythons_bytes(void)
{
    for (int i = 0; i < TOF_VECTOR_COUNT; i++) {
        const TofVector &v = TOF_VECTORS[i];
        TofResult r;
        for (uint32_t z = 0; z < PURSUIT_TOF_ZONES; z++) r.zones[z] = pursuit_zone_word(v.state[z], v.mm[z]);
        r.rear_word = pursuit_zone_word(v.rear_state, v.rear_mm);
        r.front_guard_mm = v.front_guard_mm;
        r.rear_guard_mm = v.rear_guard_mm;
        r.front_ambient = v.front_ambient;
        r.rear_ambient = v.rear_ambient;
        r.front_new = (v.flags & PURSUIT_TOF_FRONT_NEW) != 0;
        r.rear_new = (v.flags & PURSUIT_TOF_REAR_NEW) != 0;
        r.floor_masked = (v.flags & PURSUIT_TOF_FLOOR_MASKED) != 0;
        r.front_ms = v.clock_ms;
        pursuit_tof_t f;
        tof_frame_build(r, v.seq, v.i2c_errors, &f);
        TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(v.bytes, (const uint8_t *)&f, sizeof(f), v.name);
    }
}

int main(int, char **)
{
    UNITY_BEGIN();
    RUN_TEST(test_python_packets_pass_firmware_validation);
    RUN_TEST(test_fields_survive_the_crossing);
    RUN_TEST(test_the_locked_vector_carries_its_colour);
    RUN_TEST(test_crc_agrees_across_languages);
    RUN_TEST(test_a_real_session_drives_the_state_machine);
    RUN_TEST(test_python_extremes_are_clamped_not_obeyed);
    RUN_TEST(test_a_duplicate_command_is_not_reapplied);
    RUN_TEST(test_corrupting_a_python_packet_is_caught);
    RUN_TEST(test_a_real_session_drives_the_companion);
    RUN_TEST(test_an_onboard_session_drives_the_companion);
    RUN_TEST(test_the_companions_builder_packs_pythons_telemetry_bytes);
    RUN_TEST(test_the_companions_tof_frame_packs_pythons_bytes);
    RUN_TEST(test_onboard_sizes_match_the_frame_lengths);
    RUN_TEST(test_onboard_commands_pass_firmware_validation);
    RUN_TEST(test_onboard_command_fields_survive_the_crossing);
    RUN_TEST(test_c_seals_the_same_onboard_command_bytes_as_python);
    RUN_TEST(test_onboard_frame_age_and_gesture_flags);
    RUN_TEST(test_c_packs_the_same_telemetry_bytes_as_python);
    RUN_TEST(test_python_telemetry_reads_as_the_wire_integers);
    RUN_TEST(test_telemetry_saturates_rather_than_wraps);
    RUN_TEST(test_quantisers_round_saturate_and_refuse_nan);
    RUN_TEST(test_zone_words_pack_state_above_millimetres);
    RUN_TEST(test_c_packs_the_same_tof_frames_as_python);
    RUN_TEST(test_tof_zone_order_is_row_major_from_the_top_left);
    RUN_TEST(test_corrupting_an_onboard_packet_is_caught);
    RUN_TEST(test_onboard_validators_refuse_unknown_codes);
    RUN_TEST(test_onboard_and_laptop_packets_never_cross);
    return UNITY_END();
}
