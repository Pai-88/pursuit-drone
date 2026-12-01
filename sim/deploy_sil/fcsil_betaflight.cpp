/* The interface half of Betaflight 2026.6.2 for the companion in the loop (fcsil.h). Called once per simulated
 * millisecond by a Simulink C Caller block. This is a stand-in, not Betaflight:
 *
 *   MSP server    answers the companion's real request bytes (MSP_SET_RAW_RC, MSP_MULTIPLE_MSP, MSP_BOXIDS,
 *                 MSP_SET_ARMING_DISABLED, and the single-command polls), one command per serial-task run, from the
 *                 attitude, IMU, battery and switch values the Simulink blocks give it at that millisecond.
 *   MSP OVERRIDE  channels 1 to 4 come from MSP while the pilot's switch is on and a SET_RAW_RC frame is under 300 ms
 *                 old (RX_MSP_RC_FRAME_FRESH_MS, src/main/rx/msp.c); otherwise from the pilot's sticks.
 *   Arming        on the pilot's AUX1 rising edge only, with the MSP arming-disabled flag clear, the throttle channel
 *                 under min_check and the tilt under small_angle; an edge while disabled is forgotten
 *                 (ARMING_DISABLED_ARM_SWITCH). AUX1 low disarms. MSP_SET_ARMING_DISABLED 1 sets the flag and disarms
 *                 at once if armed; 0 clears it.
 *
 * The attitude loop, mixer, motor output limit, sag compensation and motors are Simulink blocks (pursuit_sil.slx).
 */
#include <math.h>
#include <stdint.h>
#include <string.h>

#include <deque>
#include <vector>

#include "companion/msp.h"

#include "fcsil.h"

