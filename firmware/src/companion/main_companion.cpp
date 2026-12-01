/* PURSUIT-1 companion: XIAO ESP32-S3, the safety computer of the onboard build, between the MaixCAM and a Betaflight
 * AIO (docs/review/FRONTIER_2026-11-21.md sections 2 and 6.2, docs/review/DECISIONS_2026-11-22.md).
 *
 *   MaixCAM Lite <--UART 460800, protocol v3 (uart_frame.h)--> XIAO --MSP v1, 115200--> AIO UART
 *     commands 30 Hz in; telemetry every pass and ToF frames 30 Hz out (one per front sensor frame)
 *   3901-L0X --MSP v2, 115200--> XIAO                (flow + range)
 *   VL53L5CX front (4x4, continuous, 30 Hz), VL53L1X rear (optional) --I2C 400 kHz--> XIAO   (tof_hw.h, a task on
 *     core 0)
 *   laptop --UDP 14550 (pursuit_cmd_t, v2)--> XIAO --UDP 14551 (pursuit_telem_t)--> laptop: only while the access
 *     point is up, which is only while Betaflight reports disarmed (the laptop bench build keeps it up in flight)
 *
 * Pins (XIAO ESP32-S3):
 *   D3 GPIO4  TX -> 1 kOhm -> AIO UART RX      D4 GPIO5  RX <- 1 kOhm <- AIO UART TX
 *   (not D6/D7: GPIO43/44 carry the ROM boot log at every reset, and Betaflight reads stray bytes while disarmed;
 *    the series resistors stop either board back-powering the other through its UART pins when only one is powered)
 *   D1 GPIO2  RX <- 3901-L0X TX        (the sensor needs no TX line)
 *   D2 GPIO3  -> 330 Ohm -> status-light strip DIN (optional; strapping pin, DIN is an input and pulls nothing; strip + from the AIO
 *             5V pad through a silicon diode, docs/BUILD.md s3a)
 *   v2 (2026-11-18): D8 GPIO7 TX -> 1 kOhm -> MaixCAM UART RX, D9 GPIO8 RX <- 1 kOhm <-
 *             MaixCAM UART TX, on UART2. The 3901-L0X input
 *             is on UART0 (D1): UART0 is the chip's console (ROM loader, ESP-IDF logs, panic output all write to it
 *             from any task), harmless on an RX-only input whose TX goes nowhere, but it would inject bytes mid-frame
 *             into a two-way link.
 *   D5 GPIO6  I2C SCL, D10 GPIO9 I2C SDA (the range sensors); D0 GPIO1 the rear sensor's XSHUT (not a strapping
 *             pin: held low, released only if a rear module is found on the bus, tof_hw.h)
 *   5V <- AIO 5V pad through a Schottky diode, GND common
 *   Commands from either link go through CommandArbiter (source_arbiter.h): one source in control, the other's
 *   packets ignored. The onboard build takes off only with the MaixCAM in control.
 *
 * Loop: 50 Hz. Each pass drains the flight controller and MaixCAM UARTs (and the UDP port while the access point is
 * up), takes the flow and range the 3901-L0X receive callback has collected and the newest time-of-flight frames, runs
 * Companion::step, and sends at most two MSP commands: MSP_SET_RAW_RC, and one poll (FcLink: MSP_MULTIPLE_MSP for
 * attitude, IMU, status, battery and RC) or, on the tick it is due, MSP_SET_ARMING_DISABLED. SET_RAW_RC is left out
 * when the step chose HANDBACK, and while parked (on the ground, disarmed for 5 s, so Betaflight's lost-model beeper
 * is not muted by a busy MSP port); the poll always goes. Betaflight handles one MSP command per port per
 * serial-task run, so two per 20 ms tick is the budget.
 *
 * The 3901-L0X is read in the UART's receive callback (onReceive, the core's UART event task), not in the loop, so
 * each flow frame is stamped within a fraction of a millisecond of arriving. Its outputs (FlowAccumulator,
 * RangeSample) are shared with the loop under flow_mux.
 *
 * Heat (2026-11-18): CPU at 160 MHz, and the loop SLEEPS (vTaskDelay through delay()) until the
 * next 20 ms tick instead of spinning on millis(), so the core idles in WAITI between passes. The work per pass is
 * measured (micros) and shown in the `v` readout as `work` (mean of the last 10 passes) and `wmax` (worst since the
 * last line), with the chip temperature; temperature also goes into telemetry (temp_c).
 *
 * USB console (115200): v readout on/off; c flow calibration; h <seed> store a measured hover_seed; m capture the
 * time-of-flight bench mask (2 s, empty room); M clear it; p bench stick pattern (gate 1); x stop SET_RAW_RC (gate 2).
 * Every one but v works only while Betaflight is known disarmed and the companion is on the ground.
 */
#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <WiFiUdp.h>
#include <esp_wifi.h>
#include <driver/gpio.h>
#include <stdlib.h>
#include <string.h>

#include "companion.h"
#include "companion_io.h"
#include "fc_link.h"
#include "msp.h"
#include "led_strip.h"
#include "pursuit_link.h"
#include "source_arbiter.h"
#include "status_light.h"
#include "tof.h"
#include "tof_hw.h"
#include "uart_frame.h"

#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "No secrets.h: cp firmware/include/secrets.h.example firmware/include/secrets.h and set PURSUIT_AP_PASS"
#endif

#ifndef PURSUIT_LAPTOP_BENCH
#define PURSUIT_LAPTOP_BENCH 0
#endif

