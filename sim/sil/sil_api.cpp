/* Software-in-the-loop bridge: the firmware's own flight objects behind a C API, loaded by sim/sil/sil.py.
 *
 * Compiled from the same sources as the aircraft (firmware/src): FlightState, Madgwick, Battery,
 * AltitudeHold, ControlLaw, ImuWatchdog. This file only sequences them in the order main.cpp's loop()
 * does; it holds no control logic of its own. Hardware (I2C, WiFi, PWM, ADC) is replaced by the arguments.
 *
 * Order per step, as in main.cpp loop():
 *   state.tick -> IMU watchdog / estimator -> battery (critical -> emergency_land)
 *   -> motors enabled ? control law : stop, reset integrators, re-seat altitude hold
 */
#include <stdint.h>
#include <string.h>

#include "alt_hold.h"
#include "battery.h"
#include "config.h"
#include "control_law.h"
#include "flight_state.h"
#include "madgwick.h"

namespace {
struct Sil {
    FlightState state;
    Madgwick ahrs{0.06f};
    Battery batt;
    AltitudeHold alt;
    ControlLaw law;
    ImuWatchdog wd;
    LandingDetector landed;
    EulerAngles att{0, 0, 0};
    float gx = 0, gy = 0, gz = 0;     /* last good gyro sample, as main.cpp keeps g_imu_sample */
    bool imu_loss_declared = false;
    uint32_t imu_loss_count = 0;
};
}

extern "C" {

void *sil_new(float pack_volts, float ax, float ay, float az)
{
    Sil *s = new Sil();
    s->law.configure();
    s->alt.configure(default_alt_hold_config());
    s->batt.reset(pack_volts);
    s->ahrs.align_to_accel(ax, ay, az);
    s->att = s->ahrs.euler();
    s->state.sensors_ready();
    return s;
}

void sil_free(void *h) { delete static_cast<Sil *>(h); }

int sil_packet(void *h, const uint8_t *buf, uint32_t len, uint32_t now_ms)
{
    return static_cast<Sil *>(h)->state.on_packet(buf, len, now_ms) ? 1 : 0;
}

/* out[0..3] motor duty M1..M4, [4] roll est, [5] pitch est, [6] yaw est, [7] throttle,
 * [8] state, [9] imu loss declared (0/1), [10] battery critical (0/1), [11] battery throttle scale */
void sil_step(void *h, uint32_t now_ms, float dt_s,
              int imu_valid, float gx, float gy, float gz, float ax, float ay, float az,
              float height_m, int height_valid, float pack_volts, float *out)
{
    Sil *s = static_cast<Sil *>(h);
    s->state.tick(now_ms);

    if (s->wd.update(imu_valid != 0, dt_s, s->state.motors_enabled())) {
        s->state.emergency_land();
        s->imu_loss_declared = true;
        s->imu_loss_count++;
    }
    if (imu_valid) {
        s->gx = gx; s->gy = gy; s->gz = gz;
        s->ahrs.update(gx, gy, gz, ax, ay, az, dt_s);
        s->att = s->ahrs.euler();
    }

    s->batt.update(pack_volts, dt_s);
    s->state.set_battery_critical(s->batt.critical());
    if (s->batt.critical()) s->state.emergency_land();

    MotorOutputs m{0, 0, 0, 0};
    float throttle = 0.0f;
    if (s->state.motors_enabled()) {
        ControlInputs ci;
        ci.state = s->state.state();
        ci.sp = s->state.setpoint();
        ci.roll_deg = s->att.roll;
        ci.pitch_deg = s->att.pitch;
        ci.gx_dps = s->gx; ci.gy_dps = s->gy; ci.gz_dps = s->gz;
        ci.dt_s = dt_s;
        ci.height_m = height_m;
        ci.height_fresh = height_valid != 0;
        ci.baro_present = false;
        ci.pack_volts = s->batt.instant_volts();
        ci.batt_scale = s->batt.throttle_scale();
        ci.imu_lost = s->wd.lost();
        const ControlOutputs co = s->law.step(ci, s->alt);
        m = co.motors;
        throttle = co.throttle;
        if (s->landed.update(ci.state, ci.height_fresh, height_m, dt_s)) s->state.disarm();
    } else {
        s->law.reset();
        s->alt.arm(height_valid ? height_m : 0.0f);
    }
    out[0] = m.m1; out[1] = m.m2; out[2] = m.m3; out[3] = m.m4;
    out[4] = s->att.roll; out[5] = s->att.pitch; out[6] = s->att.yaw;
    out[7] = throttle;
    out[8] = (float)s->state.state();
    out[9] = s->imu_loss_declared ? 1.0f : 0.0f;
    out[10] = s->batt.critical() ? 1.0f : 0.0f;
    out[11] = s->batt.throttle_scale();
}

}
