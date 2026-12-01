// Added 2026-11-18.
/* Host tests for the v2 command transport: the UART framing (src/companion/uart_frame.cpp) and the command source
 * arbitration (src/companion/source_arbiter.cpp), alone and in a loopback rig that runs them the way
 * main_companion.cpp does, in front of the real Companion state machine and status light.
 *
 * What each group guards against:
 *   framing      a receiver that loses sync after noise, a truncated frame or a false sync word inside a payload;
 *                a corrupted frame that gets through.
 *   arbitration  every rule in source_arbiter.h, as a pure function and over time: no pre-emption of a live source,
 *                the 400 ms + 500 ms switch condition, no switch in TAKEOFF / DESCEND / BLIND_LAND, the sequence
 *                baseline reset, replays not counting as alive.
 *   no mixing    the inactive source's packets never reach the companion or the light, and the pilot's ARM edge
 *                on the pass a source takes over never takes off (checked to fail without on_source_switch).
 *                The rig's UART leg carries version 3 onboard commands, as main_companion.cpp reads them.
 *   v1 parity    with no UART source, the companion behaves step for step as the v1 loop (one SeqGate) did.
 *   onboard      the version 3 frames the MaixCAM sends and receives (pursuit_link.h): the frame rule with the
 *                firmware's CRC, the pinned bytes, the length table and the line load.
 */
#include <string.h>
#include <unity.h>

#include "companion/companion.h"
#include "companion/companion_io.h"
#include "companion/source_arbiter.h"
#include "companion/status_light.h"
#include "companion/uart_frame.h"
#include "../test_interop/interop_vectors.h"   /* packets produced by the laptop code (vision/pursuit/protocol.py) */

void setUp() {}
void tearDown() {}

static const uint8_t FLY = PURSUIT_FLAG_ARMED | PURSUIT_FLAG_ALT_HOLD;
static const uint8_t ALT = PURSUIT_FLAG_ALT_HOLD;      /* ALT_HOLD, not armed: the operator's "released" packet */
static const float DT = 0.02f;
static const uint32_t TICK = 20;

static pursuit_cmd_t pkt(uint8_t flags, float roll, float alt, uint32_t seq, uint8_t light = PURSUIT_LIGHT_SEARCHING,
                         uint8_t r = 0, uint8_t g = 0, uint8_t b = 0)
{
    pursuit_cmd_t c{};
    c.magic = PURSUIT_CMD_MAGIC;
    c.version = PURSUIT_PROTOCOL_VERSION;
    c.flags = flags;
    c.seq = seq;
    c.t_ms = seq * 7u + 3u;
    c.roll = roll;
    c.alt_sp = alt;
    c.light = light;
    c.light_r = r;
    c.light_g = g;
    c.light_b = b;
    c.crc = pursuit_crc16((const uint8_t *)&c, sizeof(c) - 2);
    return c;
}

/* Deterministic noise. */
static uint32_t lcg_state = 12345u;
static uint8_t noise()
{
    lcg_state = lcg_state * 1664525u + 1013904223u;
    return (uint8_t)(lcg_state >> 24);
}

static size_t frame_cmd(const pursuit_cmd_t &c, uint8_t *out)
{
    return uart_frame_encode(0, &c, (uint8_t)sizeof(c), out, UART_MAX_FRAME);
}

/* Feeds bytes; returns the number of valid commands decoded, the last one in *last. */
static int feed_all(UartDeframer &d, const uint8_t *b, size_t n, pursuit_cmd_t *last = nullptr)
{
    int got = 0;
    for (size_t i = 0; i < n; ++i) {
        if (!d.feed(b[i])) continue;
        pursuit_cmd_t c;
        if (d.command(c)) {
            got++;
            if (last) *last = c;
        }
    }
    return got;
}

/* ================================ framing ================================ */

void test_frame_round_trip_command_and_telemetry()
{
    const pursuit_cmd_t c = pkt(FLY, 3.5f, 0.8f, 42, PURSUIT_LIGHT_LOCKED, 1, 2, 3);
    uint8_t f[UART_MAX_FRAME];
    const size_t n = frame_cmd(c, f);
    TEST_ASSERT_EQUAL_UINT32(UART_CMD_FRAME, n);
    TEST_ASSERT_EQUAL_UINT32(40, n);
    TEST_ASSERT_EQUAL_HEX8(0xA5, f[0]);
    TEST_ASSERT_EQUAL_HEX8(0x5A, f[1]);
    TEST_ASSERT_EQUAL_UINT8(34, f[2]);
    TEST_ASSERT_EQUAL_MEMORY(&c, f + 4, 34);                 /* the UDP packet, byte for byte */
    UartDeframer d;
    pursuit_cmd_t out;
    TEST_ASSERT_EQUAL_INT(1, feed_all(d, f, n, &out));
    TEST_ASSERT_EQUAL_MEMORY(&c, &out, sizeof(c));

    pursuit_telem_t t{};
    t.magic = PURSUIT_TELEM_MAGIC;
    t.version = PURSUIT_PROTOCOL_VERSION;
    t.alt = 0.61f;
    t.crc = pursuit_crc16((const uint8_t *)&t, sizeof(t) - 2);
    const uint8_t info = SRC_UART | UART_INFO_UART_ALIVE;
    const size_t m = uart_frame_encode(info, &t, (uint8_t)sizeof(t), f, sizeof(f));
    TEST_ASSERT_EQUAL_UINT32(44, m);
    UartDeframer e;
    bool done = false;
    for (size_t i = 0; i < m; ++i) done = e.feed(f[i]);
    TEST_ASSERT_TRUE(done);
    TEST_ASSERT_EQUAL_UINT8(38, e.len());
    TEST_ASSERT_EQUAL_UINT8(info, e.info());
    TEST_ASSERT_EQUAL_MEMORY(&t, e.payload(), sizeof(t));
    pursuit_cmd_t no;
    TEST_ASSERT_FALSE(e.command(no));                         /* a telemetry frame is never a command */
}

void test_frame_encode_refuses_unknown_lengths_and_small_buffers()
{
    uint8_t p[64] = {0}, f[64];
    TEST_ASSERT_EQUAL_UINT32(0, uart_frame_encode(0, p, 33, f, sizeof(f)));
    TEST_ASSERT_EQUAL_UINT32(0, uart_frame_encode(0, p, 35, f, sizeof(f)));
    TEST_ASSERT_EQUAL_UINT32(0, uart_frame_encode(0, p, 0, f, sizeof(f)));
    TEST_ASSERT_EQUAL_UINT32(0, uart_frame_encode(0, p, 34, f, 39));
}

/* The exact bytes the onboard board must send for the laptop's "armed_hover" packet (DEPLOY_CORE.md s10 quotes
 * them): pins the format for the Python side. */
void test_frame_bytes_are_pinned_for_the_board_implementation()
{
    static const uint8_t want[40] = {
        0xA5, 0x5A, 0x22, 0x00, 0x31, 0x50, 0x02, 0x05, 0x01, 0x00, 0x00, 0x00, 0x64, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x9A, 0x99, 0x99, 0x3F, 0x01, 0x00, 0x00, 0x00,
        0x2F, 0x0F, 0x0E, 0x20};
    TEST_ASSERT_EQUAL_STRING("armed_hover", INTEROP_VECTORS[0].name);
    uint8_t f[UART_MAX_FRAME];
    TEST_ASSERT_EQUAL_UINT32(40, uart_frame_encode(0, INTEROP_VECTORS[0].bytes, 34, f, sizeof(f)));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(want, f, 40);
}

void test_laptop_packets_framed_decode_unchanged()
{
    for (int i = 0; i < INTEROP_VECTOR_COUNT; ++i) {
        const InteropVector &v = INTEROP_VECTORS[i];
        uint8_t f[UART_MAX_FRAME];
        const size_t n = uart_frame_encode(0, v.bytes, 34, f, sizeof(f));
        UartDeframer d;
        pursuit_cmd_t c;
        TEST_ASSERT_EQUAL_INT_MESSAGE(1, feed_all(d, f, n, &c), v.name);
        TEST_ASSERT_EQUAL_MEMORY_MESSAGE(v.bytes, &c, 34, v.name);
        TEST_ASSERT_EQUAL_UINT32(v.seq, c.seq);
    }
}

/* Noise can end in a false header that claims 38 bytes; the real frame behind it is then held until that candidate
 * fails, at most one frame time later. Two frames after the noise: both come out. */
