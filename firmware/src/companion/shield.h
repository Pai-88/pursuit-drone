/* The shield: a speed-and-separation limit on every tilt command, whatever its source (FRONTIER_2026-11-21.md
 * section 2.5 item 5, DECISIONS_2026-11-22.md section 1). Free of Arduino headers: host-tested in test/test_shield.
 *
 * Inputs: what the front time-of-flight sensor (VL53L5CX, 4x4 at 30 Hz) and the optional rear one (VL53L1X, one zone)
 * count nearest (tof.h builds that view: valid returns, and "no return" counted at the range the sensor is guaranteed
 * to see a dark target at, never as open space: 1.8 to 1.9 m in the dark), and the ground velocity: the optical flow
 * when it is valid, otherwise a drag-model bound that assumes the worse case (VelocityBound below).
 *
 * Rules, in the order they act on a commanded roll and pitch (+roll right wing down, +pitch nose down = forward):
 *   1. Approach speed toward each sensed sector is held under
 *          v_max(d) = a (-T + sqrt(T^2 + 2 (d - C) / a))           T 0.35 s, a 2.0 m/s^2, C 0.35 m (est, until the
 *      system-identification flights measure T and a); v_max is 0 at d <= C. v_max(d) is the speed from which the
 *      aircraft stops within d - C after a reaction time T and a braking deceleration a: v T + v^2 / (2 a) = d - C.
 *   2. No forward command while any counted front return is under keepout_m (1.5 m), the followed person included.
 *   2a. One exception, the owner's decision of 1 Dec 2026: a forward lean that only stops a backward motion. With flow
 *      valid, the rear streaming with a measured and trusted return, and the measured backward speed over
 *      brake_floor_ms, the lean is at most what the rear governor asks for at that distance and at most
 *          atan((v_back - brake_floor_ms) / (brake_T_s g)),
 *      which is 0 at the floor: it ends before the aircraft stops. brake_T_s is longer than T_s: a lean held for the
 *      whole reaction time takes at most T_s / brake_T_s = 0.7 of the speed (calc). No flow, a blind, absent, untrusted
 *      or no-return rear: 0, as before.
 *   3. Under backoff_m (1.2 m): back away at backoff_speed_ms if the rear sensor is fitted, streaming and has room to
 *      stop in; otherwise (rear blind, blocked or not fitted) hold and land: the caller starts a committed landing once
 *      land_frames (2) consecutive front frames have shown it (companion.cpp). One frame can carry one bad sample (a
 *      floor return outside the floor mask on a height seeded from one range sample, SIL s01_gate3_b, 29 Nov); a real
 *      object inside 1.2 m is still there one frame later, 0.053 m closer at 1.6 m/s (calc). The no-forward rule (2)
 *      and the hold act on the first frame.
 *   4. A blind sector (fitted, and no new frame for 80 ms in front or 100 ms behind: tof.h) allows blind_speed_ms
 *      (0.3 m/s) toward it. The rear with no sensor fitted allows 0: the aircraft never backs away blind, and braking
 *      forward motion is all a nose-up may do.
 *   5. Sideways speed is capped at side_speed_ms (0.3 m/s) both ways (the sides are not sensed).
 *   6. The 12 deg follow clamp stays (max_angle_deg). The yaw clamp is the companion's own.
 * The limit is a speed governor on each axis and direction: the lean toward a direction may be at most
 *      lean_max(v_lim, v) = atan(c_min v_lim / g) + kv (v_lim - v)        (deg; kv 10 deg per m/s, as the HOLD lean)
 * where v is the speed in that direction. The first term is the steady lean that holds v_lim at the lowest drag in
 * the model, so the aircraft settles at v_lim at most; past v_lim the bound goes negative and the governor brakes.
 * Toward a sector whose nearest counted return is a measured one (a real object, taken as standing still), v_lim falls
 * as the aircraft closes, and holding v_max(d) takes the deceleration dv_max/dt = -v a / (v_max + a T) (calc, from
 * v T + v^2 / (2 a) = d - C). That deceleration is fed forward:
 *      lean_max = atan((c_min v_lim - v a / (v_lim + a T)) / g) + kv (v_lim - v)        (deg)
 * Without it the proportional term alone needed a speed excess of about 1.1 m/s to call for 2 m/s^2 (atan(2 / g) =
 * 11.5 deg at 10 deg per m/s, calc), so the speed ran over v_max(d) all the way in and the SIL's 12 deg charge at a wall
 * stopped 0.091 m short of it against the 0.35 m kept (s14_charge_go, 29 Nov). A no-return counted at the guaranteed
 * range is not an object that comes closer: no feed-forward toward it. With
 * flow invalid the speed is only a bound: then the shield only removes tilt toward a direction (the bound is clipped
 * at 0) and never brakes on a guess, because a lean against a speed the aircraft may not have is itself a move into
 * an unsensed direction. It never adds thrust; it adds speed only in the one rule that backs away (3).
 */
#ifndef PURSUIT_COMPANION_SHIELD_H
#define PURSUIT_COMPANION_SHIELD_H

#include <stdint.h>

#include "pursuit_link.h"

