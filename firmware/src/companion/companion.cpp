#include "companion.h"

#include <cmath>

namespace {
constexpr float DEG = 3.14159265f / 180.0f;
constexpr float LINK_TIMEOUT_S = PURSUIT_LINK_TIMEOUT_MS / 1000.0f;

float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

bool on_ground(CompanionMode m) { return m == COMP_IDLE || m == COMP_GROUNDED || m == COMP_HANDBACK; }

bool thrust_mode(CompanionMode m)
{
    return m == COMP_FOLLOW || m == COMP_HOLD || m == COMP_DESCEND || m == COMP_TAKEOFF || m == COMP_BLIND_LAND;
}

/* The modes that fly the altitude hold on the height. */
bool hold_mode(CompanionMode m) { return m == COMP_FOLLOW || m == COMP_HOLD || m == COMP_DESCEND; }
}

uint8_t companion_telem_state(uint8_t mode)
{
    switch (mode) {
    case COMP_IDLE:       return PURSUIT_STATE_IDLE;
    case COMP_FOLLOW:     return PURSUIT_STATE_FLYING;
    case COMP_HOLD:       return PURSUIT_STATE_FAILSAFE;
    case COMP_DESCEND:    return PURSUIT_STATE_LANDING;
    case COMP_GROUNDED:   return PURSUIT_STATE_IDLE;
    case COMP_HANDBACK:   return PURSUIT_STATE_HANDBACK;
    case COMP_TAKEOFF:    return PURSUIT_STATE_ARMED;
    case COMP_BLIND_LAND: return PURSUIT_STATE_LANDING;
    default:              return PURSUIT_STATE_BOOT;
    }
}

uint16_t companion_throttle_us(float thr)
{
    if (!(thr > 0.0f)) return 1000;
    return (uint16_t)lroundf(1050.0f + 950.0f * clampf(thr, 0.0f, 1.0f));
}

uint16_t companion_stick_us(float value, float full)
{
    const float f = (full > 0.0f && std::isfinite(value)) ? value / full : 0.0f;
    return (uint16_t)lroundf(1500.0f + 500.0f * clampf(f, -1.0f, 1.0f));
}

Companion::Companion(const CompanionConfig &cfg) : c_(cfg), kf_(cfg.kf), flow_(cfg.flow), vb_(cfg.shield)
{
    ah_ = default_alt_hold_config();
    ah_.min_throttle = 0.15f;            /* in the air, never below this */
    ah_.max_throttle = cfg.max_throttle;
    alt_.configure(ah_);
    hold_cap_ = cfg.max_throttle;
    alt_.seed_hover(cfg.hover_seed);
    alt_.arm(0.0f);
    takeoff_max_ = fminf(cfg.hover_seed + cfg.takeoff_over_hover, cfg.max_throttle);
    flown_thr_ = cfg.hover_seed;
    if (cfg.boot_latched) mode_ = COMP_HANDBACK;   /* silent until the pilot's ARM edge launches it from the floor */
}

void Companion::set_hover_seed(float seed, bool measured)
{
    if (!(seed > 0.0f) || !std::isfinite(seed)) return;
    c_.hover_seed = seed;
    c_.hover_seed_measured = measured;
    alt_.seed_hover(seed);
    takeoff_max_ = fminf(seed + c_.takeoff_over_hover, c_.max_throttle);
    flown_thr_ = seed;
}

// Added 2026-11-18; the ARM-edge rule 2026-11-22
void Companion::on_source_switch()
{
    switch_pending_ = true;                    /* an ARM edge on this pass belongs to neither source */
    last_.light = PURSUIT_LIGHT_NONE;
    last_.light_r = last_.light_g = last_.light_b = 0;
    last_.flags = (uint8_t)(last_.flags & ~PURSUIT_FLAG_LOCKED);
}

void Companion::sticks(float roll_deg, float pitch_deg, float yaw_dps, float thr, uint16_t *ch) const
{
    /* AETR. Betaflight: roll stick right = right wing down, pitch stick
     * forward = nose down, yaw stick right = clockwise from above. The link
     * protocol uses the same three signs, so no axis is inverted here.
     * Angle = angle_limit x stick holds only with LINEAR rates: Betaflight's angle mode takes the angle target from
     * the acro rate curve (pid.c pidLevel: angle_limit x setpoint / max rate), so the CLI file sets rc_rate = srate
     * and expo 0 on roll and pitch (host test test_betaflight_cli_makes_the_stick_map_linear). */
    ch[0] = companion_stick_us(roll_deg, c_.angle_limit_deg);
    ch[1] = companion_stick_us(pitch_deg, c_.angle_limit_deg);
    ch[2] = companion_throttle_us(thr);
    ch[3] = companion_stick_us(yaw_dps, c_.yaw_rate_full_dps);
}

void Companion::set_hold_cap(float cap)
{
    cap = clampf(cap, ah_.min_throttle, c_.max_throttle);
    if (fabsf(cap - hold_cap_) < 1e-4f) return;
    hold_cap_ = cap;
    AltHoldConfig a = ah_;
    a.max_throttle = cap;                /* the hold's own anti-windup sees the cap (FW-07) */
    alt_.configure(a);
}

