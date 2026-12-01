/* The companion in the loop: firmware/src/companion compiled for the host and driven, once per simulated millisecond,
 * by Simulink's C Caller block (fcsil.h). Every 20th call runs one pass of main_companion.cpp loop().
 *
 * Compiled from the same sources as the XIAO image (build.sh): Companion, HeightKF, FlowVelocity, AccScaleLearner,
 * VelocityBound and the shield, TofProcessor and TofFramePacer, FcLink, MspParser, CommandArbiter, UartDeframer,
 * link_loss_policy, light_for, AltitudeHold. The one companion file a host cannot compile is main_companion.cpp
 * (Arduino, Wi-Fi, UART and I2C drivers, FreeRTOS). This file stands in for it, statement for statement, with the
 * hardware replaced by the arrays the Simulink blocks fill and read. It holds no control logic of its own:
 *
 *   main_companion.cpp                        here
 *   make_config(), setup()                    Harness() from the run configuration (fcsil.h FCSIL_CFG_*)
 *   FC.read() in drain_fc()                   fc_rx bytes queued as they arrive; drained at the pass with its now
 *   on_flow_rx() (UART event task)            a 3901-L0X frame fed at the millisecond it arrives
 *   tof_hw_snapshot() (task on core 0)        the TofRaw the hardware task would leave, updated when a frame is read
 *   AI.read() in read_command()               MaixCAM UART frames queued at their arrival time; drained at the pass
 *   FC.write(SET_RAW_RC), FC.write(poll)      bytes returned in fc_tx at the pass
 *   AI.write(telemetry, ToF frame)            bytes appended to the ring returned in ai_ring
 *   millis(), micros()                        the simulation clock (sens[FCSIL_S_T_MS])
 *   ap_start() / ap_stop()                    ap_up only (no radio is simulated; wifi_may_run() decides as on the XIAO)
 *   status-light strip, chip temperature      the pattern light_for() chose; PURSUIT_TEMP_UNKNOWN
 *   Preferences (flash)                       the stored hover_seed, flow scale and mask from the configuration
 *
 * Not modelled: the USB console and its bench keys, the flow calibration routine (its result is passed in as the
 * stored scale), UDP to a laptop (no laptop in the onboard build's flights), the loop's sleep jitter (each pass is
 * exactly 20 ms after the last).
 */
#include <math.h>
#include <stdint.h>
#include <string.h>

#include <deque>
#include <vector>

#include "companion/companion.h"
#include "companion/companion_io.h"
#include "companion/fc_link.h"
#include "companion/msp.h"
#include "companion/source_arbiter.h"
#include "companion/status_light.h"
#include "companion/tof.h"
#include "companion/uart_frame.h"
#include "pursuit_link.h"

#include "fcsil.h"

namespace {
/* The constants of main_companion.cpp's anonymous namespace. Keep them equal to that file. */
constexpr uint32_t PERIOD_MS = 20;
constexpr uint32_t RANGE_STALE_MS = 200;
constexpr uint32_t IMU_STALE_MS = 100;
constexpr size_t AI_RX_PER_PASS = 512;
constexpr float LANDED_LENS_M_DEFAULT = 0.0034f;
constexpr int RING = 512;

struct PendingFrame {
    uint32_t at_ms;
    std::vector<uint8_t> bytes;
};

struct Harness {
    bool laptop_bench;
    float landed_lens_m;
    Companion comp;
    MspParser fc_rx;
    FcLink fc;
    CommandArbiter arb;
    UartDeframer ai_rx;
    uint32_t ai_telem_seq = 0;
    TofFramePacer tof_pacer;
    uint32_t onboard_rx_ms = 0, onboard_echo = 0, onboard_bad = 0;
    FlowAccumulator flow_acc;
    RangeSample range;
    uint32_t flow_frame_ms = 0;
    bool flow_any = false;
    AccScaleLearner acc_learn;
    uint32_t acc_learn_ms = 0;
    TofProcessor tofp;
    TofResult tofr;
    RateMeter tof_rate;
    uint32_t tof_front_seen = 0;
    ArmCmd arm_last = ARM_CMD_NONE;
    uint32_t arm_last_ms = 0;
    bool ap_up = false;
    uint32_t range_count_used = 0;
    uint8_t light_shown = PURSUIT_SHOW_OFF;
    CompanionOutput last_out{};
    bool started = false;
    uint32_t next = 0;
    uint32_t last_us = 0;
    uint32_t loops = 0;
    /* the hardware around it */
    TofRaw raw;
    double last_range_frame = -1, last_flow_frame = -1, last_front_frame = -1, last_rear_frame = -1;
    double last_ai_id = 0;
    std::vector<uint8_t> fc_in;                 /* flight controller UART receive buffer */
    std::deque<uint8_t> ai_in;                  /* MaixCAM UART receive buffer */
    std::deque<PendingFrame> ai_wire;           /* MaixCAM frames on their way */
    uint8_t ring[RING];
    double ring_total = 0;
    double out[FCSIL_COMP_OUT_N];

