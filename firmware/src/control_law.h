/* The flight control law, shared by the aircraft (main.cpp) and the
 * software-in-the-loop harness (sim/sil). One compiled copy of the cascade:
 * no port, nothing to drift.
 *
 *   attitude setpoint -> angle P -> rate setpoint -> rate PID -> torque
 *   throttle: altitude hold or pass-through, landing cap, armed-idle gate,
 *             battery limiter, ceiling
 *   torque + throttle -> quad-X mixer -> idle floor -> four motor duties
 *
 * Free of Arduino headers. Behaviour is identical to the block it replaced in
 * main.cpp (2026-11-17); the SIL and the native tests are the check.
 */
#ifndef PURSUIT_CONTROL_LAW_H
#define PURSUIT_CONTROL_LAW_H

#include <stdint.h>

#include "alt_hold.h"
#include "flight_state.h"
#include "mixer.h"
#include "pid.h"

/* Outer-loop gain: 6 deg/s of rotation demanded per degree of attitude
 * error, capped at the airframe's rate limit. Gentle on purpose: the angle
 * loop's input is a filtered estimate with real lag, and pushing it hard is
 * how a cascade starts fighting itself. */
static constexpr float ANGLE_KP = 6.0f;

struct ControlInputs {
    uint8_t  state;            /* FlightState::state() */
    Setpoint sp;               /* FlightState::setpoint() */
    float    roll_deg;         /* attitude estimate */
    float    pitch_deg;
    float    gx_dps;           /* body rates, FLU, deg/s */
    float    gy_dps;
    float    gz_dps;
    float    dt_s;
    float    height_m;         /* fused height above the arming point */
    bool     height_fresh;     /* fused height younger than 200 ms */
    bool     baro_present;
    float    pack_volts;       /* instant pack voltage, for altitude hold */
    float    batt_scale;       /* Battery::throttle_scale() */
    bool     imu_lost;         /* ImuWatchdog::lost(): the estimate and gyro sample are frozen */
};

struct ControlOutputs {
    MotorOutputs motors;
    float roll_cmd;            /* rate-loop outputs, normalised torque */
    float pitch_cmd;
    float yaw_cmd;
    float throttle;            /* after every limit */
};

class ControlLaw {
public:
    void configure();
    /* Clears the rate-loop integrators and filters (on disarm). */
    void reset();
    ControlOutputs step(const ControlInputs &in, AltitudeHold &alt);

private:
    AnglePid ang_roll_, ang_pitch_;
    RatePid  rate_roll_, rate_pitch_, rate_yaw_;
};

/* IMU loss watchdog. Accumulates the time since the last good sample and
 * reports, once, when it passes IMU_LOSS_TIMEOUT_S while the motors are
 * enabled. The caller lands the aircraft. */
class ImuWatchdog {
public:
    /* Returns true on the pass that declares the loss. */
    bool update(bool sample_valid, float dt_s, bool motors_enabled);
    float bad_s() const { return bad_s_; }
    bool lost() const { return declared_; }
private:
    float bad_s_ = 0.0f;
    bool  declared_ = false;
};

/* Touchdown detector for LANDING (found by the software-in-the-loop sim). Fires once the fused
 * height has read below 5 cm for 0.3 s while landing. Blind without a fresh
 * height, by design: then the LANDING_TIMEOUT_MS backstop in flight_state.cpp
 * ends the landing instead. */
class LandingDetector {
public:
    bool update(uint8_t state, bool height_fresh, float height_m, float dt_s);
private:
    float low_s_ = 0.0f;
};

#endif
