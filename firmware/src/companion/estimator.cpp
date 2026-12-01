#include "estimator.h"

#include <cmath>

namespace {
constexpr float G = 9.80665f;
constexpr float DEG = 3.14159265f / 180.0f;
}

float accel_up_ms2(float fz_g, float roll_deg, float pitch_deg)
{
    return fz_g * G * cosf(roll_deg * DEG) * cosf(pitch_deg * DEG) - G;
}

void HeightKF::reset(float h)
{
    h_ = h;
    vz_ = 0.0f;
    P00_ = c_.range_sigma * c_.range_sigma;
    P01_ = 0.0f;
    P11_ = 0.25f;
    seeded_ = true;
    rej_n_ = 0;
}

void HeightKF::reseat(float h, float vz)
{
    reset(h);
    vz_ = vz > c_.reseat_vz_max ? c_.reseat_vz_max : (vz < -c_.reseat_vz_max ? -c_.reseat_vz_max : vz);
    if (!std::isfinite(vz_)) vz_ = 0.0f;
}

void HeightKF::predict(float az, float dt)
{
    if (!seeded_ || !(dt > 0.0f) || !std::isfinite(az)) return;
    h_ += vz_ * dt + 0.5f * az * dt * dt;
    vz_ += az * dt;
    /* P = F P F' + Q, F = [1 dt; 0 1], Q from a white acceleration of variance q */
    const float q = c_.accel_sigma * c_.accel_sigma;
    const float p00 = P00_ + dt * (2.0f * P01_ + dt * P11_) + q * dt * dt * dt * dt / 4.0f;
    const float p01 = P01_ + dt * P11_ + q * dt * dt * dt / 2.0f;
    const float p11 = P11_ + q * dt * dt;
    P00_ = p00; P01_ = p01; P11_ = p11;
}

bool HeightKF::update(float z)
{
    reseated_ = false;
    if (!std::isfinite(z)) return false;
    if (!seeded_) { reset(z); return true; }
    const float R = c_.range_sigma * c_.range_sigma;
    const float y = z - h_;
    const float S = P00_ + R;
    if (y * y / S > c_.gate) {
        /* Rejected. A run of rejections that agree is a new surface, not noise. */
        if (rej_n_ == 0 || fabsf(z - rej_first_) > c_.step_agree_m) { rej_n_ = 1; rej_first_ = z; rej_sum_ = y; }
        else { rej_n_++; rej_sum_ += y; }
        if (rej_n_ >= c_.step_n) {
            /* Seat on the run's mean offset from the prediction (one sample carries the range noise into the height,
             * and the altitude hold reads its settling as a climb); keep the climb rate (no throttle step from
             * re-seating), but a vz that diverged with the height is not a climb rate: never carry more than
             * reseat_vz_max across */
            reseat(h_ + rej_sum_ / (float)rej_n_, vz_);
            reseated_ = true;
            last_rej_ = false;
            return true;
        }
        last_rej_ = true;
        return false;
    }
    last_rej_ = false;
    const float K0 = P00_ / S, K1 = P01_ / S;
    if (rej_n_ >= 2 && fabsf(K0 * y) > c_.reseat_jump_m) {
        /* Accepted only because the rejections let the covariance grow: the same new surface, found before step_n.
         * Folded in as a correction it would also pump vz by K1 * y, a climb the hold then flies. Re-seat instead. */
        const bool agree = fabsf(z - rej_first_) <= c_.step_agree_m;
        reseat(h_ + (agree ? (rej_sum_ + y) / (float)(rej_n_ + 1) : y), vz_);
        reseated_ = true;
        return true;
    }
    rej_n_ = 0;
    h_ += K0 * y;
    vz_ += K1 * y;
    const float p00 = (1.0f - K0) * P00_;
    const float p01 = (1.0f - K0) * P01_;
    const float p11 = P11_ - K1 * P01_;
    P00_ = p00; P01_ = p01; P11_ = p11;
    return true;
}

void FlowVelocity::tick(float dt)
{
    if (dt > 0.0f) age_s_ += dt;
    if (age_s_ > c_.max_age_s) valid_ = false;
}