    explicit Harness(const CompanionConfig &c, bool bench, float lens) : laptop_bench(bench), landed_lens_m(lens),
                                                                         comp(c) {
        memset(ring, 0, sizeof(ring));
        memset(out, 0, sizeof(out));
    }
};

Harness *H = nullptr;
bool g_new_run = true;

/* main_companion.cpp make_config() */
CompanionConfig make_config(const double *cfg)
{
    const bool bench = cfg[FCSIL_CFG_LAPTOP_BENCH] > 0.5;
    CompanionConfig c;
    c.front_tof_required = !bench;
    c.wifi_in_flight = bench;
    c.takeoff_onboard_only = !bench;
    c.hover_seed_measured = false;          /* until flash holds a measured seed (setup) */
    if (cfg[FCSIL_CFG_LAND_HEIGHT] > 0.0) c.land_height_m = (float)cfg[FCSIL_CFG_LAND_HEIGHT];
    if (cfg[FCSIL_CFG_MAX_THROTTLE] > 0.0) c.max_throttle = (float)cfg[FCSIL_CFG_MAX_THROTTLE];   /* trials only */
    return c;
}

Harness *make_harness(const double *cfg)
{
    const bool bench = cfg[FCSIL_CFG_LAPTOP_BENCH] > 0.5;
    const float lens = cfg[FCSIL_CFG_LANDED_LENS_M] > 0.0 ? (float)cfg[FCSIL_CFG_LANDED_LENS_M] : LANDED_LENS_M_DEFAULT;
    Harness *h = new Harness(make_config(cfg), bench, lens);
    /* setup(): load_flow_calibration(), load_hover_seed(), load_tof_mask(); tof_hw_begin(); ap_start() on the bench */
    h->comp.set_flow_calibration((float)cfg[FCSIL_CFG_FLOW_SX], (float)cfg[FCSIL_CFG_FLOW_SY], false);
    /* load_hover_seed() takes only 0.25 to 0.75 from flash, and the 'h' console key the same. The aircraft at the motor
     * test's GO limit hovers near 0.79 on a full cell with sag compensation on (pursuit_params.m), so the harness stores
     * the seed it is given: finding in docs/record/notes/sil.md. Every other line of setup() is as on the XIAO. */
    const float seed = (float)cfg[FCSIL_CFG_HOVER_SEED];
    if (seed > 0.05f && seed < 0.95f && cfg[FCSIL_CFG_SEED_MEASURED] > 0.5) h->comp.set_hover_seed(seed, true);
    uint16_t mask[PURSUIT_TOF_ZONES];
    for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i) mask[i] = (uint16_t)(cfg[FCSIL_CFG_MASK_MM] > 0 ? cfg[FCSIL_CFG_MASK_MM] : 0);
    h->tofp.set_mask(mask);
    if (bench) h->ap_up = true;
    return h;
}