void test_resync_after_random_noise()
{
    for (int trial = 0; trial < 200; ++trial) {
        UartDeframer d;
        uint8_t junk[300];
        for (auto &b : junk) b = noise();
        TEST_ASSERT_EQUAL_INT(0, feed_all(d, junk, sizeof(junk)));
        uint8_t f[UART_MAX_FRAME];
        size_t n = frame_cmd(pkt(FLY, 1.0f, 0.5f, 7), f);
        int got = feed_all(d, f, n);
        n = frame_cmd(pkt(FLY, 1.0f, 0.5f, 8), f);
        pursuit_cmd_t out;
        got += feed_all(d, f, n, &out);
        TEST_ASSERT_EQUAL_INT(2, got);
        TEST_ASSERT_EQUAL_UINT32(8, out.seq);
    }
}

/* A false sync word with a plausible length just before a real frame: the candidate swallows the real frame's
 * start, fails its CRC, and the receiver must back up and find the real frame inside it. */
void test_false_sync_with_valid_length_does_not_hide_the_next_frame()
{
    UartDeframer d;
    const uint8_t fake[] = {0xA5, 0x5A, 34, 0x00, 0x11, 0x22};
    TEST_ASSERT_EQUAL_INT(0, feed_all(d, fake, sizeof(fake)));
    uint8_t f[UART_MAX_FRAME];
    const size_t n = frame_cmd(pkt(FLY, 0, 0.5f, 99), f);
    pursuit_cmd_t out;
    TEST_ASSERT_EQUAL_INT(1, feed_all(d, f, n, &out));
    TEST_ASSERT_EQUAL_UINT32(99, out.seq);
    TEST_ASSERT_GREATER_THAN_UINT32(0, d.crc_errors());
}

void test_truncated_frame_then_good_frame()
{
    UartDeframer d;
    uint8_t f[UART_MAX_FRAME];
    size_t n = frame_cmd(pkt(FLY, 0, 0.5f, 1), f);
    TEST_ASSERT_EQUAL_INT(0, feed_all(d, f, n - 9));          /* cable glitch: the tail is lost */
    n = frame_cmd(pkt(FLY, 0, 0.5f, 2), f);
    pursuit_cmd_t out;
    TEST_ASSERT_EQUAL_INT(1, feed_all(d, f, n, &out));
    TEST_ASSERT_EQUAL_UINT32(2, out.seq);
}

/* Every single-bit error anywhere after the sync word is caught by the frame CRC; the next frame still decodes. */
void test_every_single_bit_error_is_rejected_and_the_next_frame_survives()
{
    uint8_t good[UART_MAX_FRAME];
    const size_t n = frame_cmd(pkt(FLY, 2.0f, 0.7f, 500), good);
    uint8_t next[UART_MAX_FRAME];
    const size_t m = frame_cmd(pkt(FLY, 2.0f, 0.7f, 501), next);
    for (size_t byte = 2; byte < n; ++byte) {
        for (int bit = 0; bit < 8; ++bit) {
            uint8_t bad[UART_MAX_FRAME];
            memcpy(bad, good, n);
            bad[byte] ^= (uint8_t)(1u << bit);
            UartDeframer d;
            TEST_ASSERT_EQUAL_INT(0, feed_all(d, bad, n));
            pursuit_cmd_t out;
            TEST_ASSERT_EQUAL_INT(1, feed_all(d, next, m, &out));
            TEST_ASSERT_EQUAL_UINT32(501, out.seq);
        }
    }
}

/* A board that frames a broken packet (bad inner CRC, NaN) gets a valid frame and still no command. */
void test_framed_but_invalid_packet_is_not_a_command()
{
    pursuit_cmd_t c = pkt(FLY, 0, 0.5f, 3);
    c.crc ^= 0x0101;
    uint8_t f[UART_MAX_FRAME];
    size_t n = frame_cmd(c, f);
    UartDeframer d;
    TEST_ASSERT_EQUAL_INT(0, feed_all(d, f, n));
    TEST_ASSERT_EQUAL_UINT32(1, d.frames());                  /* the frame was fine; the packet was not */

    c = pkt(FLY, 0, 0.5f, 4);
    const uint32_t nan_bits = 0x7FC00000u;
    memcpy(&c.roll, &nan_bits, 4);
    c.crc = pursuit_crc16((const uint8_t *)&c, sizeof(c) - 2);
    n = frame_cmd(c, f);
    TEST_ASSERT_EQUAL_INT(0, feed_all(d, f, n));
}

void test_unknown_lengths_are_skipped()
{
    UartDeframer d;
    const uint8_t junk[] = {0xA5, 0x5A, 0, 0xA5, 0x5A, 255, 0xA5, 0x5A, 35, 0xA5, 0x5A, 33};
    TEST_ASSERT_EQUAL_INT(0, feed_all(d, junk, sizeof(junk)));
    TEST_ASSERT_EQUAL_UINT32(4, d.bad_lengths());
    uint8_t f[UART_MAX_FRAME];
    const size_t n = frame_cmd(pkt(FLY, 0, 0.5f, 8), f);
    TEST_ASSERT_EQUAL_INT(1, feed_all(d, f, n));
}

/* A long stream: 3000 frames, random noise bursts (some full of sync bytes) between them. Every frame comes out,
 * in order, and nothing else does. */
void test_long_noisy_stream_recovers_every_frame_and_invents_none()
{
    UartDeframer d;
    uint32_t want = 1;
    auto take = [&](uint8_t b) {
        if (!d.feed(b)) return;
        pursuit_cmd_t c;
        if (!d.command(c)) return;                            /* a 38-byte frame of noise would land here: none do */
        TEST_ASSERT_EQUAL_UINT32(want, c.seq);                /* in order, none lost, none invented */
        want++;
    };
    for (uint32_t k = 1; k <= 3000; ++k) {
        const int burst = noise() % 24;
        for (int i = 0; i < burst; ++i) {
            const uint8_t r = noise();
            const uint8_t lens[5] = {34, 38, PURSUIT_ONBOARD_CMD_LEN, PURSUIT_ONBOARD_TELEM_LEN, PURSUIT_TOF_LEN};
            const uint8_t b = (r % 6 == 0) ? 0xA5 : ((r % 6 == 1) ? 0x5A : ((r % 6 == 2) ? lens[r % 5] : noise()));
            take(b);
        }
        uint8_t f[UART_MAX_FRAME];
        const size_t n = frame_cmd(pkt(FLY, 0.001f * k, 0.5f, k), f);
        for (size_t i = 0; i < n; ++i) take(f[i]);
        /* held back at most what fits in one longest candidate (a false sync with LEN 58 waits for 64 bytes) */
        TEST_ASSERT_TRUE(want + UART_MAX_FRAME / n + 1 >= k);
    }
    for (size_t i = 0; i < UART_MAX_FRAME; ++i) take(0xFF);     /* idle line: anything held resolves */
    TEST_ASSERT_EQUAL_UINT32(3001, want);
}

/* ===================== arbitration: the pure function ===================== */

static SourceView alive_for(uint32_t ms) { SourceView v{true, ms, 0}; return v; }
static SourceView silent(uint32_t ms) { SourceView v{ms < PURSUIT_LINK_TIMEOUT_MS, 0, ms}; return v; }
static SourceView never() { SourceView v{false, 0, UINT32_MAX}; return v; }

void test_arb_acquire_first_alive_uart_wins_a_tie()
{
    TEST_ASSERT_EQUAL_UINT8(SRC_NONE, arbitrate_source(SRC_NONE, never(), never(), COMP_IDLE));
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_NONE, alive_for(0), never(), COMP_IDLE));
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_NONE, never(), alive_for(0), COMP_IDLE));
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_NONE, alive_for(0), alive_for(0), COMP_IDLE));
}

void test_arb_live_source_is_never_preempted()
{
    for (uint8_t m = COMP_IDLE; m <= COMP_BLIND_LAND; ++m) {
        TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, alive_for(10), alive_for(60000), m));
        TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_UART, alive_for(60000), alive_for(10), m));
        /* silent but not yet for the full timeout */
        TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, silent(399), alive_for(60000), m));
    }
}

void test_arb_switch_needs_full_timeout_and_500_ms_qualified()
{
    const uint8_t m = COMP_HOLD;
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_WIFI, silent(400), alive_for(500), m));
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, silent(400), alive_for(499), m));
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, silent(399), alive_for(5000), m));
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, silent(5000), silent(450), m));
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, never(), never(), m));
    /* symmetric: the laptop takes over from a dead onboard board the same way */
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_UART, alive_for(500), silent(400), m));
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_UART, alive_for(499), silent(400), m));
}