void FlowVelocity::update(int32_t raw_x, int32_t raw_y, uint8_t quality, float gr_dps, float gp_dps, float h, float dt,
                          float gy_dps)
{
    if (!(dt > 0.0f) || !calibrated() || quality < c_.min_quality || !(h >= c_.min_h && h <= c_.max_h)) {
        valid_ = false;
        return;
    }
    /* The calibrated scales map the sensor's counts onto the body rates they equal under pure rotation: fx onto the
     * pitch rate, fy onto minus the roll rate. Whatever is left after removing the rotation is translation. */
    const int32_t a = c_.swap_xy ? raw_y : raw_x;
    const int32_t b = c_.swap_xy ? raw_x : raw_y;
    const float fx = a * c_.scale_x / dt;   /* rad/s */
    const float fy = b * c_.scale_y / dt;
    float vx = c_.vel_sign_x * (fx - gp_dps * DEG) * h;   /* the lens */
    float vy = c_.vel_sign_y * (fy + gr_dps * DEG) * h;
    /* to the CG: v_cg = v_lens - w x r_lens, w = (p, q, r) body rates, q + nose up (estimator.h, lever arm) */
    const float p = gr_dps * DEG, q = -gp_dps * DEG, r = std::isfinite(gy_dps) ? c_.yaw_sign * gy_dps * DEG : 0.0f;
    vx -= q * c_.lens_z_m - r * c_.lens_y_m;
    vy -= r * c_.lens_x_m - p * c_.lens_z_m;
    const float al = 1.0f - expf(-2.0f * 3.14159265f * c_.lpf_hz * dt);
    if (!valid_) { vx_ = vx; vy_ = vy; }
    else { vx_ += al * (vx - vx_); vy_ += al * (vy - vy_); }
    valid_ = true;
    age_s_ = 0.0f;
}

void FlowScaleCal::add(float raw_per_s, float rate)
{
    if (!std::isfinite(raw_per_s) || !std::isfinite(rate)) return;
    sxx_ += (double)raw_per_s * raw_per_s;
    sxy_ += (double)raw_per_s * rate;
    syy_ += (double)rate * rate;
    n_++;
}

float FlowScaleCal::scale() const
{
    return (n_ < 10 || sxx_ <= 0.0) ? 0.0f : (float)(sxy_ / sxx_);
}

float FlowScaleCal::r2() const
{
    if (n_ < 10 || sxx_ <= 0.0 || syy_ <= 0.0) return 0.0f;
    const double s = sxy_ / sxx_;
    const double sse = syy_ - 2 * s * sxy_ + s * s * sxx_;
    return (float)(1.0 - sse / syy_);
}

void FlowCalibrator::add(float rx, float ry, float gr_dps, float gp_dps)
{
    const float p = gp_dps * DEG, r = -gr_dps * DEG;
    xp_.add(rx, p);
    yr_.add(ry, r);
    yp_.add(ry, p);
    xr_.add(rx, r);
}

FlowCalibrator::Result FlowCalibrator::result(float min_r2) const
{
    Result a, b;
    a.scale_x = xp_.scale(); a.scale_y = yr_.scale(); a.swap = false; a.r2 = fminf(xp_.r2(), yr_.r2());
    b.scale_x = yp_.scale(); b.scale_y = xr_.scale(); b.swap = true;  b.r2 = fminf(yp_.r2(), xr_.r2());
    Result r = (b.r2 > a.r2) ? b : a;
    const float mx = fabsf(r.scale_x), my = fabsf(r.scale_y);
    r.ok = r.r2 > min_r2 && mx > 0.0f && my > 0.0f && fabsf(mx - my) < 0.2f * fmaxf(mx, my);
    return r;
}

void AccScaleLearner::add(int16_t ax, int16_t ay, int16_t az, float gx, float gy, float gz, bool fc_disarmed, float dt)
{
    if (learned_) return;
    const bool still = fabsf(gx) < c_.still_dps && fabsf(gy) < c_.still_dps && fabsf(gz) < c_.still_dps;
    if (!fc_disarmed || !still || !(dt > 0.0f) || dt > 0.5f) { restart(); return; }
    const double m = sqrt((double)ax * ax + (double)ay * ay + (double)az * az);
    s_ += m;
    ss_ += m * m;
    n_++;
    t_ += dt;
    if (t_ < c_.window_s - 1e-4f) return;
    const double mean = s_ / n_;
    const double var = ss_ / n_ - mean * mean;
    const double sd = var > 0.0 ? sqrt(var) : 0.0;
    last_mean_ = (float)mean;
    if (mean >= c_.min_lsb && mean <= c_.max_lsb && sd < c_.max_spread * mean) {
        learned_ = true;
        implausible_ = false;
        lsb_ = (float)mean;
    } else {
        implausible_ = mean < c_.min_lsb || mean > c_.max_lsb;
    }
    restart();
}