namespace {
constexpr int PIN_FC_TX = 4, PIN_FC_RX = 5, PIN_FLOW_RX = 2;
constexpr int PIN_LED = 3;                 /* D2: status-light strip DIN (D0 is the rear sensor's XSHUT, tof_hw.h) */
constexpr int PIN_CAM_TX = 7, PIN_CAM_RX = 8; /* D8 / D9: the MaixCAM (UART2, 460800) */
constexpr size_t CAM_RX_PER_PASS = 512;    /* bytes drained per 20 ms pass: about 10 command frames, bounds the work */
constexpr size_t CAM_TX_BUFFER = 512;      /* a pass sends a 61 B telemetry frame and at most one 64 B ToF frame (125 B,
                                              inside the 128 B FIFO); the ring keeps a late pass from ever waiting */
constexpr uint8_t N_LEDS = 10;             /* canopy ridge strip, 200 LEDs/m; must match cad/frame_b/params.json led_count */
constexpr uint32_t CPU_MHZ = 160;          /* heat: 240 -> 160; Wi-Fi needs 80 or more */
constexpr uint32_t PERIOD_MS = 20;
constexpr uint32_t RANGE_STALE_MS = 200;
constexpr uint32_t IMU_STALE_MS = 100;
constexpr uint8_t FLOW_RX_TIMEOUT_SYMBOLS = 2; /* receive callback after 2 idle symbols (about 0.17 ms at 115200) */
constexpr int UDP_PER_PASS = 8;            /* review FW-03 */
constexpr float LANDED_LENS_M = 0.0034f;   /* the 3901-L0X lens above the floor when landed (8 mm feet and tape, est) */
constexpr bool LAPTOP_BENCH = PURSUIT_LAPTOP_BENCH != 0;

HardwareSerial &FC = Serial1;
HardwareSerial &FLOW = Serial0;           /* UART0, RX only: see the pin note above */
HardwareSerial &CAM = Serial2;            /* UART2: the MaixCAM */
WiFiUDP udp;
IPAddress peer;
bool have_peer = false;

CompanionConfig make_config()
{
    CompanionConfig c;
    c.front_tof_required = !LAPTOP_BENCH;
    c.wifi_in_flight = LAPTOP_BENCH;
    c.takeoff_onboard_only = !LAPTOP_BENCH;
    c.hover_seed_measured = false;          /* until flash holds a measured seed (setup) */
    return c;
}

Companion comp(make_config());
MspParser fc_rx;
MspParser flow_rx;                        /* used only inside on_flow_rx (the UART event task) */
FcLink fc;
CommandArbiter arb;                  /* which link flies it; per-source sequence gates (source_arbiter.h) */
UartDeframer cam_rx;
uint32_t cam_telem_seq = 0;
TofFramePacer tof_pacer;
uint32_t onboard_rx_ms = 0, onboard_echo = 0, onboard_bad = 0;
/* Shared between on_flow_rx (UART event task) and the loop: touch only inside flow_mux. */
portMUX_TYPE flow_mux = portMUX_INITIALIZER_UNLOCKED;
FlowAccumulator flow_acc;
RangeSample range;
uint32_t flow_frame_ms = 0;
bool flow_any = false;
AccScaleLearner acc_learn;
uint32_t acc_learn_ms = 0;            /* imu sample time last fed to the learner */
bool acc_reported = false;

TofProcessor tofp;
TofResult tofr;
RateMeter tof_rate;
uint32_t tof_front_seen = 0;
TofMaskCapture mask_cap;
uint32_t mask_until = 0;
bool tof_reported = false;

ArmCmd arm_last = ARM_CMD_NONE;
uint32_t arm_last_ms = 0;
bool ap_up = false;
uint32_t udp_foreign = 0;
bool pattern_on = false;              /* 'p': gate 1 stick pattern */
bool rc_off = false;                  /* 'x': gate 2, no SET_RAW_RC */

uint32_t range_count_used = 0;       /* new-sample detection: the height filter takes each range sample once */
Preferences prefs;
FlowCalibrator cal;
uint32_t cal_until = 0;
uint32_t telem_seq = 0;
bool watch = false;                  /* 'v' over USB: 5 Hz bench readout */
uint8_t light_shown = PURSUIT_SHOW_OFF; /* echoed in telemetry: what the person actually sees */
int8_t temp_c = PURSUIT_TEMP_UNKNOWN;
uint32_t temp_ms = 0;
uint32_t work_us_max = 0, work_us_sum = 0, led_us_max = 0;   /* `v` readout: per-pass cost */
uint8_t work_n = 0;
bool led_ok = false;
CompanionOutput last_out{};
char line[24];
uint8_t line_n = 0;

const char *const REASON_NAME[PURSUIT_REASON_COUNT] = {
    "none", "no command", "FC silent", "FC disarmed", "override off", "override unknown", "latched", "not level",
    "accelerometer not learned", "no height", "take-off aborted", "link lost", "frame stale", "vision failsafe",
    "released", "hold gesture", "land gesture", "battery cap", "battery land", "range sensor blind",
    "range sensor range short", "keep-out", "keep-out land", "range lost", "tip-over", "contact", "profile",
    "ground disarm", "handback"};

const char *reason_name(uint8_t r) { return r < PURSUIT_REASON_COUNT ? REASON_NAME[r] : "?"; }

void drain_fc(uint32_t now)
{
    while (FC.available()) {
        if (fc_rx.feed((uint8_t)FC.read())) fc.on_frame(fc_rx, now);
    }
}

/* 3901-L0X bytes, in the UART event task: called a couple of symbol times after each burst ends. Each frame is
 * stamped as it is parsed here, which is within a fraction of a millisecond of its arrival (the loop's 20 ms drain
 * gave every frame of a pass the same, late, time). UART reads stay outside the critical section. */
void on_flow_rx()
{
    uint8_t buf[64];
    int n;
    while ((n = FLOW.read(buf, sizeof(buf))) > 0) {
        for (int i = 0; i < n; ++i) {
            if (!flow_rx.feed(buf[i]) || flow_rx.version() != 2) continue;
            const uint8_t *p = flow_rx.payload();
            if (flow_rx.command() == MSP2_SENSOR_RANGEFINDER && flow_rx.size() >= 5) {
                const uint32_t t_ms = millis();
                portENTER_CRITICAL(&flow_mux);
                range.on_frame(p[0], msp_i32(p + 1), t_ms);
                portEXIT_CRITICAL(&flow_mux);
            } else if (flow_rx.command() == MSP2_SENSOR_OPTIC_FLOW && flow_rx.size() >= 9) {
                const uint32_t t_us = micros();
                const uint32_t t_ms = millis();
                portENTER_CRITICAL(&flow_mux);
                flow_acc.add(msp_i32(p + 1), msp_i32(p + 5), p[0], t_us);   /* summed per loop tick */
                flow_frame_ms = t_ms;
                flow_any = true;
                portEXIT_CRITICAL(&flow_mux);
            }
        }
    }
}

const char *src_name(CmdSource s)
{
    return s == SRC_UART ? "UART (MaixCAM)" : (s == SRC_WIFI ? "Wi-Fi (laptop)" : "none");
}

/* One valid command from either link: liveness for the arbiter, and the companion's input if that link is in
 * control and the packet is newer (a restarted sender is accepted after 1 s of silence, per link). */
bool offer_command(CmdSource src, const pursuit_cmd_t &c, uint32_t now, pursuit_cmd_t &out)
{
    ArbEvent ev;
    const bool take = arb.offer(src, c, now, comp.mode(), ev);
    if (ev == ARB_SWITCHED) comp.on_source_switch();
    if (ev != ARB_SAME) Serial.printf("companion: command source %s\n", src_name(arb.active()));
    if (take) out = c;
    return take;
}

struct UdpPort {           /* the WiFiUDP calls udp_drain() needs */
    int parsePacket() { return udp.parsePacket(); }
    int read(uint8_t *b, int n) { return udp.read(b, (size_t)n); }
    void flush() { udp.flush(); }
};

bool read_command(CompanionInput &in, uint32_t now)
{
    bool got = false;
    const ArbEvent ev = arb.tick(now, comp.mode());   /* a switch can fall due with no packet at all */
    if (ev == ARB_SWITCHED) comp.on_source_switch();
    if (ev != ARB_SAME) Serial.printf("companion: command source %s\n", src_name(arb.active()));
    /* UART first: on a same-pass tie at acquisition the MaixCAM is in control. Only version 3 commands. */
    for (size_t i = 0; i < CAM_RX_PER_PASS && CAM.available(); ++i) {
        if (!cam_rx.feed((uint8_t)CAM.read())) continue;
        pursuit_onboard_cmd_t oc;
        if (!cam_rx.onboard_command(oc)) {
            onboard_bad++;                  /* a framed packet that is not an onboard command */
            continue;
        }
        if (offer_command(SRC_UART, onboard_cmd_to_link(oc), now, in.cmd)) {
            got = true;
            in.cmd_has_frame = true;
            in.cmd_frame_age_ms = pursuit_onboard_frame_age_ms(&oc);
            in.cmd_frame = oc.frame;
            onboard_rx_ms = now;
            onboard_echo = oc.t_ms;
        }
    }
    if (ap_up) {
        static uint8_t buf[1460];
        UdpPort port;
        udp_drain(port, buf, (int)sizeof(buf), UDP_PER_PASS, udp_foreign, [&](const uint8_t *b, int len) {
            if (!pursuit_cmd_valid(b, (uint32_t)len)) {
                udp_foreign++;
                return;
            }
            pursuit_cmd_t c;
            memcpy(&c, b, sizeof(c));
            peer = udp.remoteIP();          /* telemetry goes to the laptop whether or not it is in control */
            have_peer = true;
            if (offer_command(SRC_WIFI, c, now, in.cmd)) {
                got = true;
                in.cmd_has_frame = false;
            }
        });
    }
    return got;
}

pursuit_telem_t make_telemetry(const CompanionOutput &o, uint32_t now, uint32_t seq, uint32_t echo_t_ms)
{
    pursuit_telem_t t{};
    t.magic = PURSUIT_TELEM_MAGIC;
    t.version = PURSUIT_PROTOCOL_VERSION;
    t.state = companion_telem_state(o.mode);
    t.seq = seq;
    t.t_ms = echo_t_ms;                /* that link's own last command stamp: each sender's RTT on its own clock */
    t.vbat = fc.state().vbat;
    t.alt = o.height_m;
    t.roll = fc.state().roll_deg;
    t.pitch = fc.state().pitch_deg;
    t.yaw = fc.state().yaw_deg;
    t.loop_hz = fc.replies_per_s(now);   /* measured: poll replies from Betaflight per second, 50 when healthy */
    t.light = light_shown;
    t.temp_c = temp_c;
    t.crc = pursuit_crc16((const uint8_t *)&t, sizeof(t) - 2);
    return t;
}

void send_telemetry(const CompanionInput &in, const CompanionOutput &o, uint32_t now, const RangeSample &rs,
                    uint16_t i2c_errors)
{
    const FcState &s = fc.state();
    OnboardTelemIn ti;
    ti.mode = o.mode;
    ti.reason = o.reason;
    ti.shield = o.shield;
    ti.source = (uint8_t)arb.active();
    ti.light = light_shown;
    ti.temp_c = temp_c;
    ti.lq = (s.rc_ms && (uint32_t)(now - s.rc_ms) < 2000u) ? lq_from_us(s.rc_lq_us) : (uint8_t)PURSUIT_LQ_UNKNOWN;
    ti.land_in_s = o.land_in_s;
    ti.fc_hz = fc.replies_per_s(now);
    ti.seq = cam_telem_seq++;
    ti.clock_ms = now;
    ti.echo_t_ms = onboard_echo;
    ti.echo_age_ms = onboard_echo ? (uint32_t)(now - onboard_rx_ms) : 0;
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
    ti.front = tofr.front_word;
    ti.rear = tofr.rear_word;
    uint16_t st = 0;
    if (in.fc_armed) st |= PURSUIT_ST_FC_ARMED;
    if (in.fc_override_on) st |= PURSUIT_ST_FC_OVERRIDE;
    if (in.fc_alive) st |= PURSUIT_ST_FC_ALIVE;
    if (in.fc_override_known) st |= PURSUIT_ST_FC_BOXES;
    if (comp.latched()) st |= PURSUIT_ST_LATCHED;
    if (acc_learn.learned()) st |= PURSUIT_ST_ACC_LEARNED;
    if (o.height_raw) st |= PURSUIT_ST_HEIGHT_RAW;
    if (in.att_valid) st |= PURSUIT_ST_ATT_VALID;
    if (fc.arming_acked() == ARM_CMD_HOLD) st |= PURSUIT_ST_ARMING_HELD;
    if (ap_up) st |= PURSUIT_ST_WIFI_ON;
    if (comp.batt_cap()) st |= PURSUIT_ST_BATT_CAP;
    if (comp.batt_land()) st |= PURSUIT_ST_BATT_LAND;
    if (comp.frame_stale()) st |= PURSUIT_ST_FRAME_STALE;
    ti.status = st;
    pursuit_onboard_telem_t t;
    onboard_telem_build(ti, &t);
    uint8_t frame[UART_MAX_FRAME];
    size_t fn = uart_frame_encode(arb.info(now), &t, (uint8_t)sizeof(t), frame, sizeof(frame));
    if (fn) CAM.write(frame, fn);      /* 61 bytes into the 512-byte ring: the loop never waits on the line */
    pursuit_tof_t f;
    if (tof_pacer.pass(tofr, now, i2c_errors, f)) {   /* every front frame, 30 a second (tof.h TofFramePacer) */
        fn = uart_frame_encode(arb.info(now), &f, (uint8_t)sizeof(f), frame, sizeof(frame));
        if (fn) CAM.write(frame, fn);
    }
    if (!ap_up || !have_peer) return;  /* the laptop: version 2 telemetry, never a ToF frame (64-byte reads, FW-03) */
    const pursuit_telem_t lt = make_telemetry(o, now, telem_seq++, arb.echo_t_ms(SRC_WIFI));
    udp.beginPacket(peer, PURSUIT_TELEM_PORT);
    udp.write((const uint8_t *)&lt, sizeof(lt));
    udp.endPacket();
}

/* The access point, only while it may run (wifi_may_run). Each start applies and reads back the radio settings the
 * link budget rests on (review RF-01, RF-02). */
void ap_start()
{
    WiFi.mode(WIFI_AP);
    // Channel 1, not 6: channel 6 covers the ELRS sync channel (2441.4 MHz) and 20 of its 80 hop channels;
    // channel 1 also covers 20 hop channels but leaves the sync channel clear (docs/record/notes/rf.md section 7).
    const bool ap_ok = WiFi.softAP(PURSUIT_AP_SSID, PURSUIT_AP_PASS, 1, 0, 1);
    WiFi.setSleep(false);
    const bool pwr_ok = WiFi.setTxPower(WIFI_POWER_8_5dBm);  /* laptop within about 5 m; full power desenses the ELRS receiver 25 mm away */
    const esp_err_t bw = esp_wifi_set_bandwidth(WIFI_IF_AP, WIFI_BW_HT20);   /* 20 MHz: half the spectrum next to ELRS */
    /* RF-01: beacons every 500 TU instead of 100, and no 802.11b rates (a 1 Mbit/s beacon is 1.7 ms on air). The 11b
     * setting takes effect only between esp_wifi_stop() and esp_wifi_start(). */
    wifi_config_t wc;
    esp_err_t bi = esp_wifi_get_config(WIFI_IF_AP, &wc);
    if (bi == ESP_OK) {
        wc.ap.beacon_interval = 500;
        bi = esp_wifi_set_config(WIFI_IF_AP, &wc);
    }
    esp_err_t b11 = esp_wifi_stop();
    if (b11 == ESP_OK) b11 = esp_wifi_config_11b_rate(WIFI_IF_AP, true);
    const esp_err_t restart = esp_wifi_start();
    udp.begin(PURSUIT_CMD_PORT);
    ap_up = true;
    int8_t pwr = 0;
    wifi_bandwidth_t bw_now = WIFI_BW_HT40;
    uint8_t ch = 0;
    wifi_second_chan_t ch2 = WIFI_SECOND_CHAN_NONE;
    esp_wifi_get_max_tx_power(&pwr);
    esp_wifi_get_bandwidth(WIFI_IF_AP, &bw_now);
    esp_wifi_get_channel(&ch, &ch2);
    const bool match = (pwr == 34) && bw_now == WIFI_BW_HT20 && ch == 1;   /* 34 quarter-dBm = 8.5 dBm */
    Serial.printf("companion: AP %s up at %s: softAP %d, power %d (%.2f dBm) set %d, bandwidth %s (%d), channel %u, "
                  "beacon 500 TU %d, 11b off %d, restart %d%s\n",
                  PURSUIT_AP_SSID, WiFi.softAPIP().toString().c_str(), (int)ap_ok, (int)pwr, pwr / 4.0f, (int)pwr_ok,
                  bw_now == WIFI_BW_HT20 ? "20 MHz" : "40 MHz", (int)bw, (unsigned)ch, (int)bi, (int)b11, (int)restart,
                  match ? "" : "  MISMATCH: check before any flight");
}

void ap_stop()
{
    udp.stop();
    WiFi.softAPdisconnect(true);
    WiFi.mode(WIFI_OFF);
    ap_up = false;
    have_peer = false;
    Serial.println("companion: AP down (Betaflight armed, or not reporting)");
}

void load_flow_calibration()
{
    float sx = prefs.getFloat("flow_sx", 0.0f), sy = prefs.getFloat("flow_sy", 0.0f);
    bool swap = prefs.getBool("flow_swap", false);
    if (sx == 0.0f && sy == 0.0f) {                       /* older single positive scale */
        sx = sy = prefs.getFloat("flow_scale", 0.0f);
        swap = false;
    }
    comp.set_flow_calibration(sx, sy, swap);
    Serial.printf("companion: flow scale x %.6f y %.6f swap %d (0 = uncalibrated: send 'c' over USB and rock it by hand)\n",
                  sx, sy, (int)swap);
}

void load_hover_seed()
{
    const float seed = prefs.getFloat("hover_seed", 0.0f);
    if (seed >= 0.25f && seed <= 0.75f) {
        comp.set_hover_seed(seed, true);
        Serial.printf("companion: hover_seed %.3f (measured, from flash)\n", seed);
    } else {
        Serial.println("companion: hover_seed NOT SET: no take-off until the tethered hover's value is stored "
                       "('h 0.47' over USB, disarmed)");
    }
}

void load_tof_mask()
{
    uint16_t mask[PURSUIT_TOF_ZONES] = {0};
    /* One uint16 per wire zone (16 in 4x4). A mask stored by an 8x8 build (128 bytes) is another zone layout: it is
     * dropped, never reinterpreted, and the bench captures it again ('m'). */
    const size_t stored = prefs.getBytesLength("tof_mask");
    if (stored == sizeof(mask)) {
        if (prefs.getBytes("tof_mask", mask, sizeof(mask)) != sizeof(mask)) memset(mask, 0, sizeof(mask));
    } else if (stored != 0) {
        Serial.printf("companion: stored range-sensor mask is %u bytes, not %u (another zone layout): ignored, "
                      "capture it again ('m', empty room)\n", (unsigned)stored, (unsigned)sizeof(mask));
    }
    tofp.set_mask(mask);
    int k = 0;
    for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i) k += mask[i] ? 1 : 0;
    Serial.printf("companion: range-sensor bench mask %d zones\n", k);
}