void test_arb_never_switches_in_takeoff_or_any_landing()
{
    const uint8_t frozen[] = {COMP_TAKEOFF, COMP_DESCEND, COMP_BLIND_LAND};
    for (uint8_t m : frozen) {
        TEST_ASSERT_TRUE(arb_switch_frozen(m));
        TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, arbitrate_source(SRC_WIFI, never(), alive_for(60000), m));
        TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_UART, alive_for(60000), never(), m));
    }
    const uint8_t free_modes[] = {COMP_IDLE, COMP_FOLLOW, COMP_HOLD, COMP_GROUNDED, COMP_HANDBACK};
    for (uint8_t m : free_modes) {
        TEST_ASSERT_FALSE(arb_switch_frozen(m));
        TEST_ASSERT_EQUAL_UINT8(SRC_UART, arbitrate_source(SRC_WIFI, silent(400), alive_for(500), m));
    }
}

/* ===================== arbitration over time (CommandArbiter) ===================== */

void test_seq_baseline_resets_on_switch()
{
    CommandArbiter a;
    ArbEvent ev;
    uint32_t t, useq = 5000, ws = 1, to_wifi_at = 0;
    TEST_ASSERT_TRUE(a.offer(SRC_UART, pkt(FLY, 0, 0.5f, useq), 500, COMP_FOLLOW, ev));   /* UART acquires */
    TEST_ASSERT_EQUAL_UINT8(ARB_ACQUIRED, ev);
    for (t = 520; t <= 1400; t += TICK) {                     /* UART until 1000, the laptop alive from 520 */
        if (t <= 1000) TEST_ASSERT_TRUE(a.offer(SRC_UART, pkt(FLY, 0, 0.5f, ++useq), t, COMP_FOLLOW, ev));
        a.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, ws++), t, COMP_FOLLOW, ev);
        if (ev == ARB_SWITCHED) to_wifi_at = t;
    }
    TEST_ASSERT_EQUAL_UINT32(1400, to_wifi_at);               /* UART silent 400 ms; never pre-empted before */
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, a.active());
    /* Wi-Fi stops at 1400; the onboard board restarts with seq 1 at 1420. */
    uint32_t us = 1;
    bool first_accept_seen = false;
    uint32_t accepted_at = 0;
    for (t = 1420; t <= 2200; t += TICK) {
        const bool ok = a.offer(SRC_UART, pkt(FLY, 0, 0.5f, us++), t, COMP_HOLD, ev);
        if (ok && !first_accept_seen) { first_accept_seen = true; accepted_at = t; }
    }
    TEST_ASSERT_TRUE(first_accept_seen);
    /* seq 1 at 1420 is the restart baseline, seq 2 at 1440 the first progress: 1440 + 500 qualified, accepted at once */
    TEST_ASSERT_EQUAL_UINT32(1940, accepted_at);
    /* Without the reset, the UART gate (last accepted at t = 1000, 940 ms earlier) would refuse seq 27: */
    SeqGate g;
    g.accept(useq, 1000);
    TEST_ASSERT_FALSE(g.accept(27, 1940));
}

void test_wifi_takes_over_only_after_500_ms_alive()
{
    CommandArbiter a;
    ArbEvent ev;
    a.offer(SRC_UART, pkt(FLY, 0, 0.5f, 1), 0, COMP_FOLLOW, ev);       /* UART in control, then silent */
    uint32_t ws = 1, switched_at = 0;
    for (uint32_t t = 600; t <= 1400; t += TICK) {                      /* laptop appears at 600 */
        a.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, ws++), t, COMP_HOLD, ev);
        if (ev == ARB_SWITCHED && !switched_at) switched_at = t;
    }
    TEST_ASSERT_EQUAL_UINT32(1100, switched_at);
}

/* A stuck sender replaying one packet is not alive, so it neither keeps control nor takes it. */
void test_replayed_packet_does_not_keep_a_source_alive()
{
    CommandArbiter a;
    ArbEvent ev;
    const pursuit_cmd_t stuck = pkt(FLY, 4.0f, 0.5f, 77);
    a.offer(SRC_UART, stuck, 0, COMP_FOLLOW, ev);
    uint32_t ws = 1;
    uint32_t switched_at = 0;
    for (uint32_t t = 20; t <= 1000; t += TICK) {
        a.offer(SRC_UART, stuck, t, COMP_HOLD, ev);
        if (ev == ARB_SWITCHED && !switched_at) switched_at = t;
        a.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, ws++), t, COMP_HOLD, ev);
        if (ev == ARB_SWITCHED && !switched_at) switched_at = t;
    }
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, a.active());
    TEST_ASSERT_EQUAL_UINT32(520, switched_at);               /* Wi-Fi alive from 20 for 500 ms; UART silent since 0 */
    TEST_ASSERT_FALSE(a.view(SRC_UART, 1000).alive);
}

/* A sender stuck re-sending OLDER packets: the sequence gate rejects them, so they are not progress either. */
void test_older_packets_do_not_keep_a_source_alive()
{
    CommandArbiter a;
    ArbEvent ev;
    a.offer(SRC_UART, pkt(FLY, 4.0f, 0.5f, 100), 0, COMP_FOLLOW, ev);
    uint32_t ws = 1, us = 99;
    uint32_t switched_at = 0;
    for (uint32_t t = 20; t <= 1000; t += TICK) {
        TEST_ASSERT_FALSE(a.offer(SRC_UART, pkt(FLY, 4.0f, 0.5f, us--), t, COMP_HOLD, ev));   /* never accepted */
        if (ev == ARB_SWITCHED && !switched_at) switched_at = t;
        a.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, ws++), t, COMP_HOLD, ev);
        if (ev == ARB_SWITCHED && !switched_at) switched_at = t;
    }
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, a.active());
    TEST_ASSERT_EQUAL_UINT32(520, switched_at);
    TEST_ASSERT_FALSE(a.view(SRC_UART, 1000).alive);
    /* a sender restarted after silence (seq from 1 again): baseline on its first packet, alive on its second */
    CommandArbiter b;
    b.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, 500), 0, COMP_IDLE, ev);
    TEST_ASSERT_FALSE(b.view(SRC_WIFI, 500).alive);
    b.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, 1), 500, COMP_IDLE, ev);
    TEST_ASSERT_FALSE(b.view(SRC_WIFI, 500).alive);
    b.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, 2), 520, COMP_IDLE, ev);
    TEST_ASSERT_TRUE(b.view(SRC_WIFI, 520).alive);
}

void test_info_byte_and_telemetry_echo_follow_the_active_source()
{
    CommandArbiter a;
    ArbEvent ev;
    TEST_ASSERT_EQUAL_HEX8(0x00, a.info(0));
    a.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, 10), 0, COMP_IDLE, ev);
    TEST_ASSERT_EQUAL_HEX8(SRC_WIFI | UART_INFO_WIFI_ALIVE, a.info(0));
    TEST_ASSERT_EQUAL_UINT32(10 * 7 + 3, a.echo_t_ms(SRC_WIFI));
    TEST_ASSERT_FALSE(a.offer(SRC_UART, pkt(FLY, 0, 0.5f, 20), 20, COMP_IDLE, ev));
    TEST_ASSERT_EQUAL_HEX8(SRC_WIFI | UART_INFO_WIFI_ALIVE | UART_INFO_UART_ALIVE, a.info(20));
    TEST_ASSERT_EQUAL_UINT32(20 * 7 + 3, a.echo_t_ms(SRC_UART));     /* ignored, but its own RTT still works */
    a.offer(SRC_WIFI, pkt(FLY, 0, 0.5f, 9), 40, COMP_IDLE, ev);      /* stale: not accepted, echo unchanged */
    TEST_ASSERT_EQUAL_UINT32(10 * 7 + 3, a.echo_t_ms(SRC_WIFI));
    TEST_ASSERT_EQUAL_HEX8(SRC_WIFI | UART_INFO_WIFI_ALIVE | UART_INFO_UART_ALIVE, a.info(399));
    /* the stale seq 9 at 40 ms was not progress: Wi-Fi is dead 400 ms after seq 10, the UART 400 ms after its seq 20 */
    TEST_ASSERT_EQUAL_HEX8(SRC_WIFI | UART_INFO_UART_ALIVE, a.info(400));
    TEST_ASSERT_EQUAL_HEX8(SRC_WIFI, a.info(420));                          /* both dead; Wi-Fi still in control */
}

