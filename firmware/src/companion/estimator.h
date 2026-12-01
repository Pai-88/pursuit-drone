/* Companion state estimation: height and vertical speed, and ground velocity from optical flow.
 *
 * Height (HeightKF): a two-state Kalman filter, x = [h, vz]. The prediction runs on the flight controller's
 * accelerometer (MSP_RAW_IMU, 50 Hz): vertical acceleration ~ f_z cos(roll) cos(pitch) - g. In steady flight the
 * specific force lies along body z (thrust), so the dropped f_x, f_y terms are drag-sized; at the 12 deg follow
 * envelope the approximation costs under 2 %. The update is the VL53L0X range, tilt-corrected.
 *   - Spike rejection: an innovation whose squared Mahalanobis distance exceeds GATE is not applied.
 *   - Terrain steps: N rejected samples in a row that agree with each other (a table edge, a step) re-seat the
 *     height on the new surface without a throttle transient: the filter keeps vz (clamped to 1 m/s) and moves h.
 *   - The update runs only on a NEW range sample (the 3901-L0X reports at about 30 Hz, the loop runs at 50 Hz);
 *     feeding a held sample twice counted it twice.
 *
 * Ground velocity (FlowVelocity): the PMW3901 reports image motion, which is ground motion plus the body's own
 * rotation. Subtract the gyro rate, scale by height:  v = (flow_rate - body_rate) * h.
 *   flow_rate = raw * scale / dt (rad/s). The scale depends on the sensor's lens and firmware: calibrate it with
 *   FlowScaleCal (hand-rotate the aircraft over a still, textured floor: flow should equal the body rate; the
 *   least-squares slope is the scale).
 * Axis pairing and signs come out of FlowCalibrator (signed scales, optional x/y swap); the translation sign is
 * checked on the bench (docs/BUILD.md s3: carry it 1 m forward props off, vx must read positive).
 *   Lever arm: the lens is not at the rotation centre. The rigid body turns about its centre of gravity, and in
 *   Quatrefoil r3 the lens is 34.35 mm ahead of, 0.68 mm right of and 10.57 mm below the CG (r3_layout.py FLOW, r3_cg.py
 *   CG (0.65, 0.68, 11.42) mm) (calc); estimator.h earlier quoted it from the gyro (35.0 ahead, 2.0 right), which does
 *   not matter for a rigid body. The lens moves at v_cg + w x r_lens, so a 200 deg/s yaw read 0.12 m/s sideways (calc;
 *   SIL 0.119 m/s, and HOLD flew 0.37 m after a 4 s yaw at 200 deg/s, 29 Nov). update() removes w x r_lens with the
 *   three gyro rates, giving the CG's velocity. The yaw term needs the sign of Betaflight's yaw gyro: yaw_sign, + for
 *   nose right as Betaflight's yaw setpoint (spec); the bench check is a hand yaw at about 90 deg/s about the CG over a
 *   textured floor, vy within +/- 0.02 m/s, a wrong sign reads about 0.11 m/s (calc).
 *
 * Free of Arduino headers: host-tested.
 */
#ifndef PURSUIT_COMPANION_ESTIMATOR_H
#define PURSUIT_COMPANION_ESTIMATOR_H

#include <math.h>
#include <stdint.h>

class HeightKF {
public:
    struct Config {
        /* m/s^2, process noise on the acceleration input. Covers prop vibration left after Betaflight's own accel
         * filter (2 to 3 m/s^2 assumed until the blackbox shows it). 0.6 trusted the accelerometer so much that a
         * vibrating airframe walked the height away from the range. */
        float accel_sigma = 2.5f;
        /* m, VL53L0X on the 3901-L0X: 2 to 3 cm over a real floor. 0.012 made the 3-sigma gate about 4 cm, so ordinary
         * noise was rejected as spikes. */
        float range_sigma = 0.03f;
        float gate = 9.0f;            /* squared Mahalanobis distance: 3 sigma */
        int   step_n = 6;             /* consecutive consistent rejections that mean a new surface */
        /* How close those rejected samples must be to each other. 0.08 was under 2 sigma of the difference of two
         * 3 cm samples: a quarter of real steps restarted the run, the rejection average reached kf_reject_max first
         * and the hold flew the raw range through a table edge (SIL finding D-08). */
        float step_agree_m = 0.12f;
        /* After two or more rejections, an accepted correction larger than this is the same new surface: re-seat. */
        float reseat_jump_m = 0.05f;
        float reseat_vz_max = 1.0f;   /* m/s: a re-seat keeps vz, but never more than this */
    };
    HeightKF() : HeightKF(Config()) {}
    explicit HeightKF(const Config &c) : c_(c) {}