struct ShieldConfig {
    float T_s              = 0.35f;   /* reaction time (est until measured, FRONTIER step 17) */
    uint8_t land_frames    = 2;       /* consecutive front frames inside backoff_m before the committed landing (rule 3) */
    float a_ms2            = 2.0f;    /* braking deceleration (est until measured) */
    float C_m              = 0.35f;   /* margin kept to the object (est) */
    float keepout_m        = 1.5f;    /* no forward command inside this */
    float backoff_m        = 1.2f;    /* back away (rear clear) or hold and land, inside this */
    float blind_speed_ms   = 0.3f;    /* toward a blind sector */
    float side_speed_ms    = 0.3f;    /* sideways, both ways */
    float backoff_speed_ms = 0.5f;    /* backing-away speed (est); the rear needs room to stop from it */
    float brake_floor_ms   = 0.05f;   /* rule 2a: no forward lean at or under this measured backward speed (est) */
    float brake_T_s        = 0.50f;   /* rule 2a: the brake takes at most (v - floor) / brake_T_s of deceleration (est) */
    float design_speed_ms  = 1.5f;    /* walking pace, the follow's design point: the front must see a dark target at
                                         least as far as the stop from it (and the keep-out) before a take-off */
    float kv_deg_per_ms    = 10.0f;   /* governor gain: the HOLD lean gain */
    float max_angle_deg    = 12.0f;   /* the follow clamp */
    float drag_min_per_s   = 0.35f;   /* lowest drag / mass in the model: 0.05 N per m/s at 0.14 kg (est) */
    float drag_max_per_s   = 1.5f;    /* highest: 0.15 N per m/s at 0.10 kg (est) */
    float trim_err_deg     = 2.0f;    /* level error between Betaflight's attitude and the thrust axis (est, FC-06) */
};

/* v_max(d): the approach speed the aircraft can still stop from before d - C. 0 at d <= C. */
float shield_vmax(const ShieldConfig &c, float d_m);
/* Distance needed to stop from v: v T + v^2 / (2 a) + C (the inverse of shield_vmax). */
float shield_stop_distance(const ShieldConfig &c, float v_ms);

/* One sensed direction. */
enum SectorState : uint8_t {
    SECTOR_ABSENT = 0,     /* no sensor fitted (or none found at boot) */
    SECTOR_BLIND,          /* fitted, but no fresh frame (80 ms front, 100 ms rear), or the bus failed */
    SECTOR_STREAMING,
};
struct SectorView {
    uint8_t state = SECTOR_ABSENT;
    float   d_m = 1e9f;          /* nearest counted return (valid targets, and no-returns at the guaranteed range), m */
    float   guard_m = 0.0f;      /* guaranteed range at the ambient light the sensor reports, m */
    bool    measured = false;    /* d_m is a valid return (an object), not a no-return counted at the guaranteed range */
    bool    untrusted = false;   /* rear only: a return with a status not trusted. Counted as before, never clear */
    uint32_t frame = 0;          /* the sensor frame this view comes from; 0: no counter (each pass counts as new) */
};
struct ShieldView {
    SectorView front, rear;
};

/* Ground velocity as the shield sees it: an interval per axis, body frame, m/s (vx forward, vy right). With flow
 * valid both ends are the measurement; without it they are the drag-model bound. */
struct VelBounds {
    float vx_lo = 0.0f, vx_hi = 0.0f;
    float vy_lo = 0.0f, vy_hi = 0.0f;
    bool  measured = false;      /* from flow this pass */
};

/* The worst-case velocity interval while flow is invalid. Each pass with flow valid it snaps to the measurement; each
 * pass without, it integrates a = g tan(lean +- trim error) - c v from the measured attitude, with the drag c chosen
 * per end to widen the interval (the lowest drag keeps a speed longest, the highest pulls the far end toward 0 the
 * least fast). On the ground it is reset to 0: an aircraft standing on the floor is not moving. */
class VelocityBound {
public:
    explicit VelocityBound(const ShieldConfig &c = ShieldConfig()) : c_(c) {}
    void reset() { b_ = VelBounds(); }
    void update(bool flow_valid, float vx, float vy, bool att_valid, float roll_deg, float pitch_deg, float dt);
    const VelBounds &bounds() const { return b_; }

private:
    ShieldConfig c_;
    VelBounds b_;
};

struct ShieldIn {
    ShieldView view;
    VelBounds  v;
    float roll_deg = 0.0f, pitch_deg = 0.0f;   /* the command, already inside the follow clamp */
};

struct ShieldOut {
    float   roll_deg = 0.0f, pitch_deg = 0.0f;
    uint8_t bits = 0;                          /* PURSUIT_SHIELD_* */
    bool    hold_land = false;                 /* under backoff_m and nowhere to back to: start a committed landing */
    float   v_front = 0.0f, v_rear = 0.0f;     /* the speed limits used, m/s (for the readout) */
};

/* Apply the rules above to one tilt command. Pure. */
ShieldOut shield_apply(const ShieldConfig &c, const ShieldIn &in);

/* Rear has room to back away in: fitted, streaming, its return trusted, and its counted distance at least
 * PURSUIT_REAR_CLEAR_MM (0.80 m, vision/pursuit/protocol.py: the vision reverse gate's number too) and never less than
 * the stop from backoff_speed (0.588 m, calc). 0.80 m is a guarantee only for the mode and target of its datasheet row:
 * VL53L1X long mode, 100 ms, 17 % grey filling the field, dark (DS12385 Rev 8 Table 17). Short mode as run here has no
 * published minimum. */
bool shield_rear_clear(const ShieldConfig &c, const SectorView &rear);

#endif