/* ===================== loopback rig: arbiter + framing + Companion ===================== */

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

static CompanionInput air(float range)
{
    CompanionInput in{};
    in.vbat = 3.90f;
    in.vbat_age_s = 0.0f;
    in.tof = clear_view();
    in.range_m = range;
    in.range_valid = true;
    in.range_new = true;
    in.att_valid = true;
    in.fc_disarmed_seen = true;
    in.fc_armed = true;
    in.fc_override_on = true;
    in.fc_alive = true;
    return in;
}

/* main_companion.cpp's read_command(), with the UART leg going through real frames. */
/* The same command as the MaixCAM sends it (protocol version 3): its camera frame counter, exposed 40 ms before the
 * send stamp. */
static pursuit_onboard_cmd_t onboard_of(const pursuit_cmd_t &c, uint32_t frame)
{
    pursuit_onboard_cmd_t o{};
    o.flags = (uint8_t)(c.flags & PURSUIT_ONBOARD_FLAGS);
    o.seq = c.seq;
    o.t_ms = c.t_ms + 100u;
    o.exposure_ms = o.t_ms - 40u;
    o.frame = frame;
    o.roll = c.roll;
    o.pitch = c.pitch;
    o.yaw_rate = c.yaw_rate;
    o.alt_sp = c.alt_sp;
    o.light = c.light;
    o.light_r = c.light_r;
    o.light_g = c.light_g;
    o.light_b = c.light_b;
    pursuit_onboard_cmd_seal(&o);
    return o;
}

/* A template command with this sequence number (send stamp and CRC to match). */
static pursuit_cmd_t with_seq(pursuit_cmd_t c, uint32_t seq)
{
    c.seq = seq;
    c.t_ms = seq * 7u + 3u;
    c.crc = pursuit_crc16((const uint8_t *)&c, sizeof(c) - 2);
    return c;
}

/* main_companion.cpp's read_command(): the UART leg through real frames carrying onboard commands (converted with
 * their camera frame), the Wi-Fi leg as datagrams, the arbiter in front of the companion. */
struct Rig {
    Companion comp;
    CommandArbiter arb;
    UartDeframer de;
    uint32_t now = 1000;
    uint32_t cam_frame = 0;
    bool call_switch = true;
    int switches = 0;
    LightShow light{};

    explicit Rig(const CompanionConfig &c) : comp(c) {}

    void handle(ArbEvent ev)
    {
        if (ev == ARB_SWITCHED) {
            switches++;
            if (call_switch) comp.on_source_switch();
        }
    }
    bool offer(CmdSource s, const pursuit_cmd_t &c, CompanionInput &in)
    {
        ArbEvent ev;
        const bool take = arb.offer(s, c, now, comp.mode(), ev);
        if (take) {
            in.new_cmd = true;
            in.cmd = c;
            in.cmd_has_frame = false;
        }
        handle(ev);
        return take;
    }
    CompanionOutput tick(const pursuit_cmd_t *u, const pursuit_cmd_t *w, CompanionInput in)
    {
        in.new_cmd = false;
        handle(arb.tick(now, comp.mode()));
        if (u) {
            const pursuit_onboard_cmd_t oc = onboard_of(*u, ++cam_frame);
            uint8_t f[UART_MAX_FRAME];
            const size_t n = uart_frame_encode(0, &oc, (uint8_t)sizeof(oc), f, sizeof(f));
            for (size_t i = 0; i < n; ++i) {
                pursuit_onboard_cmd_t got;
                if (!de.feed(f[i]) || !de.onboard_command(got)) continue;
                if (offer(SRC_UART, onboard_cmd_to_link(got), in)) {
                    in.cmd_has_frame = true;
                    in.cmd_frame_age_ms = pursuit_onboard_frame_age_ms(&got);
                    in.cmd_frame = got.frame;
                }
            }
        }
        if (w && pursuit_cmd_valid((const uint8_t *)w, sizeof(*w))) offer(SRC_WIFI, *w, in);
        in.cmd_source = (uint8_t)arb.active();
        const CompanionOutput o = comp.step(in, DT);
        light = light_for(light_input(comp, in));
        now += TICK;
        return o;
    }
    /* The pilot's ARM edge on the floor and the take-off, with the template k from source s (the other silent): one
     * pass disarmed, the edge, the idle second and the ramp to its cap, the hand-over at 0.12 m, a 1 m/s climb to h. */
    void take_off(CmdSource s, const pursuit_cmd_t &k, float h, uint32_t &seq)
    {
        auto send = [&](const CompanionInput &in) {
            const pursuit_cmd_t c = with_seq(k, ++seq);
            return tick(s == SRC_UART ? &c : nullptr, s == SRC_WIFI ? &c : nullptr, in);
        };
        CompanionInput floor = air(0.0f);
        floor.range_valid = floor.range_new = false;
        CompanionInput off = floor;
        off.fc_armed = false;
        off.fc_disarmed = true;
        send(off);
        CompanionOutput o = send(floor);
        TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
        float prev = -1.0f;
        for (int i = 0; i < 300 && !(o.throttle > 0.0f && o.throttle == prev); ++i) {
            prev = o.throttle;
            o = send(floor);
        }
        for (float r = 0.12f; r < h; r += 0.02f) send(air(r));
        for (int i = 0; i < 25; ++i) o = send(air(h));
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    }
};;

/* Past the boot latch, and with the shield's sideways cap opened so the stick values are the commands (no side
 * sensors: 0.3 m/s, which takes a roll command away within about a second without flow; tested in test_companion). */
static CompanionConfig quiet_cfg()
{
    CompanionConfig c;
    c.boot_latched = false;
    c.shield.side_speed_ms = 100.0f;
    return c;
}

/* With no UART source the arbiter is invisible: step for step the same outputs as the v1 loop (one SeqGate),
 * through boot latch, take-off, duplicates, a stale packet, a short dropout, a long one that lands, and a laptop
 * restart with its sequence back at 1. */
void test_v1_parity_without_a_uart_source()
{
    CompanionConfig cfg;                                      /* real config: boot latched */
    cfg.shield.side_speed_ms = 100.0f;
    Rig rig(cfg);
    Companion ref(cfg);
    SeqGate gate;
    uint32_t seq = 0;
    int follow = 0, takeoffs = 0;
    uint8_t prev_mode = 0xFF;
    for (int k = 0; k < 1000; ++k) {
        pursuit_cmd_t w{};
        bool send = true;
        if (k < 10) w = pkt(ALT, 0, 0.6f, ++seq);                                   /* released, on the floor */
        else if (k < 140) w = pkt(FLY, 0, 0.6f, ++seq);                             /* the pilot's ARM edge at 10 */
        else if (k < 300) w = pkt(FLY, 0.05f * (k % 40), 0.6f, (k % 5 == 0) ? seq : ++seq);   /* duplicates */
        else if (k < 330) send = false;                       /* 0.6 s dropout: HOLD, then FOLLOW */
        else if (k < 400) w = pkt(FLY, -1.0f, 0.6f, (k == 350) ? seq - 3 : ++seq);  /* one stale */
        else if (k < 600) send = false;                       /* 4 s: HOLD, then committed DESCEND and touchdown */
        else if (k < 660) { if (k == 600) seq = 0; w = pkt(ALT, 0, 0.6f, ++seq); }  /* laptop restarted */
        else w = pkt(FLY, 2.0f, 0.6f, ++seq);                 /* armed again: only the pilot's ARM cycle launches */
        CompanionInput in = air(0.6f);
        if (k < 140) in.range_valid = in.range_new = false;                         /* blind on the floor and the ramp */
        else if (k < 165) in.range_m = 0.12f + 0.02f * (k - 140);                   /* the climb after the hand-over */
        else if (k >= 530) in.range_m = 0.02f;                                      /* down, and on the floor */
        if (k < 10 || (k >= 880 && k < 885)) {                                      /* Betaflight disarmed */
            in.fc_armed = false;
            in.fc_disarmed = true;
        }
        CompanionInput rin = in;
        rin.cmd_source = SRC_WIFI;
        if (send && pursuit_cmd_valid((const uint8_t *)&w, sizeof(w)) && gate.accept(w.seq, rig.now)) {
            rin.new_cmd = true;
            rin.cmd = w;
        }
        const CompanionOutput r = ref.step(rin, DT);
        const CompanionOutput o = rig.tick(nullptr, send ? &w : nullptr, in);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(r.mode, o.mode, "mode");
        TEST_ASSERT_EQUAL_UINT8(r.stream, o.stream);
        TEST_ASSERT_EQUAL_UINT16_ARRAY(r.ch, o.ch, 4);
        TEST_ASSERT_EQUAL_FLOAT(r.throttle, o.throttle);
        TEST_ASSERT_EQUAL_UINT8(light_for(light_input(ref, rin)).show, rig.light.show);
        if (o.mode == COMP_FOLLOW) follow++;
        if (o.mode == COMP_TAKEOFF && prev_mode != COMP_TAKEOFF) takeoffs++;
        prev_mode = o.mode;
    }
    TEST_ASSERT_TRUE(follow > 100);                           /* the script flew: parity is not about the ground */
    TEST_ASSERT_EQUAL_INT(2, takeoffs);                       /* the first, and the one after the pilot's ARM cycle */
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, rig.arb.active());
    TEST_ASSERT_EQUAL_INT(0, rig.switches);
}

