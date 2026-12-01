/* See control_law.h. The body of step() is the block that lived in main.cpp's
 * loop() under "cascade" and "throttle", moved without change. */
#include "control_law.h"

#include <math.h>

#include "config.h"
#include "pursuit_link.h"
#include "frame.h"

void ControlLaw::configure()
{
    ang_roll_.configure(ANGLE_KP, MAX_YAW_RATE_DPS);
    ang_pitch_.configure(ANGLE_KP, MAX_YAW_RATE_DPS);
    rate_roll_.configure(default_roll_rate_gains());
    rate_pitch_.configure(default_pitch_rate_gains());
    rate_yaw_.configure(default_yaw_rate_gains());
}

void ControlLaw::reset()
{
    rate_roll_.reset();
    rate_pitch_.reset();
    rate_yaw_.reset();
}

ControlOutputs ControlLaw::step(const ControlInputs &in, AltitudeHold &alt)
{
    const Setpoint &sp = in.sp;
    ControlOutputs out;

    /* --- cascade: angle -> rate -> motor demand --------------------------
     * The outer loop turns "be at 10 degrees" into "rotate at N deg/s";
     * the inner loop makes that rotation actually happen. Yaw skips the
     * outer loop entirely because the command is already a rate: there is
     * no absolute heading to hold without a magnetometer. */
    if (in.imu_lost) {
        /* IMU lost (2026-11-17, found by the software-in-the-loop sim). The attitude
         * estimate and the gyro sample are frozen. Feeding them on made the
         * PIDs hold a constant torque and the aircraft rolled past 90 deg in
         * the SIL while "landing". With no measurement there is nothing to
         * close a loop on: command zero torque, so all four motors give
         * equal thrust, and let the throttle below bring it down. */
        out.roll_cmd = out.pitch_cmd = out.yaw_cmd = 0.0f;
        reset();
    } else {
        const float roll_rate_sp = ang_roll_.update(sp.roll_deg, in.roll_deg);
        const float pitch_rate_sp = ang_pitch_.update(sp.pitch_deg, in.pitch_deg);
        out.roll_cmd = rate_roll_.update(roll_rate_sp, in.gx_dps, in.dt_s, 0.5f);
        out.pitch_cmd = rate_pitch_.update(pitch_rate_sp, in.gy_dps, in.dt_s, 0.5f);
        /* Yaw is measured in the protocol's clockwise-positive convention.
         * Raw gz here is positive-feedback: see frame.h and the closed-loop
         * test that pins this. */
        out.yaw_cmd = rate_yaw_.update(sp.yaw_rate_dps,
                                       pursuit_yaw_rate_cw(in.gz_dps), in.dt_s, 0.3f);
    }

    /* --- throttle: altitude hold, or straight through -------------------
     * A height reading older than ~200 ms is not a height (in.height_fresh).
     * The altitude loop degrades to passing the commanded throttle through
     * rather than holding a number it can no longer measure. */
    /* LANDING with a fresh height flies the altitude hold down to the floor:
     * ONE update toward 0 m. Its setpoint slews at max_climb_ms (0.6 m/s), so
     * the descent rate is known, and the hold is free to brake at the floor.
     * (A first version also ran the normal update toward the commanded height
     * in the same pass; the two slews cancelled and the SIL hovered until the
     * backstop cut the motors.)
     *
     * Every other landing, and any IMU loss, caps THRUST at 90 % of hover.
     * Thrust goes as duty squared, so the old cap of 0.80 x hover DUTY was
     * 0.64 x hover thrust: a 0.36 g fall, 2.5 m/s at touchdown from 1 m in
     * the software-in-the-loop sim. 0.90 thrust is duty x sqrt(0.90) = 0.9487. */
    const bool landing = (in.state == PURSUIT_STATE_LANDING);
    const bool held_landing = landing && in.height_fresh && !in.imu_lost;
    float throttle;
    if (held_landing) {
        alt.set_pack_voltage(in.pack_volts);
        throttle = alt.update(0.0f, in.height_m, true, alt.hover_effective(), in.dt_s);
    } else if (sp.alt_hold) {
        /* The laptop asks for a height; the aircraft decides whether that
         * height is one it can actually measure. A height older than ~200 ms
         * is not a height (in.height_fresh): the hold falls back to the
         * commanded throttle rather than holding a number it cannot see. */
        const float target_m = pursuit_clamp_alt_setpoint(
            sp.alt_sp_m, in.baro_present, ALT_CEILING_TOF_M, ALT_CEILING_BARO_M);
        alt.set_pack_voltage(in.pack_volts);
        throttle = alt.update(target_m, in.height_m, in.height_fresh,
                              alt.hover_effective(), in.dt_s);
    } else {
        throttle = sp.alt_sp_m;   /* the field carries throttle directly */
    }
    if ((landing && !held_landing) || in.imu_lost) {
        throttle = fminf(throttle, alt.hover_effective() * 0.9487f);
    }

    /* ARMED is authorised-not-flying: hold idle until FLYING. */
    throttle = pursuit_armed_idle_gate(in.state, throttle, MIN_SPIN_THROTTLE);

    /* Battery limiting last, so it can override everything above. */
    throttle *= in.batt_scale;
    if (throttle > MAX_THROTTLE) throttle = MAX_THROTTLE;
    out.throttle = throttle;

    MotorOutputs m = mix_quad_x(out.roll_cmd, out.pitch_cmd, out.yaw_cmd, throttle);
    out.motors = apply_idle_floor(m, MIN_SPIN_THROTTLE, true);
    return out;
}

bool ImuWatchdog::update(bool sample_valid, float dt_s, bool motors_enabled)
{
    if (sample_valid) {
        bad_s_ = 0.0f;
        declared_ = false;
        return false;
    }
    if (dt_s > 0.0f) bad_s_ += dt_s;
    if (!declared_ && bad_s_ >= IMU_LOSS_TIMEOUT_S && motors_enabled) {
        declared_ = true;
        return true;
    }
    return false;
}

bool LandingDetector::update(uint8_t state, bool height_fresh, float height_m, float dt_s)
{
    if (state != PURSUIT_STATE_LANDING || !height_fresh || !(height_m < 0.05f)) {
        low_s_ = 0.0f;
        return false;
    }
    low_s_ += dt_s;
    return low_s_ >= 0.30f;
}
