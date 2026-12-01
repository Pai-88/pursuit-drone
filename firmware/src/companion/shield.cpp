/* The shield. Rules and reasons in shield.h. */
#include "shield.h"

#include <cmath>

namespace {
constexpr float G = 9.80665f;
constexpr float RAD = 180.0f / 3.14159265f;
constexpr float DEG = 3.14159265f / 180.0f;

float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

/* The most lean (deg) toward a direction in which the aircraft moves at v and may move at v_lim at most; a_ff (m/s^2,
 * + toward the direction) is the acceleration the limit itself asks for (shield.h: the v_max(d) curve's deceleration). */
float lean_max(const ShieldConfig &c, float v_lim, float v, float a_ff = 0.0f)
{
    return atanf((c.drag_min_per_s * v_lim + a_ff) / G) * RAD + c.kv_deg_per_ms * (v_lim - v);
}

/* The deceleration (m/s^2, <= 0) that holds the approach speed v on v_max(d) toward a measured, standing object:
 * dv_max/dt = (dv_max/dd)(dd/dt) = (a / (v_max + a T)) (-v). None toward a blind or absent sector, a no-return counted at
 * the guaranteed range, or while not closing. */
float curve_decel(const ShieldConfig &c, const SectorView &s, float v_lim, float v)
{
    if (s.state != SECTOR_STREAMING || !s.measured || !(v > 0.0f)) return 0.0f;
    const float a = c.a_ms2 > 0.01f ? c.a_ms2 : 0.01f;
    const float T = c.T_s > 0.01f ? c.T_s : 0.01f;
    return -v * a / (v_lim + a * T);
}

/* Speed limit toward a sector. */
float sector_limit(const ShieldConfig &c, const SectorView &s, bool rear)
{
    if (s.state == SECTOR_STREAMING) return shield_vmax(c, s.d_m);
    if (s.state == SECTOR_BLIND) return c.blind_speed_ms;
    return rear ? 0.0f : c.blind_speed_ms;   /* no rear sensor: never backs away; no front sensor: as blind */
}

/* The most forward lean (deg) inside the keep-out: what stops a measured backward motion toward a measured rear return,
 * and nothing else (shield.h rule 2a). 0 with no flow, no measured and trusted rear return, or at the floor speed. */
float rear_brake(const ShieldConfig &c, const SectorView &r, bool flow, float s_back, float back_cap)
{
    if (!flow || r.state != SECTOR_STREAMING || !r.measured || r.untrusted) return 0.0f;
    if (!(s_back > c.brake_floor_ms) || !(c.brake_T_s > 0.0f)) return 0.0f;
    const float stop = atanf((s_back - c.brake_floor_ms) / (c.brake_T_s * G)) * RAD;
    return fmaxf(0.0f, fminf(-back_cap, stop));
}

/* Drag pulling the end of an interval toward 0, chosen to widen the interval. */
float drag_for(const ShieldConfig &c, float v, bool upper)
{
    if (upper) return v > 0.0f ? c.drag_min_per_s : c.drag_max_per_s;
    return v < 0.0f ? c.drag_min_per_s : c.drag_max_per_s;
}
}

float shield_vmax(const ShieldConfig &c, float d_m)
{
    if (!(d_m > c.C_m)) return 0.0f;
    if (!std::isfinite(d_m)) d_m = 1e3f;
    const float a = c.a_ms2 > 0.01f ? c.a_ms2 : 0.01f;
    return a * (-c.T_s + sqrtf(c.T_s * c.T_s + 2.0f * (d_m - c.C_m) / a));
}

float shield_stop_distance(const ShieldConfig &c, float v)
{
    if (!(v > 0.0f)) return c.C_m;
    const float a = c.a_ms2 > 0.01f ? c.a_ms2 : 0.01f;
    return v * c.T_s + v * v / (2.0f * a) + c.C_m;
}

bool shield_rear_clear(const ShieldConfig &c, const SectorView &rear)
{
    return rear.state == SECTOR_STREAMING && !rear.untrusted &&
           rear.d_m * 1000.0f >= (float)PURSUIT_REAR_CLEAR_MM - 0.5f &&      /* the zone words are whole mm */
           rear.d_m >= shield_stop_distance(c, c.backoff_speed_ms);
}