/* Wi-Fi in control, the onboard board sending a different setpoint and a LOCKED claim the whole time: the companion
 * and the light only ever see the laptop. */
void test_inactive_source_never_mixes_into_commands_or_light()
{
    Rig rig(quiet_cfg());
    uint32_t ws = 0, us = 0;
    rig.take_off(SRC_WIFI, pkt(FLY, 2.0f, 0.6f, 0, PURSUIT_LIGHT_SEARCHING), 0.6f, ws);   /* the laptop is first */
    for (int k = 0; k < 250; ++k) {
        const pursuit_cmd_t u = pkt(FLY | PURSUIT_FLAG_LOCKED, -9.0f, 0.3f, ++us, PURSUIT_LIGHT_LOCKED, 255, 0, 255);
        const pursuit_cmd_t w = pkt(FLY, 2.0f, 0.6f, ++ws, PURSUIT_LIGHT_SEARCHING);
        const CompanionOutput o = rig.tick(&u, &w, air(0.6f));
        TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, rig.arb.active());
        TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
        TEST_ASSERT_EQUAL_FLOAT(2.0f, rig.comp.last_cmd().roll);
        TEST_ASSERT_TRUE(o.ch[0] > 1500);                     /* +2 deg roll, never the board's -9 */
        TEST_ASSERT_NOT_EQUAL(PURSUIT_SHOW_LOCKED, rig.light.show);
    }
    TEST_ASSERT_EQUAL_INT(0, rig.switches);
}

/* The laptop drops in FOLLOW while the onboard board is alive: control passes exactly 400 ms after the laptop's last
 * packet, no earlier, the board's setpoint and LOCKED claim apply from then, and never before. */
void test_onboard_board_takes_over_when_the_laptop_dies_in_flight()
{
    Rig rig(quiet_cfg());
    uint32_t ws = 0, us = 0;
    rig.take_off(SRC_WIFI, pkt(FLY, 2.0f, 0.6f, 0), 0.6f, ws);
    uint32_t last_w = 0, switched_at = 0;
    for (int k = 0; k < 200; ++k) {
        const pursuit_cmd_t u = pkt(FLY | PURSUIT_FLAG_LOCKED, -5.0f, 0.6f, ++us, PURSUIT_LIGHT_LOCKED, 200, 0, 200);
        const bool w_on = k < 100;
        const pursuit_cmd_t w = pkt(FLY, 2.0f, 0.6f, ++ws);
        if (w_on) last_w = rig.now;
        const uint32_t t = rig.now;
        const CompanionOutput o = rig.tick(&u, w_on ? &w : nullptr, air(0.6f));
        if (rig.arb.active() == SRC_UART && !switched_at) switched_at = t;
        if (rig.arb.active() == SRC_WIFI) {
            TEST_ASSERT_EQUAL_FLOAT(2.0f, rig.comp.last_cmd().roll);
            TEST_ASSERT_NOT_EQUAL(PURSUIT_SHOW_LOCKED, rig.light.show);
        } else {
            TEST_ASSERT_EQUAL_FLOAT(-5.0f, rig.comp.last_cmd().roll);
            TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, rig.light.show);
            TEST_ASSERT_EQUAL_UINT8(200, rig.light.r);       /* the board's colour */
        }
    }
    TEST_ASSERT_EQUAL_UINT32(last_w + PURSUIT_LINK_TIMEOUT_MS, switched_at);
    TEST_ASSERT_EQUAL_INT(1, rig.switches);
}

/* The board appears only after the laptop died: the companion is in its link-loss HOLD meanwhile, and the board
 * takes over once it has been alive 500 ms (HOLD is not latched, so FOLLOW resumes on its commands). */
void test_late_board_waits_500_ms_while_the_companion_holds()
{
    Rig rig(quiet_cfg());
    uint32_t ws = 0, us = 0;
    rig.take_off(SRC_WIFI, pkt(FLY, 2.0f, 0.6f, 0), 0.6f, ws);
    for (int k = 0; k < 50; ++k) {
        const pursuit_cmd_t w = pkt(FLY, 2.0f, 0.6f, ++ws);
        rig.tick(nullptr, &w, air(0.6f));
    }
    const uint32_t last_w = rig.now - TICK;
    const uint32_t board_on = last_w + 300;
    uint32_t switched_at = 0;
    for (int k = 0; k < 80; ++k) {
        const pursuit_cmd_t u = pkt(FLY, -5.0f, 0.6f, ++us);
        const uint32_t t = rig.now;
        const CompanionOutput o = rig.tick(t >= board_on ? &u : nullptr, nullptr, air(0.6f));
        if (rig.arb.active() == SRC_UART && !switched_at) switched_at = t;
        if (t >= last_w + PURSUIT_LINK_TIMEOUT_MS + TICK && !switched_at) TEST_ASSERT_EQUAL_UINT8(COMP_HOLD, o.mode);
        if (switched_at) TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, o.mode);
    }
    TEST_ASSERT_EQUAL_UINT32(board_on + ARB_QUALIFY_MS, switched_at);
}

/* The laptop dies, the companion holds 2 s and starts its committed landing; the board shows up during DESCEND.
 * No switch until the aircraft is GROUNDED, the board's ARM flag never takes off by itself, and the pilot's ARM cycle
 * does. */
void test_no_switch_during_landing_and_new_source_needs_its_own_arm_cycle()
{
    Rig rig(quiet_cfg());
    uint32_t ws = 0, us = 0;
    rig.take_off(SRC_WIFI, pkt(FLY, 0, 0.6f, 0), 0.6f, ws);
    for (int k = 0; k < 50; ++k) {
        const pursuit_cmd_t w = pkt(FLY, 0, 0.6f, ++ws);
        rig.tick(nullptr, &w, air(0.6f));
    }
    int k = 0;
    while (rig.comp.mode() != COMP_DESCEND && k++ < 500) rig.tick(nullptr, nullptr, air(0.6f));
    TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, rig.comp.mode());
    for (k = 0; k < 150; ++k) {                               /* 3 s of DESCEND with a qualified board */
        const pursuit_cmd_t u = pkt(FLY, -5.0f, 1.0f, ++us);
        const CompanionOutput o = rig.tick(&u, nullptr, air(0.6f));
        TEST_ASSERT_EQUAL_UINT8(COMP_DESCEND, o.mode);
        TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, rig.arb.active());
        TEST_ASSERT_EQUAL_FLOAT(0.0f, rig.comp.last_cmd().roll);
    }
    for (k = 0; k < 40 && rig.comp.mode() != COMP_GROUNDED; ++k) {   /* touchdown */
        const pursuit_cmd_t u = pkt(FLY, -5.0f, 1.0f, ++us);
        rig.tick(&u, nullptr, air(0.02f));
    }
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, rig.comp.mode());
    for (k = 0; k < 25; ++k) {                                /* board armed all along: no take-off */
        const pursuit_cmd_t u = pkt(FLY, -5.0f, 1.0f, ++us);
        const CompanionOutput o = rig.tick(&u, nullptr, air(0.02f));
        TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, o.mode);
        TEST_ASSERT_EQUAL_FLOAT(0.0f, o.throttle);
    }
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, rig.arb.active());
    for (k = 0; k < 5; ++k) {
        const pursuit_cmd_t u = pkt(FLY, 0, 1.0f, ++us);
        CompanionInput in = air(0.02f);
        in.fc_armed = false;                                  /* the pilot disarmed after the landing (the companion */
        in.fc_disarmed = true;                                /* asked for it) ... */
        rig.tick(&u, nullptr, in);
    }
    const pursuit_cmd_t u = pkt(FLY, 0, 1.0f, ++us);          /* ... and arms again */
    const CompanionOutput o = rig.tick(&u, nullptr, air(0.02f));
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, o.mode);
}