/* The bench commands need the aircraft on the ground with Betaflight positively disarmed (review FW-10). */
bool bench_ok(const CompanionInput &in)
{
    const uint8_t m = comp.mode();
    return in.fc_disarmed && !in.fc_armed && (m == COMP_IDLE || m == COMP_GROUNDED || m == COMP_HANDBACK);
}

/* One bench command (FW-10: only while Betaflight is known disarmed and the companion on the ground). */
void bench_command(char cmd, const char *arg, uint32_t now, const CompanionInput &in)
{
    if (!bench_ok(in)) {
        Serial.println("refused: armed, not known disarmed, or not on the ground");
        return;
    }
    if (cmd == 'c') {                                             /* flow scale calibration, props off */
        cal = FlowCalibrator();
        cal_until = now + 10000;
        Serial.println("calibrating 10 s: hold it 0.5 m over a textured floor and rock it in pitch and roll");
    } else if (cmd == 'h') {                                      /* FW-09: the measured hover_seed */
        const float v = arg ? strtof(arg, nullptr) : 0.0f;
        if (v >= 0.25f && v <= 0.75f) {
            prefs.putFloat("hover_seed", v);
            comp.set_hover_seed(v, true);
            Serial.printf("hover_seed %.3f stored\n", v);
        } else {
            Serial.println("hover_seed refused: 0.25 to 0.75 only (h 0.47)");
        }
    } else if (cmd == 'm') {                                      /* bench mask: empty room, props off */
        const uint16_t none[PURSUIT_TOF_ZONES] = {0};
        tofp.set_mask(none);
        mask_cap = TofMaskCapture();
        mask_until = now + 2000;
        Serial.println("mask: 2 s, keep the room in front empty and the aircraft as it flies");
    } else if (cmd == 'M') {
        const uint16_t none[PURSUIT_TOF_ZONES] = {0};
        tofp.set_mask(none);
        prefs.putBytes("tof_mask", none, sizeof(none));
        Serial.println("mask cleared");
    } else if (cmd == 'z') {                                      /* one front frame, wire order: bringup.md 7a */
        Serial.println("front zones, mm (* = valid), top row first, aircraft's left first:");
        for (int r = 0; r < (int)PURSUIT_TOF_ROWS; ++r) {
            for (int k = 0; k < (int)PURSUIT_TOF_COLS; ++k) {
                const uint16_t w = tofr.zones[r * (int)PURSUIT_TOF_COLS + k];
                Serial.printf("%6u%c", (unsigned)pursuit_zone_mm(w), pursuit_zone_state(w) == PURSUIT_ZONE_VALID ? '*' : ' ');
            }
            Serial.println();
        }
    } else if (cmd == 'p') {                                      /* V-05: gate 1 pattern */
        pattern_on = !pattern_on;
        Serial.printf("stick pattern %s (AETR 1300 1400 1000 1700, disarmed only)\n", pattern_on ? "on" : "off");
    } else if (cmd == 'x') {                                      /* V-05: gate 2 timing */
        rc_off = !rc_off;
        Serial.printf("SET_RAW_RC %s (polls continue)\n", rc_off ? "STOPPED" : "on");
    }
}