void ring_write(Harness *h, const uint8_t *b, size_t n)
{
    for (size_t i = 0; i < n; ++i) {
        h->ring[(uint64_t)h->ring_total % RING] = b[i];
        h->ring_total += 1.0;
    }
}

/* main_companion.cpp offer_command() */
bool offer_command(Harness *h, CmdSource src, const pursuit_cmd_t &c, uint32_t now, pursuit_cmd_t &out)
{
    ArbEvent ev;
    const bool take = h->arb.offer(src, c, now, h->comp.mode(), ev);
    if (ev == ARB_SWITCHED) h->comp.on_source_switch();
    if (take) out = c;
    return take;
}

/* main_companion.cpp read_command(): the UART only (no laptop is in the air in the onboard build) */
bool read_command(Harness *h, CompanionInput &in, uint32_t now)
{
    bool got = false;
    const ArbEvent ev = h->arb.tick(now, h->comp.mode());
    if (ev == ARB_SWITCHED) h->comp.on_source_switch();
    for (size_t i = 0; i < AI_RX_PER_PASS && !h->ai_in.empty(); ++i) {
        const uint8_t b = h->ai_in.front();
        h->ai_in.pop_front();
        if (!h->ai_rx.feed(b)) continue;
        pursuit_onboard_cmd_t oc;
        if (!h->ai_rx.onboard_command(oc)) {
            h->onboard_bad++;
            continue;
        }
        if (offer_command(h, SRC_UART, onboard_cmd_to_link(oc), now, in.cmd)) {
            got = true;
            in.cmd_has_frame = true;
            in.cmd_frame_age_ms = pursuit_onboard_frame_age_ms(&oc);
            in.cmd_frame = oc.frame;
            h->onboard_rx_ms = now;
            h->onboard_echo = oc.t_ms;
        }
    }
    return got;
}

/* main_companion.cpp send_telemetry(): the UART copy (the laptop's UDP copy needs the access point and a laptop) */
void send_telemetry(Harness *h, const CompanionInput &in, const CompanionOutput &o, uint32_t now, const RangeSample &rs,
                    uint16_t i2c_errors)
{
    const FcState &s = h->fc.state();
    OnboardTelemIn ti;
    ti.mode = o.mode;
    ti.reason = o.reason;
    ti.shield = o.shield;
    ti.source = (uint8_t)h->arb.active();
    ti.light = h->light_shown;
    ti.temp_c = PURSUIT_TEMP_UNKNOWN;
    ti.lq = (s.rc_ms && (uint32_t)(now - s.rc_ms) < 2000u) ? lq_from_us(s.rc_lq_us) : (uint8_t)PURSUIT_LQ_UNKNOWN;
    ti.land_in_s = o.land_in_s;
    ti.fc_hz = h->fc.replies_per_s(now);
    ti.seq = h->ai_telem_seq++;
    ti.clock_ms = now;
    ti.echo_t_ms = h->onboard_echo;
    ti.echo_age_ms = h->onboard_echo ? (uint32_t)(now - h->onboard_rx_ms) : 0;
    ti.height_valid = o.height_valid;
    ti.height_m = o.height_m;
    ti.vz_ms = o.vz_ms;
    ti.flow_valid = o.flow_valid;
    ti.vx_ms = o.vx_ms;
    ti.vy_ms = o.vy_ms;
    ti.roll_deg = s.roll_deg;
    ti.pitch_deg = s.pitch_deg;
    ti.yaw_deg = s.yaw_deg;
    ti.vbat_valid = in.vbat_age_s < 2.0f && s.vbat > 0.5f;
    ti.vbat_v = s.vbat;
    ti.ibat_a = s.ibat;
    ti.throttle = o.throttle;
    ti.range_m = rs.valid(now, RANGE_STALE_MS) ? rs.m : 0.0f;
    ti.front = h->tofr.front_word;
    ti.rear = h->tofr.rear_word;
    uint16_t st = 0;
    if (in.fc_armed) st |= PURSUIT_ST_FC_ARMED;
    if (in.fc_override_on) st |= PURSUIT_ST_FC_OVERRIDE;
    if (in.fc_alive) st |= PURSUIT_ST_FC_ALIVE;
    if (in.fc_override_known) st |= PURSUIT_ST_FC_BOXES;
    if (h->comp.latched()) st |= PURSUIT_ST_LATCHED;
    if (h->acc_learn.learned()) st |= PURSUIT_ST_ACC_LEARNED;
    if (o.height_raw) st |= PURSUIT_ST_HEIGHT_RAW;
    if (in.att_valid) st |= PURSUIT_ST_ATT_VALID;
    if (h->fc.arming_acked() == ARM_CMD_HOLD) st |= PURSUIT_ST_ARMING_HELD;
    if (h->ap_up) st |= PURSUIT_ST_WIFI_ON;
    if (h->comp.batt_cap()) st |= PURSUIT_ST_BATT_CAP;
    if (h->comp.batt_land()) st |= PURSUIT_ST_BATT_LAND;
    if (h->comp.frame_stale()) st |= PURSUIT_ST_FRAME_STALE;
    ti.status = st;
    pursuit_onboard_telem_t t;
    onboard_telem_build(ti, &t);
    uint8_t frame[UART_MAX_FRAME];
    size_t fn = uart_frame_encode(h->arb.info(now), &t, (uint8_t)sizeof(t), frame, sizeof(frame));
    if (fn) ring_write(h, frame, fn);
    pursuit_tof_t f;
    if (h->tof_pacer.pass(h->tofr, now, i2c_errors, f)) {
        fn = uart_frame_encode(h->arb.info(now), &f, (uint8_t)sizeof(f), frame, sizeof(frame));
        if (fn) ring_write(h, frame, fn);
    }
}