void VelocityBound::update(bool flow_valid, float vx, float vy, bool att_valid, float roll_deg, float pitch_deg, float dt)
{
    if (flow_valid && std::isfinite(vx) && std::isfinite(vy)) {
        b_.vx_lo = b_.vx_hi = vx;
        b_.vy_lo = b_.vy_hi = vy;
        b_.measured = true;
        return;
    }
    b_.measured = false;
    if (!(dt > 0.0f) || dt > 0.5f) return;
    /* +pitch (nose down) accelerates forward, +roll (right wing down) accelerates right */
    float ax_lo, ax_hi, ay_lo, ay_hi;
    if (att_valid && std::isfinite(roll_deg) && std::isfinite(pitch_deg)) {
        const float e = c_.trim_err_deg;
        const float lim = 80.0f;
        ax_hi = G * tanf(clampf(pitch_deg + e, -lim, lim) * DEG);
        ax_lo = G * tanf(clampf(pitch_deg - e, -lim, lim) * DEG);
        ay_hi = G * tanf(clampf(roll_deg + e, -lim, lim) * DEG);
        ay_lo = G * tanf(clampf(roll_deg - e, -lim, lim) * DEG);
    } else {
        const float a = G * tanf((c_.max_angle_deg + c_.trim_err_deg) * DEG);
        ax_hi = ay_hi = a;
        ax_lo = ay_lo = -a;
    }
    b_.vx_hi += dt * (ax_hi - drag_for(c_, b_.vx_hi, true) * b_.vx_hi);
    b_.vx_lo += dt * (ax_lo - drag_for(c_, b_.vx_lo, false) * b_.vx_lo);
    b_.vy_hi += dt * (ay_hi - drag_for(c_, b_.vy_hi, true) * b_.vy_hi);
    b_.vy_lo += dt * (ay_lo - drag_for(c_, b_.vy_lo, false) * b_.vy_lo);
    if (b_.vx_lo > b_.vx_hi) b_.vx_lo = b_.vx_hi = 0.5f * (b_.vx_lo + b_.vx_hi);
    if (b_.vy_lo > b_.vy_hi) b_.vy_lo = b_.vy_hi = 0.5f * (b_.vy_lo + b_.vy_hi);
}

ShieldOut shield_apply(const ShieldConfig &c, const ShieldIn &in)
{
    ShieldOut o;
    const SectorView &f = in.view.front;
    const SectorView &r = in.view.rear;
    const bool flow = in.v.measured;
    const float m = c.max_angle_deg;

    const float v_f = sector_limit(c, f, false);
    const float v_b = sector_limit(c, r, true);
    o.v_front = v_f;
    o.v_rear = v_b;
    const bool front_sensed = f.state == SECTOR_STREAMING;
    const bool keepout = front_sensed && f.d_m < c.keepout_m;
    const bool inside = front_sensed && f.d_m < c.backoff_m;
    const bool backing = inside && shield_rear_clear(c, r);
    o.hold_land = inside && !backing;

    /* Speeds toward each direction: the measurement (both ends equal), or the worse end of the bound. */
    const float s_fwd = in.v.vx_hi;
    const float s_back = -in.v.vx_lo;
    const float s_right = in.v.vy_hi;
    const float s_left = -in.v.vy_lo;

    float fwd_cap = lean_max(c, v_f, s_fwd, curve_decel(c, f, v_f, s_fwd));
    float back_cap = lean_max(c, v_b, s_back, curve_decel(c, r, v_b, s_back));
    float right_cap = lean_max(c, c.side_speed_ms, s_right);
    float left_cap = lean_max(c, c.side_speed_ms, s_left);
    if (!flow) {                       /* a bound, not a measurement: only remove tilt, never brake on it */
        fwd_cap = fmaxf(fwd_cap, 0.0f);
        back_cap = fmaxf(back_cap, 0.0f);
        right_cap = fmaxf(right_cap, 0.0f);
        left_cap = fmaxf(left_cap, 0.0f);
    }

    float pitch = clampf(in.pitch_deg, -m, m);
    float roll = clampf(in.roll_deg, -m, m);
    if (backing) {
        const float v_bt = fminf(c.backoff_speed_ms, v_b);
        const float lean = flow ? lean_max(c, v_bt, s_back) : atanf(c.drag_min_per_s * v_bt / G) * RAD;
        pitch = fminf(pitch, -lean);
        o.bits |= PURSUIT_SHIELD_BACKING;
    }
    float lo = -back_cap, hi = fwd_cap;
    /* no forward command inside the keep-out, but the lean that stops a measured backward motion (rule 2a) */
    if (keepout) hi = fminf(hi, rear_brake(c, r, flow, s_back, back_cap));
    if (lo > hi) lo = hi;
    const float p_in = pitch, r_in = roll;
    pitch = clampf(pitch, lo, hi);
    roll = clampf(roll, -left_cap, right_cap);
    if (pitch != p_in || roll != r_in) o.bits |= PURSUIT_SHIELD_SPEED_CAP;
    pitch = clampf(pitch, -m, m);
    roll = clampf(roll, -m, m);

    if (keepout) o.bits |= PURSUIT_SHIELD_KEEPOUT;
    if (o.hold_land) o.bits |= PURSUIT_SHIELD_HOLD_LAND;
    if (f.state != SECTOR_STREAMING) o.bits |= PURSUIT_SHIELD_FRONT_BLIND;
    if (r.state != SECTOR_STREAMING) o.bits |= PURSUIT_SHIELD_REAR_BLIND;
    if (!flow) o.bits |= PURSUIT_SHIELD_NO_FLOW;
    if (fabsf(pitch - in.pitch_deg) > 1e-3f || fabsf(roll - in.roll_deg) > 1e-3f) o.bits |= PURSUIT_SHIELD_ACTIVE;
    o.pitch_deg = pitch;
    o.roll_deg = roll;
    return o;
}