    void reset(float h);
    /* Re-seat on a new surface: height h, climb rate vz kept but never beyond reseat_vz_max, covariance as after
     * reset(). update() does it after step_n agreeing rejections, or on a large correction after two or more. */
    void reseat(float h, float vz);
    void predict(float az_world_ms2, float dt);     /* az: up positive, gravity already removed */
    /* Returns true if the measurement was applied (or re-seated the filter on a step). */
    bool update(float h_meas);
    float h() const { return h_; }
    float vz() const { return vz_; }
    /* Standard deviation of h from the filter's covariance, m (the range noise right after a reset or re-seat). */
    float h_sigma() const { return P00_ > 0.0f ? sqrtf(P00_) : 0.0f; }
    bool seeded() const { return seeded_; }
    bool last_rejected() const { return last_rej_; }
    int rejected_in_row() const { return rej_n_; }
    /* The last update() re-seated the filter: the height stepped to a new surface. Not motion. */
    bool reseated() const { return reseated_; }

private:
    Config c_;
    float h_ = 0.0f, vz_ = 0.0f;
    float P00_ = 1.0f, P01_ = 0.0f, P11_ = 1.0f;
    bool seeded_ = false;
    int rej_n_ = 0;
    float rej_first_ = 0.0f;
    float rej_sum_ = 0.0f;        /* sum of the run's innovations */
    bool last_rej_ = false;
    bool reseated_ = false;
};

/* Vertical acceleration (m/s^2, up positive, gravity removed) from body specific force in g. */
float accel_up_ms2(float fz_g, float roll_deg, float pitch_deg);

class FlowVelocity {
public:
    struct Config {
        /* rad per raw count, SIGNED, per axis; 0 = uncalibrated (velocity invalid). Set by FlowCalibrator, so a sensor
         * mounted with either axis reversed calibrates to a negative scale instead of failing. */
        float scale_x = 0.0f, scale_y = 0.0f;
        bool  swap_xy = false;        /* sensor turned 90 deg: its x axis sees roll, its y axis sees pitch */
        /* Translation sign per axis after the rotation compensation. Calibration cannot see it (a rotation looks the
         * same either way); the props-off "carry it 1 m forward, vx > 0" bench gate checks it (docs/BUILD.md s3). */
        float vel_sign_x = 1.0f, vel_sign_y = 1.0f;
        float lpf_hz = 4.0f;
        uint8_t min_quality = 30;
        float min_h = 0.08f, max_h = 1.8f;
        /* lens from the centre of gravity, body axes: forward, right, down, m (calc, Quatrefoil r3, see above) */
        float lens_x_m = 0.0344f, lens_y_m = 0.0007f, lens_z_m = 0.0106f;
        float yaw_sign = 1.0f;        /* gyro yaw + = nose right (spec, Betaflight setpoint sign; bench check above) */
        /* s without an accepted sample before the velocity is dropped: ten 50 Hz loop ticks. Without this a sensor that
         * stopped sending left HOLD leaning on its last velocity until the failsafe landing. */
        float max_age_s = 0.2f;
    };
    FlowVelocity() : FlowVelocity(Config()) {}
    explicit FlowVelocity(const Config &c) : c_(c) {}