void put_bytes(double *dst, const uint8_t *b, size_t n, size_t cap)
{
    size_t k = (size_t)dst[0];
    for (size_t i = 0; i < n && k < cap - 1; ++i) dst[1 + k++] = b[i];
    dst[0] = (double)k;
}

/* One pass of main_companion.cpp loop(), from "drain_fc(now)" to the Wi-Fi decision. */
void pass(Harness *h, uint32_t now, double *fc_tx)
{
    const uint32_t now_us = now * 1000u;
    float dt = (uint32_t)(now_us - h->last_us) * 1e-6f;
    h->last_us = now_us;
    if (dt < 0.001f) dt = 0.001f;
    h->loops++;

    /* drain_fc(now) */
    for (uint8_t b : h->fc_in)
        if (h->fc_rx.feed(b)) h->fc.on_frame(h->fc_rx, now);
    h->fc_in.clear();
    const FcState &s = h->fc.state();
    CompanionInput in{};
    RangeSample rs;
    uint32_t flow_ms = 0;
    bool flow_seen = false;
    rs = h->range;
    in.flow_new = h->flow_acc.take(in.flow_x, in.flow_y, in.flow_quality, in.flow_dt_s);
    flow_ms = h->flow_frame_ms;
    flow_seen = h->flow_any;

    if (s.imu_ms != h->acc_learn_ms && s.imu_ms != 0) {
        const float idt = h->acc_learn_ms ? (s.imu_ms - h->acc_learn_ms) / 1000.0f : 0.0f;
        h->acc_learn_ms = s.imu_ms;
        const bool disarmed = s.status_ok && !s.armed && (now - s.status_ms) < 500;
        h->acc_learn.add(s.acc[0], s.acc[1], s.acc[2], s.gyro_dps[0], s.gyro_dps[1], s.gyro_dps[2], disarmed, idt);
    }

    in.new_cmd = read_command(h, in, now);
    in.cmd_source = (uint8_t)h->arb.active();
    in.range_m = rs.m;
    in.range_valid = rs.valid(now, RANGE_STALE_MS);
    in.range_new = rs.count != h->range_count_used;
    h->range_count_used = rs.count;
    in.range_same_n = rs.same_n;
    in.range_age_s = in.range_valid ? (int32_t)(now - rs.ms) * 0.001f : 0.0f;
    in.range_frames_ok = rs.streaming(now, RANGE_STALE_MS);
    in.flow_streaming = flow_seen && (int32_t)(now - flow_ms) < (int32_t)RANGE_STALE_MS;
    in.roll_deg = s.roll_deg;
    in.pitch_deg = s.pitch_deg;
    in.att_valid = h->fc.attitude_fresh(now);
    in.imu_valid = h->acc_learn.learned() && (now - s.imu_ms) < IMU_STALE_MS;
    in.acc_learned = h->acc_learn.learned();
    const float lsb = h->acc_learn.learned() ? h->acc_learn.lsb_per_g() : 0.0f;
    in.acc_x_g = lsb > 0.0f ? s.acc[0] / lsb : 0.0f;
    in.acc_y_g = lsb > 0.0f ? s.acc[1] / lsb : 0.0f;
    in.acc_z_g = lsb > 0.0f ? s.acc[2] / lsb : 1.0f;
    in.gyro_roll_dps = s.gyro_dps[0];
    in.gyro_pitch_dps = s.gyro_dps[1];
    in.gyro_yaw_dps = s.gyro_dps[2];
    in.fc_disarmed_seen = s.disarmed_seen;
    in.fc_armed = s.status_ok && s.armed && (now - s.status_ms) < 500;
    in.fc_disarmed = s.status_ok && !s.armed && (now - s.status_ms) < 500;
    in.fc_override_on = s.override_on && (now - s.status_ms) < 500;
    in.fc_override_known = h->fc.boxes_known() && h->fc.override_index() >= 0;
    in.fc_profile_ok = h->fc.profiles_ok();
    in.fc_alive = h->fc.alive(now);
    in.vbat = s.vbat;
    in.vbat_age_s = s.analog_ms ? (uint32_t)(now - s.analog_ms) * 0.001f : 1e9f;
    in.ibat_a = s.ibat;
    in.mah_drawn = s.mah;
    in.wifi_on = h->ap_up;

    /* range sensors: the hardware task's newest frames, classified with last pass's height (tof_floor_height) */
    const TofRaw raw = h->raw;
    const uint8_t pm = h->comp.mode();
    const bool low_mode = pm == COMP_IDLE || pm == COMP_GROUNDED || pm == COMP_HANDBACK || pm == COMP_TAKEOFF ||
                          pm == COMP_BLIND_LAND;
    float hm = 0.0f;
    const bool hvalid = tof_floor_height(h->last_out.height_valid, h->last_out.height_m, low_mode, h->landed_lens_m, hm);
    const float hs = h->last_out.height_valid ? h->last_out.height_sigma_m : 0.0f;   /* main_companion.cpp: the same */
    h->tofp.process(raw, now, !h->laptop_bench, hvalid, hm, in.att_valid, in.roll_deg, in.pitch_deg, h->tofr, hs);
    if (raw.f.frame != h->tof_front_seen) {
        h->tof_front_seen = raw.f.frame;
        h->tof_rate.event(now);
    }
    in.tof = h->tofr.view;

    const CompanionOutput o = h->comp.step(in, dt);
    h->last_out = o;

    const ArmCmd ac = arming_command(in.fc_armed, in.fc_disarmed, o.arming_hold, o.ground_disarm, h->arm_last,
                                     (uint32_t)(now - h->arm_last_ms));
    if (ac != ARM_CMD_NONE) {
        h->fc.send_arming(ac);
        h->arm_last = ac;
        h->arm_last_ms = now;
    }

    uint8_t frame[MSP_MAX_PAYLOAD + 8];
    const bool parked = s.status_ok && !s.armed && (now - s.disarmed_since_ms) > 5000 &&
                        (o.mode == COMP_IDLE || o.mode == COMP_GROUNDED || o.mode == COMP_HANDBACK);
    const bool rc_sent = o.stream && !parked;
    if (rc_sent) put_bytes(fc_tx, frame, msp_set_raw_rc(frame, o.ch, 4), FCSIL_BYTES_N);
    const size_t n = h->fc.poll(frame, sizeof(frame));
    if (n) put_bytes(fc_tx, frame, n, FCSIL_BYTES_N);

    /* light_tick(): no strip fitted as ordered, the decision still goes to telemetry */
    h->light_shown = light_for(light_input(h->comp, in)).show;
    send_telemetry(h, in, o, now, rs, raw.i2c_errors);

    /* Wi-Fi only while Betaflight reports disarmed (FRONTIER 2.3) */
    const bool on_ground = o.mode == COMP_IDLE || o.mode == COMP_GROUNDED || o.mode == COMP_HANDBACK;
    const bool want_ap = wifi_may_run(h->laptop_bench, in.fc_disarmed, (uint32_t)(now - s.disarmed_since_ms), on_ground);
    if (want_ap && !h->ap_up) h->ap_up = true;
    else if (!want_ap && h->ap_up) h->ap_up = false;

    double *q = h->out;
    q[FCSIL_O_STREAM] = o.stream;
    q[FCSIL_O_MODE] = o.mode;
    q[FCSIL_O_THR] = o.throttle;
    for (int i = 0; i < 4; ++i) q[FCSIL_O_CH0 + i] = o.ch[i];
    q[FCSIL_O_H] = o.height_m;
    q[FCSIL_O_HVALID] = o.height_valid;
    q[FCSIL_O_VZ] = o.vz_ms;
    q[FCSIL_O_VX] = o.vx_ms;
    q[FCSIL_O_VY] = o.vy_ms;
    q[FCSIL_O_FLOWV] = o.flow_valid;
    q[FCSIL_O_HRAW] = o.height_raw;
    q[FCSIL_O_REASON] = o.reason;
    q[FCSIL_O_SHIELD] = o.shield;
    q[FCSIL_O_ARMHOLD] = o.arming_hold;
    q[FCSIL_O_GDISARM] = o.ground_disarm;
    q[FCSIL_O_LANDIN] = o.land_in_s;
    q[FCSIL_O_RCSENT] = rc_sent;
    q[FCSIL_O_PARKED] = parked;
    q[FCSIL_O_REFUSED] = h->comp.takeoff_refused();
    q[FCSIL_O_REFUSAL] = h->comp.refusal();
    q[FCSIL_O_STALE] = h->comp.frame_stale();
    q[FCSIL_O_TOFBLIND] = h->comp.tof_blind();
    q[FCSIL_O_INTERLOCK] = h->comp.interlock();
    q[FCSIL_O_BCAP] = h->comp.batt_cap();
    q[FCSIL_O_BLAND] = h->comp.batt_land();
    q[FCSIL_O_LATCHED] = h->comp.latched();
    q[FCSIL_O_HAVECMD] = h->comp.have_cmd();
    q[FCSIL_O_CMDAGE] = h->comp.cmd_age_s();
    q[FCSIL_O_SRC] = (double)h->arb.active();
    q[FCSIL_O_FSTATE] = h->tofr.view.front.state;
    q[FCSIL_O_FD] = h->tofr.view.front.d_m < 100.0f ? h->tofr.view.front.d_m : -1.0;
    q[FCSIL_O_FGUARD] = h->tofr.view.front.guard_m;
    q[FCSIL_O_RSTATE] = h->tofr.view.rear.state;
    q[FCSIL_O_RD] = h->tofr.view.rear.d_m < 100.0f ? h->tofr.view.rear.d_m : -1.0;
    q[FCSIL_O_LIGHT] = h->light_shown;
    q[FCSIL_O_RANGEV] = in.range_valid;
    q[FCSIL_O_RANGE] = in.range_m;
    q[FCSIL_O_ATTV] = in.att_valid;
    q[FCSIL_O_IMUV] = in.imu_valid;
    q[FCSIL_O_ACCL] = in.acc_learned;
    q[FCSIL_O_FCARMED] = in.fc_armed;
    q[FCSIL_O_FCALIVE] = in.fc_alive;
    q[FCSIL_O_ARMCMD] = (double)ac;
    q[FCSIL_O_NEWCMD] = in.new_cmd;
    const pursuit_cmd_t &lc = h->comp.last_cmd();
    q[FCSIL_O_CROLL] = lc.roll;
    q[FCSIL_O_CPITCH] = lc.pitch;
    q[FCSIL_O_CYAW] = lc.yaw_rate;
    q[FCSIL_O_CALT] = lc.alt_sp;
    q[FCSIL_O_CFLAGS] = lc.flags;
    q[FCSIL_O_FAGE] = in.new_cmd ? (double)in.cmd_frame_age_ms : q[FCSIL_O_FAGE];
    q[FCSIL_O_HOLDSP] = h->comp.hold_setpoint_m();
    q[FCSIL_O_PROBE] = h->comp.reseat_probe_active();
    q[FCSIL_O_FLOOROFF] = h->comp.floor_offset_m();
    q[FCSIL_O_RPS] = h->fc.replies_per_s(now);
    q[FCSIL_O_DT] = dt;
    q[FCSIL_O_AIFRAMES] = h->ai_rx.frames();
    q[FCSIL_O_WIFI] = h->ap_up;
    q[FCSIL_O_FVALIDZ] = h->tofr.front_valid_zones;
    q[FCSIL_O_AICRC] = h->ai_rx.crc_errors();
    q[FCSIL_O_LOOPS] = h->loops;
}
}