/* Half a cycle from each source must not release a latch: the laptop's un-arm, then the board's arm. Checked to
 * take off when on_source_switch() is not called, so the test bites. */
/* The pilot's ARM edge lands on the very pass the board takes over from the laptop (on the floor): refused, so the
 * props stop and the pilot arms again under the new source. Checked to take off when on_source_switch() is not called,
 * so the test bites. */
static uint8_t switch_pass_mode(bool call_switch)
{
    Rig rig(quiet_cfg());
    rig.call_switch = call_switch;
    uint32_t ws = 0, us = 0;
    CompanionInput off = air(0.0f);
    off.range_valid = off.range_new = false;
    off.fc_armed = false;
    off.fc_disarmed = true;
    for (int k = 0; k < 10; ++k) {                            /* the laptop, armed command, Betaflight disarmed */
        const pursuit_cmd_t w = pkt(FLY, 0, 1.0f, ++ws);
        rig.tick(nullptr, &w, off);
    }
    Rig dry = rig;                                            /* find the pass the board takes over on */
    uint32_t us_dry = us;
    int n = 0;
    while (dry.arb.active() != SRC_UART && n < 100) {
        const pursuit_cmd_t u = pkt(FLY, 0, 1.0f, ++us_dry);
        dry.tick(&u, nullptr, off);
        ++n;
    }
    for (int k = 0; k < n - 1; ++k) {
        const pursuit_cmd_t u = pkt(FLY, 0, 1.0f, ++us);
        rig.tick(&u, nullptr, off);
    }
    CompanionInput on = off;
    on.fc_armed = true;
    on.fc_disarmed = false;
    const pursuit_cmd_t u = pkt(FLY, 0, 1.0f, ++us);
    const uint8_t mode = rig.tick(&u, nullptr, on).mode;     /* the ARM edge, on the switch pass */
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, rig.arb.active());
    TEST_ASSERT_EQUAL_INT(1, rig.switches);
    return mode;
}

void test_arm_edge_on_the_switch_pass_never_takes_off()
{
    TEST_ASSERT_TRUE(switch_pass_mode(true) != COMP_TAKEOFF);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, switch_pass_mode(false));   /* the failure the switch hook prevents */
}

void test_source_switch_drops_the_old_lock_claim()
{
    Rig rig(quiet_cfg());
    uint32_t ws = 0;
    const pursuit_cmd_t k = pkt(FLY | PURSUIT_FLAG_LOCKED, 0, 0.6f, 0, PURSUIT_LIGHT_LOCKED, 10, 200, 90);
    rig.take_off(SRC_WIFI, k, 0.6f, ws);
    Companion &c = rig.comp;
    CompanionInput in = air(0.6f);
    in.new_cmd = true;
    in.cmd = with_seq(k, ++ws);
    c.step(in, DT);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_SHOW_LOCKED, light_for(light_input(c, in)).show);
    c.on_source_switch();
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LIGHT_NONE, c.last_cmd().light);
    TEST_ASSERT_EQUAL_UINT8(0, c.last_cmd().flags & PURSUIT_FLAG_LOCKED);
    TEST_ASSERT_EQUAL_UINT8(FLY, c.last_cmd().flags);         /* ARM and ALT_HOLD untouched */
    TEST_ASSERT_NOT_EQUAL(PURSUIT_SHOW_LOCKED, light_for(light_input(c, in)).show);
    TEST_ASSERT_EQUAL_UINT8(COMP_FOLLOW, c.mode());           /* in the air nothing else changes */
}

/* ===================== onboard link (protocol version 3): the frames ===================== */
/* The MaixCAM speaks the same frame with the version 3 payloads (pursuit_link.h, second half). These tests pin the
 * onboard frames and check them against the frame rule with the firmware's own CRC, and feed them through
 * UartDeframer, which takes pursuit_frame_len_ok()'s lengths beside the laptop's. */

static void check_frame(const uint8_t *f, size_t n, const uint8_t *payload, size_t len, uint8_t info,
                        const char *name)
{
    TEST_ASSERT_EQUAL_UINT32_MESSAGE(PURSUIT_FRAME_BYTES(len), n, name);
    TEST_ASSERT_EQUAL_HEX8_MESSAGE(PURSUIT_FRAME_SYNC0, f[0], name);
    TEST_ASSERT_EQUAL_HEX8_MESSAGE(PURSUIT_FRAME_SYNC1, f[1], name);
    TEST_ASSERT_EQUAL_UINT8_MESSAGE(len, f[2], name);
    TEST_ASSERT_TRUE_MESSAGE(pursuit_frame_len_ok(f[2]), name);
    TEST_ASSERT_EQUAL_HEX8_MESSAGE(info, f[3], name);
    TEST_ASSERT_EQUAL_MEMORY_MESSAGE(payload, f + PURSUIT_FRAME_HEADER, len, name);
    const uint16_t fcrc = (uint16_t)(f[n - 2] | (f[n - 1] << 8));
    TEST_ASSERT_EQUAL_HEX16_MESSAGE(pursuit_crc16(f + 2, (uint32_t)(2 + len)), fcrc, name);   /* over LEN, INFO, payload */
}

void test_onboard_frames_follow_the_frame_rule()
{
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; ++i) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        check_frame(v.frame, sizeof(v.frame), v.bytes, sizeof(pursuit_onboard_cmd_t), 0, v.name);   /* board -> companion: INFO 0 */
        TEST_ASSERT_TRUE_MESSAGE(pursuit_onboard_cmd_valid(v.frame + PURSUIT_FRAME_HEADER, PURSUIT_ONBOARD_CMD_LEN), v.name);
    }
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; ++i) {
        const OnboardTelemVector &v = ONBOARD_TELEM_VECTORS[i];
        check_frame(v.frame, sizeof(v.frame), v.bytes, sizeof(pursuit_onboard_telem_t), v.info, v.name);
        TEST_ASSERT_TRUE_MESSAGE(pursuit_onboard_telem_valid(v.frame + PURSUIT_FRAME_HEADER, PURSUIT_ONBOARD_TELEM_LEN),
                                 v.name);
    }
    for (int i = 0; i < TOF_VECTOR_COUNT; ++i) {
        const TofVector &v = TOF_VECTORS[i];
        check_frame(v.frame, sizeof(v.frame), v.bytes, sizeof(pursuit_tof_t), v.info, v.name);
        TEST_ASSERT_TRUE_MESSAGE(pursuit_tof_valid(v.frame + PURSUIT_FRAME_HEADER, PURSUIT_TOF_LEN), v.name);
    }
}

/* The exact bytes the MaixCAM must send for the "follow_locked" command: pins the onboard format for the board. */
void test_onboard_command_frame_bytes_are_pinned()
{
    static const uint8_t want[48] = {
        0xA5, 0x5A, 0x2A, 0x00, 0x31, 0x50, 0x03, 0x07, 0x65, 0x00, 0x00, 0x00, 0x60, 0xEA, 0x00, 0x00, 0x33, 0xEA,
        0x00, 0x00, 0x08, 0x07, 0x00, 0x00, 0x00, 0x00, 0xC0, 0x3F, 0x00, 0x00, 0x10, 0xC0, 0x00, 0x00, 0x34, 0x42,
        0xCD, 0xCC, 0x4C, 0x3F, 0x02, 0x12, 0xC8, 0x7F, 0x89, 0xB8, 0xE5, 0xD8};
    TEST_ASSERT_EQUAL_STRING("follow_locked", ONBOARD_CMD_VECTORS[0].name);
    TEST_ASSERT_EQUAL_UINT32(sizeof(want), sizeof(ONBOARD_CMD_VECTORS[0].frame));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(want, ONBOARD_CMD_VECTORS[0].frame, sizeof(want));
    /* seq 101, t_ms 60000, exposure 59955 (45 ms earlier), frame 1800 */
    TEST_ASSERT_EQUAL_HEX8(0x65, want[8]);
    TEST_ASSERT_EQUAL_HEX8(0x60, want[12]);
    TEST_ASSERT_EQUAL_HEX8(0xEA, want[13]);
    TEST_ASSERT_EQUAL_HEX8(0x33, want[16]);
}