namespace {
constexpr uint32_t RC_FRESH_MS = 300;

/* The active box list: ARM, ANGLE, ... MSP OVERRIDE (50) as Betaflight lists them for this configuration. */
const uint8_t BOXIDS[] = {0, 1, 2, 4, 6, 7, 13, 19, 26, 27, 30, 31, 32, 33, 34, 35, 36, 39, 45, 49, 50, 51, 52};
constexpr int N_BOXES = (int)(sizeof(BOXIDS) / sizeof(BOXIDS[0]));
constexpr int BOX_ARM = 0, BOX_ANGLE = 1;
int box_override()
{
    for (int i = 0; i < N_BOXES; ++i)
        if (BOXIDS[i] == 50) return i;
    return -1;
}

struct Request {
    uint32_t at_ms;
    uint8_t cmd;
    std::vector<uint8_t> payload;
};
struct Reply {
    uint32_t at_ms;
    std::vector<uint8_t> bytes;
};

struct Bf {
    MspParser rx;
    std::deque<Request> req;
    std::deque<Reply> rep;
    bool armed = false, arm_sw = false, arm_dis = false, have_msp = false;
    uint16_t msp_ch[4] = {1500, 1500, 1000, 1500};
    uint32_t msp_ms = 0;
    uint32_t last_req_end = 0;
    uint32_t reqs = 0;
    double why = 0;
    uint32_t rng = 1;
    uint32_t last_t = 0;
};

Bf *B = nullptr;
bool g_bf_new = true;

uint32_t rnd(Bf *b)
{
    b->rng = b->rng * 1664525u + 1013904223u;
    return b->rng >> 8;
}

void w16(std::vector<uint8_t> &v, int x)
{
    v.push_back((uint8_t)(x & 0xFF));
    v.push_back((uint8_t)((x >> 8) & 0xFF));
}
void w32(std::vector<uint8_t> &v, uint32_t x)
{
    for (int i = 0; i < 4; ++i) v.push_back((uint8_t)((x >> (8 * i)) & 0xFF));
}
int sat16(double x)
{
    if (x > 32767.0) return 32767;
    if (x < -32767.0) return -32767;
    return (int)lround(x);
}

std::vector<uint8_t> frame_reply(char dir, uint8_t cmd, const std::vector<uint8_t> &p)
{
    std::vector<uint8_t> f = {'$', 'M', (uint8_t)dir, (uint8_t)p.size(), cmd};
    uint8_t ck = (uint8_t)(p.size() ^ cmd);
    for (uint8_t x : p) {
        f.push_back(x);
        ck ^= x;
    }
    f.push_back(ck);
    return f;
}

/* The reply payload of one read command, from the state at this millisecond. */
std::vector<uint8_t> payload_of(Bf *b, uint8_t cmd, const double *cfg, const double *in, const uint16_t *ch)
{
    std::vector<uint8_t> v;
    switch (cmd) {
    case MSP_ATTITUDE: {
        double yaw = fmod(in[FCSIL_B_YAW], 360.0);
        if (yaw < 0.0) yaw += 360.0;
        w16(v, sat16(in[FCSIL_B_ROLL] * 10.0));
        w16(v, sat16(in[FCSIL_B_PITCH] * 10.0));
        w16(v, ((int)lround(yaw)) % 360);
        break;
    }
    case MSP_RAW_IMU: {
        const double lsb = cfg[FCSIL_CFG_ACC_LSB] > 0.0 ? cfg[FCSIL_CFG_ACC_LSB] : 2048.0;
        const double k = in[FCSIL_B_ACC_UNCAL] > 0.5 ? 0.0 : lsb / 9.80665;
        for (int i = 0; i < 3; ++i) w16(v, sat16(in[FCSIL_B_ACC + i] * k));
        for (int i = 0; i < 3; ++i) w16(v, sat16(in[FCSIL_B_GYRO + i]));
        for (int i = 0; i < 3; ++i) w16(v, 0);
        break;
    }
    case MSP_STATUS:
    case MSP_STATUS_EX: {
        uint32_t bits = 1u << BOX_ANGLE;
        if (b->armed) bits |= 1u << BOX_ARM;
        const int ov = box_override();
        if (ov >= 0 && ov < 32 && in[FCSIL_B_OVR_SW] > 0.5) bits |= 1u << ov;
        w16(v, 250);                         /* cycle time */
        w16(v, 0);                           /* I2C errors */
        w16(v, 0x21);                        /* sensors */
        w32(v, bits);                        /* offset 6: active modes 0 to 31 */
        v.push_back((uint8_t)cfg[FCSIL_CFG_PID_PROFILE]);   /* offset 10 */
        w16(v, 12);                          /* load */
        if (cmd == MSP_STATUS_EX) {
            v.push_back(4);                  /* PID profile count, offset 13 */
            v.push_back(0);                  /* rate profile, offset 14 */
        } else {
            v.push_back(0);                  /* gyro cycle (STATUS) */
            v.push_back(0);
        }
        v.push_back(0);                      /* extension byte count, offset 15 */
        v.push_back(26);                     /* arming flag count, offset 16 */
        w32(v, b->arm_dis ? (1u << 20) : 0u);/* arming disable flags: MSP */
        v.push_back(0);                      /* config state */
        w16(v, 30);                          /* CPU temperature */
        v.push_back(4);                      /* rate profile count */
        v.push_back(3);                      /* battery profile count */
        v.push_back(0);                      /* battery profile, offset 26 */
        break;
    }
    case MSP_ANALOG: {
        const double vb = in[FCSIL_B_VBAT] < 0.0 ? 0.0 : in[FCSIL_B_VBAT];
        int v10 = (int)lround(vb * 10.0);
        if (v10 > 255) v10 = 255;
        v.push_back((uint8_t)v10);
        w16(v, (int)lround(in[FCSIL_B_MAH]) & 0xFFFF);
        w16(v, 0);
        w16(v, sat16(in[FCSIL_B_IBAT] * 100.0));
        w16(v, (int)lround(vb * 100.0));
        break;
    }
    case MSP_RC: {
        for (int i = 0; i < 4; ++i) w16(v, ch[i]);
        w16(v, in[FCSIL_B_ARM_SW] > 0.5 ? 2000 : 1000);   /* AUX1 */
        w16(v, in[FCSIL_B_OVR_SW] > 0.5 ? 2000 : 1000);   /* AUX2 */
        for (int i = 6; i < 14; ++i) w16(v, 1500);
        w16(v, (int)lround(988.0 + in[FCSIL_B_LQ] * 10.24));   /* channel 15: ELRS uplink LQ */
        w16(v, 1500);
        break;
    }
    default:
        break;
    }
    return v;
}

/* One request handled at this millisecond: returns the reply frame (empty: no reply). */
std::vector<uint8_t> handle(Bf *b, const Request &r, const double *cfg, const double *in, const uint16_t *ch,
                            uint32_t now)
{
    switch (r.cmd) {
    case MSP_SET_RAW_RC:
        if (r.payload.size() >= 8) {
            for (int i = 0; i < 4; ++i) b->msp_ch[i] = (uint16_t)(r.payload[2 * i] | (r.payload[2 * i + 1] << 8));
            b->msp_ms = now;
            b->have_msp = true;
        }
        return frame_reply('>', r.cmd, {});
    case MSP_SET_ARMING_DISABLED:
        if (!r.payload.empty()) {
            b->arm_dis = r.payload[0] != 0;
            if (b->arm_dis && b->armed) {
                b->armed = false;
                b->why = 2;                  /* disarmed by MSP */
            }
        }
        return frame_reply('>', r.cmd, {});
    case MSP_BOXIDS: {
        if (cfg[FCSIL_CFG_BOX_ERRORS] > 0.5) return frame_reply('!', r.cmd, {});
        const int page = r.payload.empty() ? 0 : r.payload[0];
        std::vector<uint8_t> v;
        for (int i = 32 * page; i < 32 * page + 32 && i < N_BOXES; ++i) v.push_back(BOXIDS[i]);
        return frame_reply('>', r.cmd, v);
    }
    case MSP_MULTIPLE_MSP: {
        std::vector<uint8_t> v;
        for (uint8_t sub : r.payload) {
            const std::vector<uint8_t> part = payload_of(b, sub, cfg, in, ch);
            v.push_back((uint8_t)part.size());
            v.insert(v.end(), part.begin(), part.end());
        }
        return frame_reply('>', r.cmd, v);
    }
    case MSP_ATTITUDE:
    case MSP_RAW_IMU:
    case MSP_STATUS:
    case MSP_STATUS_EX:
    case MSP_ANALOG:
    case MSP_RC:
        return frame_reply('>', r.cmd, payload_of(b, r.cmd, cfg, in, ch));
    default:
        return frame_reply('!', r.cmd, {});
    }
}
}