extern "C" {

void fcsil_bf_new_run(void);
void fcsil_new_run(void)
{
    g_new_run = true;
    fcsil_bf_new_run();
}

double fcsil_default(int which)
{
    const CompanionConfig c;
    switch (which) {
    case 0: return c.hover_seed;
    case 1: return c.max_throttle;
    case 2: return c.land_height_m;
    default: return 0.0;
    }
}

void fcsil_companion(const double *cfg, const double *sens, const double *fc_rx, const double *ai_cmd, double *out,
                     double *fc_tx, double *ai_ring)
{
    const uint32_t now = (uint32_t)llround(sens[FCSIL_S_T_MS]);
    if (g_new_run || H == nullptr || (H->started && now < H->next - PERIOD_MS)) {
        delete H;
        H = make_harness(cfg);
        g_new_run = false;
    }
    Harness *h = H;
    fc_tx[0] = 0.0;
    const bool ai_dead = sens[FCSIL_S_AI_DEAD] > 0.5;

    /* flight controller UART: whatever Betaflight's replies put on the line this millisecond */
    const int nfc = (int)fc_rx[0];
    for (int i = 0; i < nfc && i < FCSIL_BYTES_N - 1; ++i) h->fc_in.push_back((uint8_t)fc_rx[1 + i]);

    /* MaixCAM UART: a new frame from the vision board travels until its arrival time */
    if (ai_cmd[0] != h->last_ai_id) {
        h->last_ai_id = ai_cmd[0];
        const int nb = (int)ai_cmd[2];
        if (!ai_dead && nb > 0 && nb <= FCSIL_AICMD_N - 3) {
            PendingFrame p;
            p.at_ms = (uint32_t)llround(ai_cmd[1]);
            for (int i = 0; i < nb; ++i) p.bytes.push_back((uint8_t)ai_cmd[3 + i]);
            h->ai_wire.push_back(p);
        }
    }
    if (ai_dead) h->ai_wire.clear();
    while (!h->ai_wire.empty() && (int32_t)(now - h->ai_wire.front().at_ms) >= 0) {
        for (uint8_t b : h->ai_wire.front().bytes) h->ai_in.push_back(b);
        h->ai_wire.pop_front();
    }

    /* on_flow_rx(): the 3901-L0X frames that arrived this millisecond */
    if (sens[FCSIL_S_RANGE_FRAME] != h->last_range_frame) {
        h->last_range_frame = sens[FCSIL_S_RANGE_FRAME];
        if (h->last_range_frame > 0)
            h->range.on_frame((uint8_t)sens[FCSIL_S_RANGE_Q], (int32_t)llround(sens[FCSIL_S_RANGE_MM]), now);
    }
    if (sens[FCSIL_S_FLOW_FRAME] != h->last_flow_frame) {
        h->last_flow_frame = sens[FCSIL_S_FLOW_FRAME];
        if (h->last_flow_frame > 0) {
            h->flow_acc.add((int32_t)llround(sens[FCSIL_S_FLOW_DX]), (int32_t)llround(sens[FCSIL_S_FLOW_DY]),
                            (uint8_t)sens[FCSIL_S_FLOW_Q], now * 1000u);
            h->flow_frame_ms = now;
            h->flow_any = true;
        }
    }

    /* the ToF hardware task (tof_hw.cpp): the raw results it leaves for tof_hw_snapshot() */
    TofRaw &r = h->raw;
    r.front_found = sens[FCSIL_S_FRONT_FOUND] > 0.5;
    r.front_ok = sens[FCSIL_S_FRONT_OK] > 0.5;
    r.rear_fitted = sens[FCSIL_S_REAR_FITTED] > 0.5;
    r.rear_ok = sens[FCSIL_S_REAR_OK] > 0.5;
    r.i2c_errors = (uint16_t)sens[FCSIL_S_I2C_ERRORS];
    if (r.front_ok && sens[FCSIL_S_FRONT_FRAME] != h->last_front_frame) {
        h->last_front_frame = sens[FCSIL_S_FRONT_FRAME];
        r.f.frame++;
        r.f.ms = now;
        for (int i = 0; i < (int)TOF_FRONT_ZONES; ++i) {
            r.f.mm[i] = (int16_t)llround(sens[FCSIL_S_FRONT_MM + i]);
            r.f.status[i] = (uint8_t)sens[FCSIL_S_FRONT_ST + i];
            r.f.ntarget[i] = (uint8_t)sens[FCSIL_S_FRONT_NT + i];
            r.f.ambient[i] = (uint32_t)llround(sens[FCSIL_S_FRONT_AMB + i]);
        }
    }
    if (r.rear_fitted && r.rear_ok && sens[FCSIL_S_REAR_FRAME] != h->last_rear_frame) {
        h->last_rear_frame = sens[FCSIL_S_REAR_FRAME];
        r.r.frame++;
        r.r.ms = now;
        r.r.mm = (uint16_t)llround(sens[FCSIL_S_REAR_MM]);
        r.r.status = (uint8_t)sens[FCSIL_S_REAR_ST];
    }

    /* loop(): a pass every 20 ms */
    const uint32_t phase = (uint32_t)cfg[FCSIL_CFG_PASS_PHASE_MS] % PERIOD_MS;
    bool ran = false;
    if (!h->started) {
        if (now % PERIOD_MS == phase) {
            h->started = true;
            h->next = now;
            h->last_us = (now - PERIOD_MS) * 1000u;
        }
    }
    if (h->started && (int32_t)(now - h->next) >= 0) {
        h->next = loop_next(h->next, now, PERIOD_MS);
        pass(h, now, fc_tx);
        ran = true;
    }
    if (ai_dead) {                   /* nothing reaches a board with no power */
        h->ai_in.clear();
    }
    memcpy(out, h->out, sizeof(h->out));
    out[FCSIL_O_PASS] = ran ? 1.0 : 0.0;
    if (!ran) {
        out[FCSIL_O_RCSENT] = 0.0;
        out[FCSIL_O_ARMCMD] = 0.0;
        out[FCSIL_O_NEWCMD] = 0.0;
    }
    ai_ring[0] = h->ring_total;
    for (int i = 0; i < RING; ++i) ai_ring[1 + i] = h->ring[i];
}

}