    /* Ages the last accepted sample by dt; past max_age_s the velocity is no longer valid. Call once per loop step,
     * whether or not a sample arrived. */
    void tick(float dt);
    /* raw counts accumulated over dt (the real time they cover), gyro in deg/s (body roll + right wing down, pitch +
     * nose down, yaw). The velocity returned is the CG's: the lens's less w x r_lens. */
    void update(int32_t raw_x, int32_t raw_y, uint8_t quality, float gyro_roll_dps, float gyro_pitch_dps,
                float h, float dt, float gyro_yaw_dps = 0.0f);
    bool valid() const { return valid_; }
    float vx() const { return vx_; }   /* m/s, body forward (after the bench sign check) */
    float vy() const { return vy_; }   /* m/s, body right */
    void set_calibration(float sx, float sy, bool swap) { c_.scale_x = sx; c_.scale_y = sy; c_.swap_xy = swap; }
    bool calibrated() const { return c_.scale_x != 0.0f && c_.scale_y != 0.0f; }
    void invalidate() { valid_ = false; }

private:
    Config c_;
    float vx_ = 0.0f, vy_ = 0.0f;
    bool valid_ = false;
    float age_s_ = 0.0f;              /* since the last accepted sample */
};

/* Least-squares flow scale from a hand rotation over a still floor: minimise sum (s * raw/dt - body_rate)^2. */
class FlowScaleCal {
public:
    void add(float raw_per_s, float body_rate_rad_s);
    int n() const { return n_; }
    /* Slope through the origin; 0 if under-determined. */
    float scale() const;
    /* Fraction of the body-rate variance the fit explains: trust the scale above about 0.9. */
    float r2() const;
private:
    double sxx_ = 0, sxy_ = 0, syy_ = 0;
    int n_ = 0;
};

/* Hand-rotation calibration that works whatever way round the sensor is mounted. It fits both pairings
 * (sensor x with pitch and y with roll, or swapped) with signed slopes, and keeps the pairing that fits better.
 * Feed it counts per second over the same interval as the gyro rates. */
class FlowCalibrator {
public:
    struct Result {
        bool  ok = false;
        float scale_x = 0.0f, scale_y = 0.0f;   /* signed, rad per count */
        bool  swap = false;
        float r2 = 0.0f;                        /* the worse axis of the chosen pairing */
    };
    void add(float raw_x_per_s, float raw_y_per_s, float gyro_roll_dps, float gyro_pitch_dps);
    int n() const { return xp_.n(); }
    /* ok needs r^2 > min_r2 on both axes of the chosen pairing and |scale_x|, |scale_y| within 20 % of each other. */
    Result result(float min_r2 = 0.9f) const;
private:
    FlowScaleCal xp_, yr_, yp_, xr_;   /* x vs pitch, y vs -roll, y vs pitch, x vs -roll */
};

/* Accelerometer scale, learned on the ground. Betaflight's MSP_RAW_IMU sends acc.accADC: raw sensor
 * counts with the trims removed, NOT 512 per g (2048 per g on an ICM-42688-P at 16 g; 0 on every axis until the
 * accelerometer has been calibrated). The magnitude of a still, disarmed aircraft's accel vector is one g whatever
 * its attitude, so the mean magnitude over a still second is the counts per g. */
class AccScaleLearner {
public:
    struct Config {
        float window_s = 1.0f;
        float still_dps = 2.0f;       /* |gyro| on every axis below this, or the window restarts */
        float min_lsb = 200.0f, max_lsb = 9000.0f;   /* plausible counts per g (256 to 8192 seen in Betaflight drivers) */
        float max_spread = 0.03f;     /* std / mean of the magnitude over the window */
    };
    AccScaleLearner() : AccScaleLearner(Config()) {}
    explicit AccScaleLearner(const Config &c) : c_(c) {}
    /* One MSP_RAW_IMU sample. fc_disarmed must come from MSP_STATUS (a fresh reading); dt is the time since the last. */
    void add(int16_t ax, int16_t ay, int16_t az, float gx_dps, float gy_dps, float gz_dps, bool fc_disarmed, float dt);
    bool learned() const { return learned_; }
    float lsb_per_g() const { return lsb_; }
    /* The last full window was still but its magnitude was implausible (0 = accelerometer never calibrated). */
    bool implausible() const { return implausible_; }
    float last_mean() const { return last_mean_; }
private:
    void restart() { t_ = 0.0f; n_ = 0; s_ = 0.0; ss_ = 0.0; }
    Config c_;
    float t_ = 0.0f;
    int n_ = 0;
    double s_ = 0.0, ss_ = 0.0;
    bool learned_ = false, implausible_ = false;
    float lsb_ = 0.0f, last_mean_ = 0.0f;
};

#endif