float Companion::hold_throttle(float target_m, float h, bool hv, float dt)
{
    const float t = alt_.update(target_m, h, hv, alt_.hover_effective(), dt);
    if (handover_new_) {                  /* the hand-over step: exactly the ramp's throttle, then the surplus bleeds */
        handover_ff_ = ramp_thr_ - t;
        handover_new_ = false;
    }
    const float out = clampf(t + handover_ff_, ah_.min_throttle, hold_cap_);   /* the in-air minimum holds with it */
    if (hv && dt > 0.0f && probe_s_ <= 0.0f) flown_thr_ += (1.0f - expf(-dt / c_.flown_avg_tau_s)) * (out - flown_thr_);
    /* What becomes of the surplus (CompanionConfig::handover_bleed_per_s):
     *  - above the hold's (slewing) setpoint and still climbing, it is acceleration the aircraft no longer needs:
     *    it bleeds out;
     *  - below the setpoint it stays: with hover_seed too low it is hover the aircraft needs, and taking it away near
     *    the floor sank a take-off back into the blind band;
     *  - once the aircraft has settled at its target, what is left is hover it needs: it moves into the integrator
     *    (the flown average, as at a re-seat), where the altitude hold keeps and learns it. */
    if (handover_ff_ != 0.0f) {
        const float climb = alt_.climb_rate();
        if (h > alt_.setpoint() && climb > 0.0f) {
            const float bleed = c_.handover_bleed_per_s * dt;
            if (handover_ff_ > bleed) handover_ff_ -= bleed;
            else if (handover_ff_ < -bleed) handover_ff_ += bleed;
            else handover_ff_ = 0.0f;
        } else if (fabsf(h - alt_.setpoint()) < c_.handover_settled_m && fabsf(target_m - alt_.setpoint()) < 1e-3f &&
                   fabsf(climb) < c_.handover_settled_ms) {
            alt_.seed_integral(flown_thr_ - alt_.hover_effective());
            handover_ff_ = 0.0f;
        }
    }
    return out;
}

/* A height above the take-off floor (0 to the ceiling) as a range target. Over a surface that came under the aircraft
 * the range is shorter by the floor offset; the ceiling stays a height above the take-off floor (SAF-R07). While a
 * re-seat is unconfirmed the target is a small descent below where it was (the probe). */
float Companion::hold_target(float sp_true) const
{
    float t = sp_true + floor_off_;
    if (probe_s_ > 0.0f) return probe_target(t);
    if (floor_off_ < -1e-3f) t = fmaxf(t, c_.reseat_min_clear_m);
    return fminf(t, c_.alt_ceiling_m + floor_off_);
}

uint8_t Companion::interlock_reason(const CompanionInput &in) const
{
    if (!in.fc_alive) return PURSUIT_REASON_FC_SILENT;
    if (!in.fc_override_known) return PURSUIT_REASON_OVERRIDE_UNKNOWN;
    if (!in.fc_profile_ok) return PURSUIT_REASON_PROFILE;
    if (!in.acc_learned) return PURSUIT_REASON_ACC_NOT_LEARNED;
    const SectorView &f = in.tof.front, &r = in.tof.rear;
    if (c_.front_tof_required && f.state != SECTOR_STREAMING) return PURSUIT_REASON_TOF_BLIND;
    if (r.state == SECTOR_BLIND) return PURSUIT_REASON_TOF_BLIND;
    /* Each sensor must see a dark target far enough to stop in its direction. Front: max(1.5 m keep-out, 1.44 m stop
     * from 1.5 m/s) = 1.5 m (calc). guard_m is the shortest guaranteed range over the zones (tof.h): in 4x4 at 30 Hz
     * 1.8 m (a corner zone) in the dark and 0.85 m at 5 klx, so it passes in the dark and holds arming in bright light;
     * in 8x8 at 15 Hz it would be 0.6 m even in the dark and never pass (DECISIONS_2026-11-22.md section 4 item 2). */
    const float front_need = fmaxf(c_.shield.keepout_m, shield_stop_distance(c_.shield, c_.shield.design_speed_ms));
    if (f.state == SECTOR_STREAMING && f.guard_m < front_need) return PURSUIT_REASON_TOF_RANGE_SHORT;
    if (r.state == SECTOR_STREAMING && r.guard_m < shield_stop_distance(c_.shield, c_.shield.backoff_speed_ms))
        return PURSUIT_REASON_TOF_RANGE_SHORT;
    if (!in.range_frames_ok || !in.flow_streaming) return PURSUIT_REASON_NO_HEIGHT;
    if (!(vbat_disarmed_age_ < c_.vbat_stale_s) || vbat_disarmed_ < c_.takeoff_min_vbat_v) return PURSUIT_REASON_BATTERY_LAND;
    if (!c_.hover_seed_measured) return PURSUIT_REASON_LATCHED;
    return PURSUIT_REASON_NONE;
}