extern "C" void fcsil_bf_new_run(void) { g_bf_new = true; }

extern "C" void fcsil_betaflight(const double *cfg, const double *in, const double *rx, double *out, double *tx)
{
    const uint32_t now = (uint32_t)llround(in[FCSIL_B_T_MS]);
    if (g_bf_new || B == nullptr || now < B->last_t) {
        delete B;
        B = new Bf();
        B->rng = 12345u + 7919u * (uint32_t)cfg[FCSIL_CFG_SEED];
        g_bf_new = false;
    }
    Bf *b = B;
    b->last_t = now;
    tx[0] = 0.0;
    const bool port_dead = in[FCSIL_B_PORT_DEAD] > 0.5;
    const bool reply_dead = in[FCSIL_B_REPLY_DEAD] > 0.5;

    /* the companion's bytes on the line this millisecond: one command per serial-task run */
    if (!port_dead) {
        const int n = (int)rx[0];
        for (int i = 0; i < n && i < FCSIL_BYTES_N - 1; ++i) {
            if (!b->rx.feed((uint8_t)rx[1 + i])) continue;
            if (b->rx.version() != 1 || b->rx.direction() != '<') continue;
            Request r;
            const uint32_t first = now + (uint32_t)cfg[FCSIL_CFG_MSP_FIRST_MS];
            const uint32_t after = b->last_req_end + (uint32_t)cfg[FCSIL_CFG_MSP_NEXT_MS];
            r.at_ms = ((int32_t)(after - first) > 0) ? after : first;
            b->last_req_end = r.at_ms;
            r.cmd = (uint8_t)b->rx.command();
            r.payload.assign(b->rx.payload(), b->rx.payload() + b->rx.size());
            b->req.push_back(r);
        }
    }

    /* channel selection (also used by the replies) */
    const bool ovr = in[FCSIL_B_OVR_SW] > 0.5;
    uint16_t ch[4];
    bool msp_ctl = ovr && b->have_msp && (uint32_t)(now - b->msp_ms) < RC_FRESH_MS;
    for (int i = 0; i < 4; ++i) ch[i] = msp_ctl ? b->msp_ch[i] : (uint16_t)llround(in[FCSIL_B_STICK + i]);

    /* requests due now */
    while (!b->req.empty() && (int32_t)(now - b->req.front().at_ms) >= 0) {
        const std::vector<uint8_t> f = handle(b, b->req.front(), cfg, in, ch, now);
        b->reqs++;
        b->req.pop_front();
        if (!f.empty() && !reply_dead && !port_dead) {
            Reply y;
            const uint32_t wire = (uint32_t)ceil(f.size() * 10.0 / 115.2);   /* 115200 8N1 */
            const uint32_t jit = cfg[FCSIL_CFG_MSP_JITTER_MS] > 0 ? rnd(b) % ((uint32_t)cfg[FCSIL_CFG_MSP_JITTER_MS] + 1) : 0;
            y.at_ms = now + wire + jit;
            y.bytes = f;
            b->rep.push_back(y);
        }
    }
    msp_ctl = ovr && b->have_msp && (uint32_t)(now - b->msp_ms) < RC_FRESH_MS;
    for (int i = 0; i < 4; ++i) ch[i] = msp_ctl ? b->msp_ch[i] : (uint16_t)llround(in[FCSIL_B_STICK + i]);

    /* replies that have finished arriving */
    int k = 0;
    if (reply_dead || port_dead) b->rep.clear();
    for (auto it = b->rep.begin(); it != b->rep.end();) {
        if ((int32_t)(now - it->at_ms) >= 0 && k + (int)it->bytes.size() < FCSIL_BYTES_N - 1) {
            for (uint8_t x : it->bytes) tx[1 + k++] = x;
            it = b->rep.erase(it);
        } else {
            ++it;
        }
    }
    tx[0] = k;

    /* arming */
    const bool sw = in[FCSIL_B_ARM_SW] > 0.5;
    if (sw && !b->arm_sw) {
        const double min_check = in[FCSIL_B_THR_MIN_US] > 0.0 ? in[FCSIL_B_THR_MIN_US] : 1050.0;
        if (!b->arm_dis && ch[2] < min_check && in[FCSIL_B_TILT_DEG] < 25.0) {
            b->armed = true;
            b->why = 0;
        }
    }
    if (!sw && b->armed) {
        b->armed = false;
        b->why = 1;                          /* the pilot's switch */
    }
    b->arm_sw = sw;

    for (int i = 0; i < 4; ++i) out[FCSIL_BO_CH0 + i] = ch[i];
    out[FCSIL_BO_ARMED] = b->armed ? 1.0 : 0.0;
    out[FCSIL_BO_MSPCTL] = msp_ctl ? 1.0 : 0.0;
    out[FCSIL_BO_ARMDIS] = b->arm_dis ? 1.0 : 0.0;
    out[FCSIL_BO_RCAGE] = b->have_msp ? (double)(uint32_t)(now - b->msp_ms) : 1e9;
    out[FCSIL_BO_DISARMWHY] = b->why;
    out[FCSIL_BO_REQS] = b->reqs;
}