/* USB keys: single letters act at once; 'h' takes a value and a newline (h 0.47). */
void console_tick(uint32_t now, const CompanionInput &in)
{
    while (Serial.available()) {
        const int key = Serial.read();
        if (key < 0) break;
        if (key == '\r') continue;
        if (line_n == 0) {
            if (key == '\n' || key == ' ') continue;
            if (key == 'v') { watch = !watch; continue; }             /* bench readout on/off, any time */
            if (key != 'h') { bench_command((char)key, nullptr, now, in); continue; }
        }
        if (key != '\n') {
            if (line_n < sizeof(line) - 1) line[line_n++] = (char)key;
            continue;
        }
        line[line_n] = 0;
        line_n = 0;
        bench_command(line[0], line + 1, now, in);
    }
}

void calibration_tick(uint32_t now, const CompanionInput &in)
{
    const FcState &s = fc.state();
    if (cal_until && (int32_t)(cal_until - now) > 0 && in.flow_new && in.flow_quality > 30 && in.flow_dt_s > 0.0f)
        cal.add(in.flow_x / in.flow_dt_s, in.flow_y / in.flow_dt_s, s.gyro_dps[0], s.gyro_dps[1]);
    if (cal_until && (int32_t)(now - cal_until) >= 0) {
        cal_until = 0;
        const FlowCalibrator::Result r = cal.result();
        Serial.printf("cal: x %.6f y %.6f swap %d r2 %.2f (%d samples)\n", r.scale_x, r.scale_y, (int)r.swap, r.r2, cal.n());
        if (r.ok && bench_ok(in)) {                                   /* applied and saved only while disarmed */
            prefs.putFloat("flow_sx", r.scale_x);
            prefs.putFloat("flow_sy", r.scale_y);
            prefs.putBool("flow_swap", r.swap);
            comp.set_flow_calibration(r.scale_x, r.scale_y, r.swap);
            Serial.println("cal: saved. Now the bench gate: carry it 1 m forward, props off; vx must read positive");
        } else {
            Serial.println("cal: NOT saved (poor fit, the axes disagree in size, or no longer disarmed)");
        }
    }
    if (mask_until) {
        mask_cap.add(tofr);
        if ((int32_t)(now - mask_until) >= 0) {
            mask_until = 0;
            uint16_t mask[PURSUIT_TOF_ZONES];
            const int k = mask_cap.result(mask);
            if (bench_ok(in) && mask_cap.frames() >= 10) {
                tofp.set_mask(mask);
                prefs.putBytes("tof_mask", mask, sizeof(mask));
                Serial.printf("mask: %d zones masked from %d frames, saved\n", k, mask_cap.frames());
            } else {
                load_tof_mask();
                Serial.printf("mask: NOT saved (%d frames, or no longer disarmed)\n", mask_cap.frames());
            }
        }
    }
}
}