CompanionOutput Companion::step(const CompanionInput &in, float dt_s)
{
    CompanionOutput out{};
    refused_ = false;

    /* ---- what Betaflight is known to be doing ---- */
    const bool known_armed = in.fc_armed;
    const bool known_disarmed = in.fc_disarmed && !in.fc_armed;
    const bool in_ctl = in.fc_armed && in.fc_override_on && in.fc_alive;   /* armed, MSP OVERRIDE on, answering */
    /* The pilot's ARM edge: disarmed on the previous pass, armed on this one, both from fresh STATUS replies. */
    const bool arm_edge = known_armed && fc_was_disarmed_;
    const bool switched = switch_pending_;      /* the command source changed this pass (on_source_switch) */
    fc_was_disarmed_ = known_disarmed;
    switch_pending_ = false;
    if (known_disarmed) ground_disarm_ = false;   /* done, or the pilot disarmed */

    /* ---- battery reading (FW-07) ---- */
    const bool vok = in.vbat_age_s < c_.vbat_stale_s && in.vbat >= c_.vbat_min_plausible_v &&
                     in.vbat <= c_.vbat_max_plausible_v;
    if (known_disarmed && vok) {
        vbat_disarmed_ = in.vbat;
        vbat_disarmed_age_ = 0.0f;
    } else {
        vbat_disarmed_age_ += dt_s;
    }

    /* ---- height: the range is along the body axis; only a near-level body turns it into a height ---- */
    const float lim = c_.max_tilt_for_range_deg;
    const bool tilt_ok = in.att_valid && fabsf(in.roll_deg) < lim && fabsf(in.pitch_deg) < lim;
    const bool stuck = in.range_same_n >= c_.range_stuck_n;          /* V-01: a frozen reading is not a height */
    const bool range_ok = !range_untrusted_ && in.range_valid && !stuck && tilt_ok && std::isfinite(in.range_m) &&
                          in.range_m >= 0.0f && in.range_m <= c_.tof_max_m;
    const float h_raw = range_ok ? in.range_m * cosf(in.roll_deg * DEG) * cosf(in.pitch_deg * DEG) : 0.0f;
    /* Height filter: runs only on a fresh IMU with a learned scale, and takes a range sample only when it is new. A
     * rejected spike leaves the predicted height in use; a long range gap (take-off, blind landing) restarts it from
     * the next good reading; a run of rejections (lost the floor) flies on the raw range until they stop. */
    float h = h_raw;
    float h_sig = c_.kf.range_sigma;             /* the raw range's noise unless the filter's height is used */
    float vz = alt_.climb_rate();
    bool h_jump = false;                         /* the height source re-seated or switched this step */
    bool ride = false;                           /* flying on the filter's prediction through a missing sample */
    since_range_s_ += dt_s;
    if (in.imu_valid && in.att_valid) {          /* the vertical acceleration needs the attitude too */
        kf_.predict(accel_up_ms2(in.acc_z_g, in.roll_deg, in.pitch_deg), dt_s);
        if (range_ok) {
            if (range_gap_s_ > c_.kf_reseed_after_s || !kf_live_) {
                kf_.reset(h_raw);
                kf_live_ = true;
                kf_rej_ = 0.0f;
                kf_raw_ = false;
                since_range_s_ = 0.0f;
            } else if (in.range_new) {
                /* EC-01: the sample is age old, plus half the sensor's budget: move it to now on the filter's vz */
                const float age = (in.range_age_s > 0.0f ? in.range_age_s : 0.0f) + c_.range_age_extra_s;
                const bool used = kf_.update(h_raw + kf_.vz() * age);
                if (kf_.reseated() && !kf_raw_) h_jump = true;     /* a new surface: a step in height, not motion */
                const float a = 1.0f - expf(-since_range_s_ / 1.0f);
                kf_rej_ += a * ((used ? 0.0f : 1.0f) - kf_rej_);
                since_range_s_ = 0.0f;
                if (!kf_raw_ && kf_rej_ > c_.kf_reject_max) {
                    kf_raw_ = true;
                    kf_.reset(h_raw);           /* start again from the floor it can see */
                    h_jump = true;
                } else if (kf_raw_ && kf_rej_ < 0.5f * c_.kf_reject_max) {
                    kf_raw_ = false;
                    h_jump = true;
                }
            }
            if (!kf_raw_) {
                h = kf_.h();
                h_sig = kf_.h_sigma();
                vz = kf_.vz();
            }
        } else if (kf_live_ && !kf_raw_ && !stuck && !range_untrusted_ && tilt_ok &&
                   range_gap_s_ < c_.range_ride_through_s) {
            /* EC-05: a no-reading or quality-0 frame is no new sample: ride the prediction for up to 150 ms */
            h = kf_.h();
            h_sig = kf_.h_sigma();
            vz = kf_.vz();
            ride = true;
        }
    } else {
        kf_live_ = false;                   /* predictions stopped: the filter's height is stale, re-seed on return */
    }
    range_gap_s_ = range_ok ? 0.0f : range_gap_s_ + dt_s;
    bool hv = range_ok || ride;

    /* ---- V-01: a re-seat that shortens the range in flight commands no climb until the range follows a probe ---- */
    const CompanionMode prev = mode_;
    if (h_jump && range_ok && hold_mode(prev)) {
        const float step = h - h_prev_;
        floor_off_ = clampf(floor_off_ + step, -c_.alt_ceiling_m, 0.0f);   /* keep the height above the take-off floor */
        hold_m_ += step;
        if (manual_hold_m_ >= 0.0f) manual_hold_m_ += step;
        /* The height re-seated on a new surface (a table edge) or switched between the filter and the raw range. To
         * the hold's rate estimate that step was a climb of metres per second and the throttle hit its limits (SIL
         * finding D-08). Restart the hold at the new height, its integrator on what it has been flying on. */
        alt_.arm(h);
        alt_.seed_integral(flown_thr_ - alt_.hover_effective());
        handover_ff_ = 0.0f;                /* the flown average already contains it */
        handover_new_ = false;
        if (step <= -c_.reseat_min_step_m) {
            if (probe_s_ <= 0.0f) probe_s_ = c_.reseat_probe_s;   /* a second step inside the window keeps its deadline */
            probe_base_ = h;
            probe_n_ = 0;
        } else if (floor_off_ > -1e-3f) {
            probe_s_ = 0.0f;                /* back over the take-off floor: nothing left to confirm */
        }
    }
    if (probe_s_ > 0.0f) {
        if (range_ok && in.range_new) {
            probe_ring_[probe_n_ % 4] = h_raw;
            probe_n_++;
        }
        bool followed = false;
        if (probe_n_ >= 4) {
            const float mean = 0.25f * (probe_ring_[0] + probe_ring_[1] + probe_ring_[2] + probe_ring_[3]);
            followed = mean <= probe_base_ - c_.reseat_confirm_m;
        }
        if (followed) {
            probe_s_ = 0.0f;                /* a real surface: it moved with the aircraft */
        } else {
            probe_s_ -= dt_s;
            if (probe_s_ <= 0.0f) {
                probe_s_ = 0.0f;
                range_untrusted_ = true;    /* valid but wrong: the range is lost for this flight */
                hv = false;
            }
        }
    }
    if (!hold_mode(prev) && prev != COMP_TAKEOFF && prev != COMP_BLIND_LAND) probe_s_ = 0.0f;
    out.height_m = h;
    out.height_sigma_m = h_sig;
    out.height_raw = kf_raw_;

    flow_.tick(dt_s);                     /* a sensor that stops sending stops being a velocity */
    if (in.flow_new)
        flow_.update(in.flow_x, in.flow_y, in.flow_quality, in.gyro_roll_dps, in.gyro_pitch_dps, hv ? h : -1.0f, in.flow_dt_s,
                     in.gyro_yaw_dps);
    if (!hv) flow_.invalidate();          /* no height, no velocity: the flow scale needs h */
    if (on_ground(prev) || (prev == COMP_TAKEOFF && ramp_t_ <= 0.0f)) vb_.reset();   /* standing on the floor */
    else vb_.update(flow_.valid(), flow_.vx(), flow_.vy(), in.att_valid, in.roll_deg, in.pitch_deg, dt_s);

    const bool level = in.att_valid && fabsf(in.roll_deg) < c_.takeoff_max_tilt_deg &&
                       fabsf(in.pitch_deg) < c_.takeoff_max_tilt_deg;
    /* Blind, or a range that reads under the hand-over height: the ramp takes off, not the altitude hold. */
    const bool low = !hv || h < c_.takeoff_valid_m;
    const bool on_floor = low && last_valid_h_ < c_.floor_max_h_m;

    /* ---- the command ---- */
    if (in.new_cmd) {
        last_ = in.cmd;
        if (!in.cmd_has_frame) last_.flags = (uint8_t)(last_.flags & 0x0Fu);   /* gestures only from the camera */
        have_cmd_ = true;
        age_s_ = 0.0f;
        if (!in.cmd_has_frame || !cmd_has_frame_ || in.cmd_frame != last_frame_) frame_same_s_ = 0.0f;
        else frame_same_s_ += dt_s;
        cmd_has_frame_ = in.cmd_has_frame;
        frame_age0_s_ = in.cmd_frame_age_ms * 0.001f;
        last_frame_ = in.cmd_frame;
    } else {
        age_s_ += dt_s;
        frame_same_s_ += dt_s;
    }
    const bool link_ok = have_cmd_ && age_s_ < LINK_TIMEOUT_S;
    const bool armed = link_ok && (last_.flags & PURSUIT_FLAG_ARMED);
    const bool alt_cmd = (last_.flags & PURSUIT_FLAG_ALT_HOLD) != 0;     /* after last_ takes this step's command */
    /* FRONTIER 2.5 item 4: a camera frame over 150 ms old, or a frame counter that has stopped, is a HOLD */
    frame_stale_ = cmd_has_frame_ && (frame_age0_s_ + age_s_ > c_.frame_age_max_s || frame_same_s_ > c_.frame_age_max_s);
    const bool req_land = link_ok && armed && cmd_has_frame_ && (last_.flags & PURSUIT_FLAG_REQ_LAND);
    const bool req_hold = link_ok && armed && cmd_has_frame_ && (last_.flags & PURSUIT_FLAG_REQ_HOLD) && !req_land;
    const bool fs = link_ok && armed && ((last_.flags & PURSUIT_FLAG_FAILSAFE) || frame_stale_);

    /* ---- pre-arm interlock (FRONTIER 2.5 item 6) ---- */
    interlock_ = interlock_reason(in);
    tof_blind_ = (c_.front_tof_required && in.tof.front.state != SECTOR_STREAMING) || in.tof.rear.state == SECTOR_BLIND;

    /* Range lost: near the floor that is the floor, so finish the landing blind. Higher up it is a sensor failure:
     * sink below hover and then ramp down blind, because the pilot's throttle stick does not centre. Only reached with
     * the flight controller in control (answering, armed, MSP OVERRIDE on); a silent one is handed back first. */
    auto lost_range = [&]() {
        land_reason_ = PURSUIT_REASON_RANGE_LOST;
        if (last_valid_h_ >= c_.blind_below_m) sink_next_ = true;
        return COMP_BLIND_LAND;
    };

    if (on_ground(prev)) {
        /* On the ground the only way up is the pilot's ARM edge (UX-01, FW-04). */
        mode_ = prev;
        /* Streaming on the ground only while that is safe: Betaflight known disarmed, or armed in the companion's hands
         * (a cut keeps the throttle low until the ARM cycle, falling or not: never the pilot's loose stick). Armed with
         * override off (the pilot flying), or not known: silent, so a later override flip never meets a zero-throttle
         * stream in the air. */
        if (prev != COMP_HANDBACK && !(known_disarmed || in_ctl)) {
            mode_ = COMP_HANDBACK;
            ground_disarm_ = false;          /* the pilot's aircraft now */
        }
        if (arm_edge && in.fc_override_on && in.fc_alive) {
            uint8_t why = interlock_;
            if (!why && (!link_ok || switched)) why = PURSUIT_REASON_NO_COMMAND;   /* a source that took over this pass */
            if (!why && !armed) why = PURSUIT_REASON_RELEASED;
            if (!why && frame_stale_) why = PURSUIT_REASON_FRAME_STALE;
            if (!why && fs) why = PURSUIT_REASON_VISION_FAILSAFE;
            if (!why && req_land) why = PURSUIT_REASON_LAND_REQUESTED;
            if (!why && req_hold) why = PURSUIT_REASON_HOLD_REQUESTED;
            if (!why && !alt_cmd) why = PURSUIT_REASON_LATCHED;          /* raw throttle never takes off */
            if (!why && !level) why = PURSUIT_REASON_NOT_LEVEL;
            if (!why && !on_floor) why = PURSUIT_REASON_LATCHED;          /* only from the floor */
            if (!why && in.tof.front.state == SECTOR_STREAMING && in.tof.front.d_m < c_.shield.backoff_m)
                why = PURSUIT_REASON_KEEPOUT;
            if (!why && c_.takeoff_onboard_only && in.cmd_source != 2u) why = PURSUIT_REASON_NO_COMMAND;
            if (!why) {
                mode_ = COMP_TAKEOFF;
            } else {
                refused_ = true;
                refusal_ = why;
                if (on_floor) {
                    mode_ = COMP_IDLE;               /* armed on the floor and not flying: throttle low ... */
                    ground_disarm_ = true;           /* ... and the props stop; the pilot cycles ARM to try again */
                }
            }
        }
    } else {
        if (!fs) failsafe_s_ = 0.0f;
        if (prev == COMP_BLIND_LAND) {
            /* The last centimetres always finish on the floor. A range that returns during the sink after a high
             * range loss resumes a committed landing on the altitude hold instead. */
            if (sink_s_ > 0.0f && hv && h >= c_.blind_below_m) {
                mode_ = COMP_DESCEND;
                committed_land_ = true;
                alt_.arm(h);
                sink_s_ = 0.0f;
            } else {
                mode_ = COMP_BLIND_LAND;
            }
        } else if (prev == COMP_TAKEOFF && (!link_ok || !armed)) {
            mode_ = COMP_BLIND_LAND;        /* abort a take-off: ramp down from wherever the ramp got to */
            land_reason_ = PURSUIT_REASON_TAKEOFF_ABORTED;
        } else if (committed_land_) {
            /* A link-loss landing runs to the floor even if packets return:
             * a link that failed for seconds is not trusted to resume a climb. */
            mode_ = COMP_DESCEND;
        } else if (!link_ok) {
            const bool was_lost = prev == COMP_HOLD;
            if (!was_lost) {
                lost_s_ = 0.0f;
                hold_m_ = hv ? h : 0.0f;   /* hold where it was, not where it was told */
            }
            if (prev == COMP_DESCEND) {
                /* The operator's landing was under way: finish it. A HOLD here would fly to hold_m_, which may be a
                 * height captured by an earlier HOLD above the aircraft, and climb back up to it. */
                mode_ = COMP_DESCEND;
                committed_land_ = true;
                land_reason_ = PURSUIT_REASON_LINK_LOST;
            } else {
                switch (link_loss_policy(lost_s_, hv, h)) {
                case LL_HOLD:     mode_ = COMP_HOLD; break;
                case LL_DESCEND:
                    mode_ = COMP_DESCEND;
                    committed_land_ = true;
                    land_reason_ = PURSUIT_REASON_LINK_LOST;
                    break;
                /* FW-01 / SAF-R01: no height during a link-loss HOLD. While Betaflight answers it is the range-loss
                 * landing, never the pilot's loose throttle stick; a silent flight controller is handed back below. */
                case LL_HANDBACK: mode_ = in_ctl ? lost_range() : COMP_HANDBACK; break;
                }
            }
            lost_s_ += dt_s;
        } else if (!armed) {
            /* The source released arm: a controlled landing, never a cut. */
            mode_ = COMP_DESCEND;
            lost_s_ = 0.0f;
        } else if (req_land) {
            mode_ = COMP_DESCEND;          /* a LAND gesture: a committed landing, then the props stop (perch) */
            committed_land_ = true;
            land_reason_ = PURSUIT_REASON_LAND_REQUESTED;
            lost_s_ = 0.0f;
        } else if (fs) {
            lost_s_ = 0.0f;
            if (prev != COMP_HOLD) hold_m_ = hv ? h : 0.0f;
            mode_ = COMP_HOLD;
            /* HOLD is not forever: land after failsafe_land_s, or sooner when flow cannot hold
             * position and the aircraft is drifting. */
            failsafe_s_ += dt_s;
            const float limit = flow_.valid() ? c_.failsafe_land_s : c_.failsafe_land_noflow_s;
            if (failsafe_s_ >= limit) {
                mode_ = COMP_DESCEND;
                committed_land_ = true;
                land_reason_ = frame_stale_ ? PURSUIT_REASON_FRAME_STALE : PURSUIT_REASON_VISION_FAILSAFE;
            }
        } else if (req_hold) {
            lost_s_ = 0.0f;
            if (prev != COMP_HOLD) hold_m_ = hv ? h : 0.0f;
            mode_ = COMP_HOLD;             /* a HOLD gesture: hover where it is, no landing timer */
        } else if (prev == COMP_TAKEOFF && !low && ramp_t_ > 0.0f && ramp_thr_ < ah_.min_throttle) {
            mode_ = COMP_BLIND_LAND;        /* up before the ramp could lift it: a hand, not a take-off */
            land_reason_ = PURSUIT_REASON_TAKEOFF_ABORTED;
        } else if (prev == COMP_TAKEOFF && (low || ramp_t_ <= 0.0f)) {
            mode_ = COMP_TAKEOFF;
            lost_s_ = 0.0f;
        } else {
            mode_ = COMP_FOLLOW;
            lost_s_ = 0.0f;
        }
    }
    if (mode_ == COMP_TAKEOFF && prev != COMP_TAKEOFF) {
        ramp_thr_ = 0.0f;
        t_mode_ = 0.0f;
        ramp_t_ = 0.0f;
        floor_off_ = 0.0f;
        land_reason_ = PURSUIT_REASON_NONE;
        committed_land_ = false;
        cap_latched_ = false;
        tip_n_ = 0;
        tip_s_ = 0.0f;
    }

    if (mode_ != prev && (mode_ == COMP_FOLLOW || mode_ == COMP_HOLD) &&
        (prev == COMP_IDLE || prev == COMP_GROUNDED || prev == COMP_HANDBACK || prev == COMP_TAKEOFF)) {
        alt_.arm(h);
        handover_ff_ = 0.0f;
        handover_new_ = false;
        floor_off_ = 0.0f;
        probe_s_ = 0.0f;
        float i0 = 0.0f;
        if (prev == COMP_TAKEOFF) {
            /* From the take-off ramp (CompanionConfig::handover_bleed_per_s): a hand-over before the ramp reached its
             * cap says hover_seed is high by at least the difference, so that much goes into the integrator; the rest
             * of the ramp's throttle is a feed-forward that bleeds out, so the hand-over has no throttle step. */
            i0 = fmaxf(fminf(0.0f, ramp_thr_ - takeoff_max_), -default_alt_hold_config().i_limit);
            alt_.seed_integral(i0);
            handover_new_ = true;
        }
        flown_thr_ = alt_.hover_effective() + i0;
    }
    if (hv) last_valid_h_ = h;
    if (mode_ == COMP_HOLD && prev != COMP_HOLD) { px_ = 0.0f; py_ = 0.0f; }

    /* ---- upsets (FW-02, CB-03) ---- */
    const float tilt = in.att_valid ? fmaxf(fabsf(in.roll_deg), fabsf(in.pitch_deg)) : 0.0f;
    if (mode_ == COMP_TAKEOFF || (on_ground(mode_) && mode_ != COMP_HANDBACK && known_armed)) {
        tip_n_ = (in.att_valid && tilt > c_.tip_floor_deg) ? (uint8_t)(tip_n_ < 255 ? tip_n_ + 1 : 255) : 0;
        if (tip_n_ >= 2) {
            mode_ = COMP_GROUNDED;           /* tipped over on the floor: stop the props */
            land_reason_ = PURSUIT_REASON_TIPOVER;
            ground_disarm_ = true;
        }
    } else if (mode_ == COMP_FOLLOW || mode_ == COMP_HOLD || mode_ == COMP_DESCEND || mode_ == COMP_BLIND_LAND) {
        tip_n_ = 0;
        const bool inverted = in.att_valid && fabsf(in.roll_deg) > c_.tip_inverted_deg;
        tip_s_ = (in.att_valid && tilt > c_.tip_air_deg) ? tip_s_ + dt_s : 0.0f;
        if (inverted || tip_s_ >= c_.tip_air_s) {
            mode_ = COMP_GROUNDED;           /* a cut: throttle low; disarm once it is at rest on the floor */
            land_reason_ = PURSUIT_REASON_TIPOVER;
            ground_disarm_ = true;
        } else if (in.imu_valid && (mode_ == COMP_FOLLOW || mode_ == COMP_HOLD) && !committed_land_) {
            const float a = sqrtf(in.acc_x_g * in.acc_x_g + in.acc_y_g * in.acc_y_g + in.acc_z_g * in.acc_z_g);
            const float rate = fmaxf(fmaxf(fabsf(in.gyro_roll_dps), fabsf(in.gyro_pitch_dps)), fabsf(in.gyro_yaw_dps));
            if (fabsf(a - 1.0f) > c_.contact_g || rate > c_.contact_rate_dps) {
                mode_ = COMP_DESCEND;        /* a guard strike: land where it is */
                committed_land_ = true;
                land_reason_ = PURSUIT_REASON_CONTACT;
            }
        }
    }

    /* ---- battery: a sustained low reading caps the throttle (latched until the ground); a lower one lands ---- */
    const bool flying = thrust_mode(mode_) && mode_ != COMP_TAKEOFF;
    vlow_s_ = (vok && in.vbat < c_.vbat_cap_v) ? vlow_s_ + dt_s : 0.0f;
    vcrit_s_ = (vok && in.vbat < c_.vbat_land_v) ? vcrit_s_ + dt_s : 0.0f;
    if (vlow_s_ >= c_.vbat_hold_s && flying) cap_latched_ = true;
    vfault_s_ = (!vok && flying) ? vfault_s_ + dt_s : 0.0f;
    batt_fault_ = vfault_s_ > 0.5f;
    if (mode_ == COMP_FOLLOW || mode_ == COMP_HOLD) {
        if (vcrit_s_ >= c_.vbat_hold_s || vfault_s_ >= c_.vbat_fault_land_s ||
            (in.mah_drawn >= c_.mah_land && std::isfinite(in.mah_drawn))) {
            mode_ = COMP_DESCEND;
            committed_land_ = true;
            land_reason_ = PURSUIT_REASON_BATTERY_LAND;
        } else if (!in.fc_profile_ok) {
            mode_ = COMP_DESCEND;            /* FC-04: the limits it flies on are not the ones checked */
            committed_land_ = true;
            land_reason_ = PURSUIT_REASON_PROFILE;
        }
    }
    if (mode_ != COMP_FOLLOW || alt_cmd) manual_hold_m_ = -1.0f;

    /* Not in control: nothing that makes thrust runs, and the altitude hold never integrates. */
    if (thrust_mode(mode_) && !in_ctl) mode_ = COMP_HANDBACK;

    /* The hold's ceiling this pass: the battery cap. */
    float cap = c_.max_throttle;
    if (cap_latched_) cap = fminf(cap, alt_.hover_effective() + 0.15f);
    set_hold_cap(cap);

    float thr = 0.0f;
    float roll = 0.0f, pitch = 0.0f, yaw = 0.0f;
    const float ceiling = fminf(c_.tof_max_m, c_.alt_ceiling_m);
    switch (mode_) {
    case COMP_IDLE:
    case COMP_GROUNDED:
        break;
    case COMP_FOLLOW: {
        roll = clampf(last_.roll, -c_.max_cmd_angle_deg, c_.max_cmd_angle_deg);
        pitch = clampf(last_.pitch, -c_.max_cmd_angle_deg, c_.max_cmd_angle_deg);
        yaw = clampf(last_.yaw_rate, -c_.max_cmd_yaw_dps, c_.max_cmd_yaw_dps);
        /* EC-02 a: a vision follow (a lock, not the pilot's claim) leans against its own sideways slide */
        const bool vision = (last_.flags & PURSUIT_FLAG_LOCKED) && last_.light != PURSUIT_LIGHT_PILOT;
        if (vision && flow_.valid()) {
            const float imax = c_.follow_vy_ki_deg_per_m > 0.0f ? c_.follow_vy_i_max_deg / c_.follow_vy_ki_deg_per_m : 0.0f;
            vy_int_ = clampf(vy_int_ + flow_.vy() * dt_s, -imax, imax);
            roll = clampf(roll - c_.hold_kp_deg_per_ms * flow_.vy() - c_.follow_vy_ki_deg_per_m * vy_int_,
                          -c_.max_cmd_angle_deg, c_.max_cmd_angle_deg);
        } else {
            vy_int_ = 0.0f;
        }
        if (last_.flags & PURSUIT_FLAG_ALT_HOLD) {
            if (!hv) { mode_ = lost_range(); break; }
            thr = hold_throttle(hold_target(pursuit_clamp_alt_setpoint(last_.alt_sp, false, ceiling, ceiling)), h, hv, dt_s);
        } else if (c_.bench_throttle) {
            thr = clampf(last_.alt_sp, 0.0f, c_.max_throttle);   /* tethered bench only */
        } else {                            /* raw throttle refused in flight: hold the height it had */
            if (!hv) { mode_ = lost_range(); break; }
            if (manual_hold_m_ < 0.0f) manual_hold_m_ = h;
            thr = hold_throttle(probe_s_ > 0.0f ? probe_target(manual_hold_m_) : manual_hold_m_, h, hv, dt_s);
        }
        break;
    }
    case COMP_HOLD:
        if (!hv) { mode_ = lost_range(); break; }
        thr = hold_throttle(probe_s_ > 0.0f ? probe_target(hold_m_) : fminf(hold_m_, c_.alt_ceiling_m + floor_off_),
                            h, hv, dt_s);
        if (flow_.valid()) {               /* lean against the drift and the distance drifted: +pitch nose down, +roll right */
            px_ += flow_.vx() * dt_s;
            py_ += flow_.vy() * dt_s;
            pitch = clampf(-c_.hold_kp_deg_per_m * px_ - c_.hold_kp_deg_per_ms * flow_.vx(), -c_.hold_max_deg, c_.hold_max_deg);
            roll = clampf(-c_.hold_kp_deg_per_m * py_ - c_.hold_kp_deg_per_ms * flow_.vy(), -c_.hold_max_deg, c_.hold_max_deg);
        } else {
            px_ = py_ = 0.0f;              /* a position without flow is a guess: start again when it returns */
        }
        break;
    case COMP_DESCEND:
        if (!hv) { mode_ = lost_range(); break; }
        thr = hold_throttle(0.0f, h, hv, dt_s);
        low_s_ = (h < c_.land_height_m) ? low_s_ + dt_s : 0.0f;
        /* Ground contact (EC-04): the setpoint has reached the floor and the height has not moved, low down. The
         * range on the floor may never read under land_height_m. */
        if (alt_.setpoint() <= c_.land_height_m && h < c_.ground_max_h) {
            if (contact_s_ <= 0.0f || fabsf(h - contact_ref_h_) > c_.ground_dh_m) {
                contact_ref_h_ = h;
                contact_s_ = 1e-6f;
            } else {
                contact_s_ += dt_s;
            }
        } else {
            contact_s_ = 0.0f;
        }
        if (low_s_ >= c_.land_dwell_s) {
            mode_ = COMP_GROUNDED;
            thr = 0.0f;
        } else if (contact_s_ >= c_.ground_dwell_s) {
            mode_ = COMP_BLIND_LAND;
        }
        break;
    case COMP_HANDBACK:
        break;
    case COMP_TAKEOFF:
        t_mode_ += dt_s;
        if (t_mode_ < c_.takeoff_delay_s || (in.wifi_on && !c_.wifi_in_flight)) {
            /* props at idle, hands clear; in the onboard build the access point goes down meanwhile */
            thr = 0.0f;
            if (!hv || h < c_.takeoff_valid_m) {
                if (t_mode_ >= c_.takeoff_delay_s + c_.takeoff_timeout_s) {
                    mode_ = COMP_BLIND_LAND;
                    land_reason_ = PURSUIT_REASON_TAKEOFF_ABORTED;
                }
            } else {
                mode_ = COMP_BLIND_LAND;    /* lifted off the floor before the ramp: not a take-off */
                land_reason_ = PURSUIT_REASON_TAKEOFF_ABORTED;
            }
            break;
        }
        ramp_t_ += dt_s;
        ramp_thr_ = fminf(ramp_thr_ + c_.takeoff_ramp_per_s * dt_s, takeoff_max_);
        thr = ramp_thr_;
        /* (a trusted height above takeoff_valid_m hands over to FOLLOW in the mode decision above) */
        if (ramp_t_ >= c_.takeoff_timeout_s) {
            mode_ = COMP_BLIND_LAND;        /* no height in time: abort */
            land_reason_ = PURSUIT_REASON_TAKEOFF_ABORTED;
        }
        break;
    case COMP_BLIND_LAND:
        break;
    }

    /* ---- the shield, on every tilt command, its own HOLD lean included ---- */
    shield_bits_ = 0;
    if (thrust_mode(mode_)) {
        ShieldIn si;
        si.view = in.tof;
        si.v = vb_.bounds();
        si.roll_deg = roll;
        si.pitch_deg = pitch;
        const ShieldOut so = shield_apply(c_.shield, si);
        roll = so.roll_deg;
        pitch = so.pitch_deg;
        shield_bits_ = so.bits;
        /* inside 1.2 m and nowhere to back to: hold now, land once land_frames front frames in a row have shown it (a
         * view with no frame counter counts each pass) */
        const SectorView &fv = in.tof.front;
        if (!so.hold_land) {
            land_frames_ = 0;
        } else if (fv.frame == 0 || fv.frame != land_frame_) {
            land_frame_ = fv.frame;
            if (land_frames_ < 255) land_frames_++;
        }
        if (so.hold_land && land_frames_ >= c_.shield.land_frames && (mode_ == COMP_FOLLOW || mode_ == COMP_HOLD)) {
            mode_ = COMP_DESCEND;
            committed_land_ = true;
            land_reason_ = PURSUIT_REASON_KEEPOUT_LAND;
        }
    } else {
        land_frames_ = 0;
    }

    if (mode_ == COMP_BLIND_LAND) {
        if (prev != COMP_BLIND_LAND) {
            if (sink_next_) {
                /* below the lower of the two hover estimates: never a climb on a hover_seed that is too high */
                ramp_thr_ = fmaxf(fminf(alt_.hover_effective(), flown_thr_) - c_.range_loss_sink_thr, 0.0f);
                sink_s_ = c_.range_loss_sink_s;
            } else {
                ramp_thr_ = (prev == COMP_TAKEOFF) ? ramp_thr_ : last_thr_;
                sink_s_ = 0.0f;
            }
            ramp_rate_ = fmaxf(ramp_thr_, 0.05f) / c_.blind_land_s;
        }
        if (sink_s_ > 0.0f) {
            sink_s_ -= dt_s;
        } else {
            ramp_thr_ = fmaxf(0.0f, ramp_thr_ - ramp_rate_ * dt_s);
        }
        thr = ramp_thr_;
        if (ramp_thr_ <= 0.0f) mode_ = COMP_GROUNDED;
    }
    sink_next_ = false;
    if (cap_latched_ && thr > 0.0f) thr = fminf(thr, alt_.hover_effective() + 0.15f);
    if (mode_ != COMP_DESCEND) { low_s_ = 0.0f; contact_s_ = 0.0f; }
    if (mode_ != COMP_FOLLOW && mode_ != COMP_HOLD && mode_ != COMP_DESCEND) { handover_ff_ = 0.0f; handover_new_ = false; }
    if (mode_ == COMP_GROUNDED && prev != COMP_GROUNDED && known_armed && in.fc_override_on) {
        ground_disarm_ = true;               /* a landing it flew: the props stop, and only an ARM cycle relaunches */
        if (land_reason_ == PURSUIT_REASON_NONE) land_reason_ = PURSUIT_REASON_GROUND_DISARM;
    }
    if (mode_ == COMP_HANDBACK) ground_disarm_ = false;   /* the pilot's aircraft: never the companion's to disarm */
    if (on_ground(mode_)) {
        committed_land_ = false;
        sink_s_ = 0.0f;
        floor_off_ = 0.0f;
        probe_s_ = 0.0f;
        range_untrusted_ = false;
        cap_latched_ = false;
        vy_int_ = 0.0f;
    }

    /* At rest on the floor (SAF-16): idle throttle, still, about 1 g. */
    const float gyro = fmaxf(fmaxf(fabsf(in.gyro_roll_dps), fabsf(in.gyro_pitch_dps)), fabsf(in.gyro_yaw_dps));
    const float amag = sqrtf(in.acc_x_g * in.acc_x_g + in.acc_y_g * in.acc_y_g + in.acc_z_g * in.acc_z_g);
    if (on_ground(mode_) && in.imu_valid && gyro < c_.rest_gyro_dps && fabsf(amag - 1.0f) < 0.2f) rest_t_ += dt_s;
    else rest_t_ = 0.0f;
    at_rest_ = rest_t_ >= c_.rest_s;
    latched_ = on_ground(mode_) && known_armed;

    /* ---- reason ---- */
    uint8_t reason = PURSUIT_REASON_NONE;
    switch (mode_) {
    case COMP_HANDBACK:
        reason = !in.fc_alive ? PURSUIT_REASON_FC_SILENT
               : !in.fc_override_on ? PURSUIT_REASON_OVERRIDE_OFF
               : !in.fc_armed ? PURSUIT_REASON_FC_DISARMED : PURSUIT_REASON_HANDBACK;
        break;
    case COMP_IDLE:
    case COMP_GROUNDED:
        if (land_reason_ != PURSUIT_REASON_NONE) reason = land_reason_;
        else if (refusal_ != PURSUIT_REASON_NONE && latched_) reason = refusal_;
        else if (interlock_ != PURSUIT_REASON_NONE) reason = interlock_;
        else if (!have_cmd_) reason = PURSUIT_REASON_NO_COMMAND;
        else if (!known_armed) reason = PURSUIT_REASON_FC_DISARMED;
        else reason = PURSUIT_REASON_LATCHED;
        break;
    case COMP_HOLD:
        reason = !link_ok ? PURSUIT_REASON_LINK_LOST
               : frame_stale_ ? PURSUIT_REASON_FRAME_STALE
               : req_hold ? PURSUIT_REASON_HOLD_REQUESTED : PURSUIT_REASON_VISION_FAILSAFE;
        break;
    case COMP_DESCEND:
        reason = committed_land_ && land_reason_ != PURSUIT_REASON_NONE ? land_reason_ : PURSUIT_REASON_RELEASED;
        break;
    case COMP_BLIND_LAND:
        reason = land_reason_;
        break;
    case COMP_FOLLOW:
        reason = (shield_bits_ & PURSUIT_SHIELD_KEEPOUT) ? PURSUIT_REASON_KEEPOUT
               : batt_cap() ? PURSUIT_REASON_BATTERY_CAP : PURSUIT_REASON_NONE;
        break;
    default:
        break;
    }
    if (mode_ == COMP_TAKEOFF) refusal_ = PURSUIT_REASON_NONE;
    if (on_ground(mode_) && known_disarmed) { land_reason_ = PURSUIT_REASON_NONE; refusal_ = PURSUIT_REASON_NONE; }
    reason_ = reason;

    /* time to a committed landing */
    out.land_in_s = -1.0f;
    if (mode_ == COMP_HOLD && !link_ok) out.land_in_s = fmaxf(link_loss_hold_s() - lost_s_, 0.0f);
    else if (mode_ == COMP_HOLD && fs)
        out.land_in_s = fmaxf((flow_.valid() ? c_.failsafe_land_s : c_.failsafe_land_noflow_s) - failsafe_s_, 0.0f);

    if (hv) h_prev_ = h;
    out.height_valid = hv;
    out.vz_ms = hv ? vz : 0.0f;
    out.flow_valid = flow_.valid();
    out.vx_ms = out.flow_valid ? flow_.vx() : 0.0f;
    out.vy_ms = out.flow_valid ? flow_.vy() : 0.0f;
    out.mode = mode_;
    out.stream = mode_ != COMP_HANDBACK;
    out.throttle = out.stream ? thr : 0.0f;
    last_thr_ = out.throttle;
    if (!out.stream) { roll = pitch = yaw = 0.0f; }
    sticks(roll, pitch, yaw, out.throttle, out.ch);
    out.reason = reason_;
    out.shield = shield_bits_;
    out.arming_hold = interlock_ != PURSUIT_REASON_NONE;
    out.ground_disarm = ground_disarm_ && known_armed && on_ground(mode_) && mode_ != COMP_HANDBACK &&
                        (last_valid_h_ < c_.floor_max_h_m || at_rest_);
    return out;
}