void test_onboard_lengths_name_the_payload()
{
    /* Every payload of either link has its own length, so LEN alone says what a frame carries. */
    const uint32_t lens[] = {sizeof(pursuit_cmd_t), sizeof(pursuit_telem_t), PURSUIT_ONBOARD_CMD_LEN,
                             PURSUIT_ONBOARD_TELEM_LEN, PURSUIT_TOF_LEN};
    for (size_t i = 0; i < 5; ++i)
        for (size_t j = i + 1; j < 5; ++j) TEST_ASSERT_NOT_EQUAL(lens[i], lens[j]);
    int ok = 0;
    for (uint32_t len = 0; len < 256; ++len) ok += pursuit_frame_len_ok(len);
    TEST_ASSERT_EQUAL_INT(3, ok);                                     /* exactly the three onboard payloads */
    TEST_ASSERT_TRUE(pursuit_frame_len_ok(42) && pursuit_frame_len_ok(55) && pursuit_frame_len_ok(58));
    TEST_ASSERT_FALSE(pursuit_frame_len_ok(34) || pursuit_frame_len_ok(38));
    TEST_ASSERT_FALSE(pursuit_frame_len_ok(154));                    /* the 8x8 ToF frame of before 22 Nov: not carried */
    TEST_ASSERT_EQUAL_UINT32(58, PURSUIT_FRAME_MAX_PAYLOAD);          /* the 4 x 4 ToF frame is still the longest */
    TEST_ASSERT_EQUAL_UINT32(64, PURSUIT_FRAME_MAX);
    TEST_ASSERT_TRUE(PURSUIT_FRAME_MAX_PAYLOAD <= 255);               /* fits the LEN byte */
    TEST_ASSERT_EQUAL_HEX8(UART_SYNC0, PURSUIT_FRAME_SYNC0);           /* the same frame as uart_frame.h */
    TEST_ASSERT_EQUAL_HEX8(UART_SYNC1, PURSUIT_FRAME_SYNC1);
    TEST_ASSERT_EQUAL_UINT32(UART_HEADER, PURSUIT_FRAME_HEADER);
    TEST_ASSERT_EQUAL_UINT32(UART_TRAILER, PURSUIT_FRAME_TRAILER);
    TEST_ASSERT_EQUAL_UINT32(UART_BAUD, PURSUIT_UART_BAUD);
    TEST_ASSERT_EQUAL_HEX8(UART_INFO_SRC_MASK, PURSUIT_INFO_SRC_MASK);
    TEST_ASSERT_EQUAL_HEX8(UART_INFO_WIFI_ALIVE, PURSUIT_INFO_WIFI_ALIVE);
    TEST_ASSERT_EQUAL_HEX8(UART_INFO_UART_ALIVE, PURSUIT_INFO_UART_ALIVE);
    TEST_ASSERT_EQUAL_UINT8(SRC_UART, PURSUIT_SRC_UART);              /* source codes = CmdSource */
    TEST_ASSERT_EQUAL_UINT8(SRC_WIFI, PURSUIT_SRC_WIFI);
    TEST_ASSERT_EQUAL_UINT8(COMP_BLIND_LAND, PURSUIT_MODE_BLIND_LAND);  /* mode codes = CompanionMode */
    TEST_ASSERT_EQUAL_UINT8(COMP_GROUNDED, PURSUIT_MODE_GROUNDED);
    TEST_ASSERT_EQUAL_UINT8(COMP_TAKEOFF, PURSUIT_MODE_TAKEOFF);
}

/* An onboard frame on the wire never comes out of the laptop-command path, whatever the receiver accepts. */
void test_onboard_frames_are_never_laptop_commands()
{
    UartDeframer d;
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; ++i) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        for (size_t k = 0; k < sizeof(v.frame); ++k) {
            pursuit_cmd_t c;
            TEST_ASSERT_FALSE_MESSAGE(d.feed(v.frame[k]) && d.command(c), v.name);
        }
    }
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; ++i)
        for (size_t k = 0; k < sizeof(ONBOARD_TELEM_VECTORS[i].frame); ++k) {
            pursuit_cmd_t c;
            TEST_ASSERT_FALSE(d.feed(ONBOARD_TELEM_VECTORS[i].frame[k]) && d.command(c));
        }
    /* and a laptop frame right after still decodes */
    uint8_t f[UART_MAX_FRAME];
    const size_t n = frame_cmd(pkt(FLY, 0, 0.5f, 77), f);
    for (size_t i = 0; i < UART_MAX_FRAME; ++i) d.feed(0xFF);
    pursuit_cmd_t out;
    TEST_ASSERT_EQUAL_INT(1, feed_all(d, f, n, &out));
    TEST_ASSERT_EQUAL_UINT32(77, out.seq);
}

/* 460800 baud 8N1 is 46080 B/s each way. */
void test_onboard_line_load_is_within_15_percent()
{
    const uint32_t up = PURSUIT_ONBOARD_CMD_HZ * PURSUIT_FRAME_BYTES(sizeof(pursuit_onboard_cmd_t));
    const uint32_t down = PURSUIT_ONBOARD_TELEM_HZ * PURSUIT_FRAME_BYTES(sizeof(pursuit_onboard_telem_t)) +
                          PURSUIT_TOF_HZ * PURSUIT_FRAME_BYTES(sizeof(pursuit_tof_t));
    const uint32_t cap = PURSUIT_UART_BAUD / PURSUIT_UART_BITS_PER_BYTE;
    TEST_ASSERT_EQUAL_UINT32(46080, cap);
    TEST_ASSERT_EQUAL_UINT32(1440, up);                               /* 30 Hz x 48 B */
    TEST_ASSERT_EQUAL_UINT32(30, PURSUIT_TOF_HZ);                     /* every 4x4 front frame goes to the MaixCAM */
    TEST_ASSERT_EQUAL_UINT32(4970, down);                             /* 50 Hz x 61 B + 30 Hz x 64 B */
    TEST_ASSERT_TRUE(up * 1000u <= PURSUIT_LINE_LOAD_MAX_PERMILLE * cap);
    TEST_ASSERT_TRUE(down * 1000u <= PURSUIT_LINE_LOAD_MAX_PERMILLE * cap);
    TEST_ASSERT_TRUE((up + down) * 1000u <= PURSUIT_LINE_LOAD_MAX_PERMILLE * cap);   /* both ways added: 13.91 % */
}

/* Every onboard vector through the receiver: each frame comes out whole with its length, the commands as onboard
 * commands (never as laptop commands), and converted for the companion with their camera frame. */
void test_deframer_takes_every_onboard_vector()
{
    UartDeframer d;
    for (int i = 0; i < ONBOARD_CMD_VECTOR_COUNT; ++i) {
        const OnboardCmdVector &v = ONBOARD_CMD_VECTORS[i];
        int got = 0;
        for (size_t k = 0; k < sizeof(v.frame); ++k) {
            if (!d.feed(v.frame[k])) continue;
            got++;
            pursuit_onboard_cmd_t oc;
            pursuit_cmd_t lc;
            TEST_ASSERT_TRUE_MESSAGE(d.onboard_command(oc), v.name);
            TEST_ASSERT_FALSE_MESSAGE(d.command(lc), v.name);
            TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.seq, oc.seq, v.name);
            TEST_ASSERT_EQUAL_UINT32_MESSAGE(v.age_ms, pursuit_onboard_frame_age_ms(&oc), v.name);
            const pursuit_cmd_t c = onboard_cmd_to_link(oc);
            TEST_ASSERT_TRUE_MESSAGE(pursuit_cmd_valid((const uint8_t *)&c, sizeof(c)), v.name);
            TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.flags & PURSUIT_ONBOARD_FLAGS, c.flags, v.name);
            TEST_ASSERT_EQUAL_FLOAT_MESSAGE(v.roll, c.roll, v.name);
            TEST_ASSERT_EQUAL_FLOAT_MESSAGE(v.pitch, c.pitch, v.name);
            TEST_ASSERT_EQUAL_FLOAT_MESSAGE(v.yaw_rate, c.yaw_rate, v.name);
            TEST_ASSERT_EQUAL_FLOAT_MESSAGE(v.alt_sp, c.alt_sp, v.name);
            TEST_ASSERT_EQUAL_UINT8_MESSAGE(v.light, c.light, v.name);
        }
        TEST_ASSERT_EQUAL_INT_MESSAGE(1, got, v.name);
    }
    for (int i = 0; i < ONBOARD_TELEM_VECTOR_COUNT; ++i) {
        int got = 0;
        for (size_t k = 0; k < sizeof(ONBOARD_TELEM_VECTORS[i].frame); ++k) {
            if (!d.feed(ONBOARD_TELEM_VECTORS[i].frame[k])) continue;
            got++;
            pursuit_onboard_cmd_t oc;
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_ONBOARD_TELEM_LEN, d.len());
            TEST_ASSERT_FALSE(d.onboard_command(oc));          /* telemetry is never a command */
        }
        TEST_ASSERT_EQUAL_INT(1, got);
    }
    for (int i = 0; i < TOF_VECTOR_COUNT; ++i) {
        int got = 0;
        for (size_t k = 0; k < sizeof(TOF_VECTORS[i].frame); ++k) {
            if (!d.feed(TOF_VECTORS[i].frame[k])) continue;
            got++;
            TEST_ASSERT_EQUAL_UINT8(PURSUIT_TOF_LEN, d.len());
            TEST_ASSERT_EQUAL_MEMORY(TOF_VECTORS[i].bytes, d.payload(), PURSUIT_TOF_LEN);
        }
        TEST_ASSERT_EQUAL_INT(1, got);
    }
}