/* Status light: decided by light_for (companion state first), drawn every pass (50 Hz). The strip is dark until the
 * first decision, and dark if the RMT channel could not be set up. */
void light_tick(const CompanionInput &in, uint32_t now)
{
    const uint32_t t0 = micros();
    const LightShow show = light_for(light_input(comp, in));
    uint8_t grb[3 * N_LEDS];
    light_render(show, now, N_LEDS, grb);
    if (led_ok && led_strip_show(grb)) light_shown = show.show;
    else if (!led_ok) light_shown = show.show;   /* no strip: the decision still goes to telemetry */
    const uint32_t us = micros() - t0;
    if (us > led_us_max) led_us_max = us;
}

/* Chip temperature once a second: temperatureRead() starts and stops the sensor, a few hundred microseconds. */
void temp_tick(uint32_t now)
{
    if (temp_ms && (uint32_t)(now - temp_ms) < 1000u) return;
    temp_ms = now;
    const float c = temperatureRead();
    temp_c = isfinite(c) ? (int8_t)lroundf(c < -127.0f ? -127.0f : (c > 127.0f ? 127.0f : c)) : PURSUIT_TEMP_UNKNOWN;
}

void setup()
{
    setCpuFrequencyMhz(CPU_MHZ);   /* before Wi-Fi starts; APB stays 80 MHz, so UART and RMT timing are unchanged */
    Serial.begin(115200);
    FC.begin(115200, SERIAL_8N1, PIN_FC_RX, PIN_FC_TX);
    FLOW.onReceive(on_flow_rx, false);  /* before begin(): begin() then starts the UART event task */
    FLOW.setRxTimeout(FLOW_RX_TIMEOUT_SYMBOLS);
    FLOW.begin(115200, SERIAL_8N1, PIN_FLOW_RX, -1);
    CAM.setRxBufferSize(1024);         /* before begin(); a 20 ms pass at 460800 can bring up to about 920 bytes */
    CAM.setTxBufferSize(CAM_TX_BUFFER); /* before begin() */
    CAM.begin(UART_BAUD, SERIAL_8N1, PIN_CAM_RX, PIN_CAM_TX);
    gpio_pullup_en((gpio_num_t)PIN_CAM_RX);  /* no board fitted: a floating RX reads idle, not noise */
    WiFi.mode(WIFI_OFF);               /* no radio until Betaflight reports disarmed (laptop bench build: at once) */
    led_ok = led_strip_begin(PIN_LED, N_LEDS);
    if (led_ok) {
        uint8_t off[3 * N_LEDS] = {0};
        led_strip_show(off);       /* clear whatever the LEDs latched while DIN floated at power-up */
    }
    prefs.begin("pursuit", false);
    load_flow_calibration();
    load_hover_seed();
    load_tof_mask();
    tof_hw_begin(tofp.config().front_hz);         /* 4x4 continuous at 30 Hz (tof.h) */
    if (LAPTOP_BENCH) ap_start();
    Serial.printf("companion: %s build, MSP to FC on GPIO%d/%d, flow on GPIO%d, MaixCAM UART TX GPIO%d RX GPIO%d at %lu, "
                  "light on GPIO%d (%s), CPU %u MHz\n",
                  LAPTOP_BENCH ? "LAPTOP BENCH (Wi-Fi in flight)" : "onboard", PIN_FC_TX, PIN_FC_RX, PIN_FLOW_RX,
                  PIN_CAM_TX, PIN_CAM_RX, (unsigned long)UART_BAUD, PIN_LED, led_ok ? "ok" : "RMT FAILED, strip dark",
                  (unsigned)getCpuFrequencyMhz());
}

void loop()
{
    static uint32_t next = millis();
    static uint32_t last_us = micros();
    static bool boxes_reported = false;
    /* Sleep to the tick, do not spin: delay() is vTaskDelay at a 1 ms FreeRTOS tick, so the core idles meanwhile.
     * UDP packets and the flight controller and MaixCAM UART bytes queue in their buffers (the loop reads them once
     * per tick); the 3901-L0X is read by its receive callback and the range sensors by their task meanwhile. */
    const int32_t wait = (int32_t)(next - millis());
    if (wait > 0) delay((uint32_t)wait);
    if ((int32_t)(millis() - next) < 0) return;
    const uint32_t now = millis();
    const uint32_t work_t0 = micros();
    next = loop_next(next, now, PERIOD_MS);         /* no catch-up burst after a stall */
    const uint32_t now_us = micros();
    float dt = (now_us - last_us) * 1e-6f;
    last_us = now_us;
    if (dt < 0.001f) dt = 0.001f;                   /* never 0: the altitude hold would substitute 30 ms */

    drain_fc(now);
    const FcState &s = fc.state();
    CompanionInput in{};
    RangeSample rs;
    uint32_t flow_ms = 0;
    bool flow_seen = false;
    portENTER_CRITICAL(&flow_mux);       /* the 3901-L0X callback's outputs: one consistent copy per pass */
    rs = range;
    in.flow_new = flow_acc.take(in.flow_x, in.flow_y, in.flow_quality, in.flow_dt_s);
    flow_ms = flow_frame_ms;
    flow_seen = flow_any;
    portEXIT_CRITICAL(&flow_mux);

    /* Accelerometer scale (MSP_RAW_IMU is raw counts, not g): learned while disarmed and still; until then the IMU is not used. */
    if (s.imu_ms != acc_learn_ms && s.imu_ms != 0) {
        const float idt = acc_learn_ms ? (s.imu_ms - acc_learn_ms) / 1000.0f : 0.0f;
        acc_learn_ms = s.imu_ms;
        const bool disarmed = s.status_ok && !s.armed && (now - s.status_ms) < 500;
        acc_learn.add(s.acc[0], s.acc[1], s.acc[2], s.gyro_dps[0], s.gyro_dps[1], s.gyro_dps[2], disarmed, idt);
        if (!acc_reported && acc_learn.learned()) {
            acc_reported = true;
            Serial.printf("companion: accelerometer %.0f counts per g\n", acc_learn.lsb_per_g());
        } else if (!acc_reported && acc_learn.implausible()) {
            Serial.printf("companion: accelerometer reads %.0f counts at rest: calibrate it in the Configurator\n",
                          acc_learn.last_mean());
        }
    }
    if (!boxes_reported && fc.boxes_known()) {
        boxes_reported = true;
        if (fc.boxes_failed())
            Serial.println("companion: MSP_BOXIDS refused by the flight controller: MSP OVERRIDE unknown, the companion "
                           "will never apply throttle (check the Betaflight version and the MSP port)");
        else
            Serial.printf("companion: MSP OVERRIDE is mode bit %d (%s), poll %s\n", fc.override_index(),
                          fc.override_index() < 0 ? "NOT FOUND: the companion will never apply throttle" : "ok",
                          fc.multi_ok() ? "MSP_MULTIPLE_MSP" : "single");
    }
    if (!tof_reported && tof_hw_boot_report()) {
        tof_reported = true;
        Serial.println(tof_hw_boot_report());
    }

    in.new_cmd = read_command(in, now);
    in.cmd_source = (uint8_t)arb.active();
    in.range_m = rs.m;
    in.range_valid = rs.valid(now, RANGE_STALE_MS);   /* a distance >= 0, quality > 0, under 200 ms old */
    in.range_new = rs.count != range_count_used;
    range_count_used = rs.count;
    in.range_same_n = rs.same_n;
    in.range_age_s = in.range_valid ? (int32_t)(now - rs.ms) * 0.001f : 0.0f;
    in.range_frames_ok = rs.streaming(now, RANGE_STALE_MS);
    in.flow_streaming = flow_seen && (int32_t)(now - flow_ms) < (int32_t)RANGE_STALE_MS;
    in.roll_deg = s.roll_deg;
    in.pitch_deg = s.pitch_deg;
    in.att_valid = fc.attitude_fresh(now);           /* under 100 ms: else no tilt-corrected height, never level */
    in.imu_valid = acc_learn.learned() && (now - s.imu_ms) < IMU_STALE_MS;
    in.acc_learned = acc_learn.learned();          /* no take-off before */
    const float lsb = acc_learn.learned() ? acc_learn.lsb_per_g() : 0.0f;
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
    in.fc_override_known = fc.boxes_known() && fc.override_index() >= 0;
    in.fc_profile_ok = fc.profiles_ok();
    in.fc_alive = fc.alive(now);
    in.vbat = s.vbat;
    in.vbat_age_s = s.analog_ms ? (uint32_t)(now - s.analog_ms) * 0.001f : 1e9f;
    in.ibat_a = s.ibat;
    in.mah_drawn = s.mah;
    in.wifi_on = ap_up;

    /* Range sensors: the newest frames, classified with last pass's height (on the ground, in the take-off and the last
     * blind centimetres with no range: the landed height, so the floor in the lower zones is not an obstacle at the
     * take-off or its hand-over; tof.h tof_floor_height). */
    TofRaw raw;
    tof_hw_snapshot(raw);
    const uint8_t pm = comp.mode();
    const bool low_mode = pm == COMP_IDLE || pm == COMP_GROUNDED || pm == COMP_HANDBACK || pm == COMP_TAKEOFF ||
                          pm == COMP_BLIND_LAND;
    float hm = 0.0f;
    const bool hvalid = tof_floor_height(last_out.height_valid, last_out.height_m, low_mode, LANDED_LENS_M, hm);
    const float hs = last_out.height_valid ? last_out.height_sigma_m : 0.0f;   /* the height's own uncertainty */
    tofp.process(raw, now, !LAPTOP_BENCH, hvalid, hm, in.att_valid, in.roll_deg, in.pitch_deg, tofr, hs);
    if (raw.f.frame != tof_front_seen) {
        tof_front_seen = raw.f.frame;
        tof_rate.event(now);
    }
    in.tof = tofr.view;

    console_tick(now, in);
    calibration_tick(now, in);
    const CompanionOutput o = comp.step(in, dt);
    last_out = o;
    static bool refused_shown = false;               /* once per refusal, not once per 20 ms */
    if (comp.takeoff_refused() && !refused_shown)
        Serial.printf("companion: take-off refused: %s (reason %u). Fix it, then ARM off and on again\n",
                      reason_name(comp.refusal()), (unsigned)comp.refusal());
    refused_shown = comp.takeoff_refused();

    /* Arming: the interlock's hold or release while Betaflight is disarmed; the ground disarm on the floor only. */
    const ArmCmd ac = arming_command(in.fc_armed, in.fc_disarmed, o.arming_hold, o.ground_disarm, arm_last,
                                     (uint32_t)(now - arm_last_ms));
    if (ac != ARM_CMD_NONE) {
        if (ac == ARM_CMD_HOLD && in.fc_armed) Serial.printf("companion: disarming Betaflight (%s)\n", reason_name(o.reason));
        fc.send_arming(ac);
        arm_last = ac;
        arm_last_ms = now;
    }

    uint8_t frame[MSP_MAX_PAYLOAD + 8];
    /* On the ground and disarmed for 5 s, go quiet: Betaflight mutes its lost-model beeper while an MSP port is busy. */
    const bool parked = s.status_ok && !s.armed && (now - s.disarmed_since_ms) > 5000 &&
                        (o.mode == COMP_IDLE || o.mode == COMP_GROUNDED || o.mode == COMP_HANDBACK);
    if (pattern_on && !bench_ok(in)) pattern_on = false;
    if (rc_off && !bench_ok(in)) rc_off = false;
    if (pattern_on) {
        const uint16_t pat[4] = {1300, 1400, 1000, 1700};   /* AETR: each channel its own value (gate 1) */
        FC.write(frame, msp_set_raw_rc(frame, pat, 4));
    } else if (o.stream && !parked && !rc_off) {
        FC.write(frame, msp_set_raw_rc(frame, o.ch, 4));
    }
    const size_t n = fc.poll(frame, sizeof(frame));  /* the one poll (or arming command) of this tick */
    if (n) FC.write(frame, n);
    light_tick(in, now);
    temp_tick(now);
    send_telemetry(in, o, now, rs, raw.i2c_errors);

    /* Wi-Fi only while Betaflight reports disarmed (FRONTIER 2.3); the laptop bench build keeps it. */
    const bool on_ground = o.mode == COMP_IDLE || o.mode == COMP_GROUNDED || o.mode == COMP_HANDBACK;
    const bool want_ap = wifi_may_run(LAPTOP_BENCH, in.fc_disarmed, (uint32_t)(now - s.disarmed_since_ms), on_ground);
    if (want_ap && !ap_up) ap_start();
    else if (!want_ap && ap_up) ap_stop();

    /* Bench readout (docs/BUILD.md s3): the range on the floor (sets land_height_m), the carry-forward flow gate,
     * the learned accelerometer scale, what the companion believes about the flight controller, and the range
     * sensors and the shield. */
    const uint32_t work = micros() - work_t0;   /* this pass's work, before the readout's own printf */
    if (watch) {
        if (work > work_us_max) work_us_max = work;
        work_us_sum += work;
        work_n++;
    }
    static uint8_t div = 0;
    if (watch && ++div >= 10) {
        div = 0;
        Serial.printf("mode %u %s h %.3f raw %.3f%s same %u vx %+.2f vy %+.2f flow %d acc %.0f/g fc arm %d ovr %d "
                      "alive %d rps %u prof %u/%u/%u lq %u vbat %.2f A %.2f mAh %.0f | tof f %u %.2f m %u Hz guard %u mm "
                      "r %u %.2f m err %u shield %02X | arm %u ack %u wifi %d udp-x %lu msp-drop %lu | light %u temp %d C "
                      "work %lu us wmax %lu us led %lu us src %u ai %lu/%lu/%lu bad %lu age %lu\n",
                      o.mode, reason_name(o.reason), o.height_m, rs.m, in.range_valid ? "" : "(invalid)",
                      (unsigned)rs.same_n, o.vx_ms, o.vy_ms, (int)o.flow_valid, acc_learn.lsb_per_g(), (int)in.fc_armed,
                      (int)in.fc_override_on, (int)in.fc_alive, fc.replies_per_s(now), (unsigned)s.pid_profile,
                      (unsigned)s.rate_profile, (unsigned)s.batt_profile,
                      (unsigned)(s.rc_ms ? lq_from_us(s.rc_lq_us) : PURSUIT_LQ_UNKNOWN), s.vbat, s.ibat, s.mah,
                      (unsigned)tofr.view.front.state, tofr.view.front.d_m < 100.0f ? tofr.view.front.d_m : -1.0f,
                      (unsigned)tof_rate.rate(now), (unsigned)tofr.front_guard_mm, (unsigned)tofr.view.rear.state,
                      tofr.view.rear.d_m < 100.0f ? tofr.view.rear.d_m : -1.0f, (unsigned)raw.i2c_errors,
                      (unsigned)o.shield, (unsigned)arm_last, (unsigned)fc.arming_acked(), (int)ap_up,
                      (unsigned long)udp_foreign, (unsigned long)fc_rx.dropped(), (unsigned)light_shown, (int)temp_c,
                      (unsigned long)(work_n ? work_us_sum / work_n : 0), (unsigned long)work_us_max,
                      (unsigned long)led_us_max, (unsigned)arb.active(), (unsigned long)cam_rx.frames(),
                      (unsigned long)cam_rx.crc_errors(), (unsigned long)cam_rx.skipped(), (unsigned long)onboard_bad,
                      (unsigned long)(onboard_echo ? now - onboard_rx_ms : 0));
        work_us_max = work_us_sum = led_us_max = 0;
        work_n = 0;
    }
}