/* The companion's telemetry builder: validity drives the flags and zeroes what it does not have, the codes are
 * bounded, the zone words never carry the reserved state, and the packet passes its own validator. */
void test_onboard_telemetry_build_follows_the_validity_rules()
{
    OnboardTelemIn in;
    in.mode = COMP_FOLLOW;
    in.reason = PURSUIT_REASON_KEEPOUT;
    in.shield = PURSUIT_SHIELD_ACTIVE | PURSUIT_SHIELD_KEEPOUT;
    in.source = SRC_UART;
    in.light = PURSUIT_SHOW_LOCKED;
    in.temp_c = 41;
    in.lq = 97;
    in.land_in_s = -1.0f;
    in.fc_hz = 50;
    in.seq = 9;
    in.clock_ms = 70000;
    in.echo_t_ms = 69990;
    in.echo_age_ms = 12;
    in.height_valid = true;
    in.height_m = 0.812f;
    in.vz_ms = -0.05f;
    in.flow_valid = false;                     /* no flow: the velocities go out as 0 whatever they hold */
    in.vx_ms = 0.3f;
    in.vy_ms = -0.2f;
    in.roll_deg = 2.5f;
    in.pitch_deg = -1.25f;
    in.yaw_deg = -90.0f;
    in.vbat_valid = true;
    in.vbat_v = 3.81f;
    in.ibat_a = 5.5f;
    in.throttle = 0.47f;
    in.range_m = 0.83f;
    in.front = pursuit_zone_word(PURSUIT_ZONE_VALID, 1430);
    in.rear = pursuit_zone_word(PURSUIT_ZONE_RESERVED, 0);
    in.status = PURSUIT_ST_FC_ARMED | PURSUIT_ST_ATT_VALID | PURSUIT_ST_FLOW_VALID;   /* FLOW_VALID wrongly set */
    pursuit_onboard_telem_t t;
    onboard_telem_build(in, &t);
    TEST_ASSERT_TRUE(pursuit_onboard_telem_valid((const uint8_t *)&t, sizeof(t)));
    TEST_ASSERT_EQUAL_INT16(812, t.height_mm);
    TEST_ASSERT_EQUAL_INT16(-50, t.vz_mms);
    TEST_ASSERT_EQUAL_INT16(0, t.vx_mms);
    TEST_ASSERT_EQUAL_INT16(0, t.vy_mms);
    TEST_ASSERT_EQUAL_UINT16(0, t.status & PURSUIT_ST_FLOW_VALID);
    TEST_ASSERT_TRUE(t.status & PURSUIT_ST_HEIGHT_VALID);
    TEST_ASSERT_TRUE(t.status & PURSUIT_ST_VBAT_VALID);
    TEST_ASSERT_EQUAL_INT16(250, t.roll_cdeg);
    TEST_ASSERT_EQUAL_UINT16(27000, t.yaw_cdeg);
    TEST_ASSERT_EQUAL_UINT16(3810, t.vbat_mv);
    TEST_ASSERT_EQUAL_UINT16(470, t.throttle_pm);
    TEST_ASSERT_EQUAL_UINT32(PURSUIT_ZONE_BLIND, pursuit_zone_state(t.rear));   /* never the reserved state */
    TEST_ASSERT_EQUAL_UINT8(12, t.echo_age_ms);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LAND_IN_NONE, t.land_in_ds);
    in.height_valid = false;                   /* no height, no attitude, a bad mode and link quality */
    in.status = 0;
    in.mode = 99;
    in.lq = 150;
    in.land_in_s = 4.2f;
    onboard_telem_build(in, &t);
    TEST_ASSERT_TRUE(pursuit_onboard_telem_valid((const uint8_t *)&t, sizeof(t)));
    TEST_ASSERT_EQUAL_INT16(0, t.height_mm);
    TEST_ASSERT_EQUAL_INT16(0, t.roll_cdeg);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_MODE_IDLE, t.mode);
    TEST_ASSERT_EQUAL_UINT8(PURSUIT_LQ_UNKNOWN, t.lq);
    TEST_ASSERT_EQUAL_UINT8(42, t.land_in_ds);
    uint8_t f[UART_MAX_FRAME];
    TEST_ASSERT_EQUAL_UINT32(UART_ONBOARD_TELEM_FRAME, uart_frame_encode(SRC_UART, &t, (uint8_t)sizeof(t), f, sizeof(f)));
}

int main()
{
    UNITY_BEGIN();
    RUN_TEST(test_frame_round_trip_command_and_telemetry);
    RUN_TEST(test_frame_encode_refuses_unknown_lengths_and_small_buffers);
    RUN_TEST(test_frame_bytes_are_pinned_for_the_board_implementation);
    RUN_TEST(test_laptop_packets_framed_decode_unchanged);
    RUN_TEST(test_resync_after_random_noise);
    RUN_TEST(test_false_sync_with_valid_length_does_not_hide_the_next_frame);
    RUN_TEST(test_truncated_frame_then_good_frame);
    RUN_TEST(test_every_single_bit_error_is_rejected_and_the_next_frame_survives);
    RUN_TEST(test_framed_but_invalid_packet_is_not_a_command);
    RUN_TEST(test_unknown_lengths_are_skipped);
    RUN_TEST(test_long_noisy_stream_recovers_every_frame_and_invents_none);
    RUN_TEST(test_arb_acquire_first_alive_uart_wins_a_tie);
    RUN_TEST(test_arb_live_source_is_never_preempted);
    RUN_TEST(test_arb_switch_needs_full_timeout_and_500_ms_qualified);
    RUN_TEST(test_arb_never_switches_in_takeoff_or_any_landing);
    RUN_TEST(test_seq_baseline_resets_on_switch);
    RUN_TEST(test_wifi_takes_over_only_after_500_ms_alive);
    RUN_TEST(test_replayed_packet_does_not_keep_a_source_alive);
    RUN_TEST(test_older_packets_do_not_keep_a_source_alive);
    RUN_TEST(test_info_byte_and_telemetry_echo_follow_the_active_source);
    RUN_TEST(test_v1_parity_without_a_uart_source);
    RUN_TEST(test_inactive_source_never_mixes_into_commands_or_light);
    RUN_TEST(test_onboard_board_takes_over_when_the_laptop_dies_in_flight);
    RUN_TEST(test_late_board_waits_500_ms_while_the_companion_holds);
    RUN_TEST(test_no_switch_during_landing_and_new_source_needs_its_own_arm_cycle);
    RUN_TEST(test_arm_edge_on_the_switch_pass_never_takes_off);
    RUN_TEST(test_source_switch_drops_the_old_lock_claim);
    RUN_TEST(test_onboard_frames_follow_the_frame_rule);
    RUN_TEST(test_onboard_command_frame_bytes_are_pinned);
    RUN_TEST(test_onboard_lengths_name_the_payload);
    RUN_TEST(test_onboard_frames_are_never_laptop_commands);
    RUN_TEST(test_onboard_line_load_is_within_15_percent);
    RUN_TEST(test_deframer_takes_every_onboard_vector);
    RUN_TEST(test_onboard_telemetry_build_follows_the_validity_rules);
    return UNITY_END();
}
