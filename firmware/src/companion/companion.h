/* Companion logic: the XIAO ESP32-S3 as the safety computer of the onboard build (FRONTIER_2026-11-21.md sections 2.5
 * and 6.2, DECISIONS_2026-11-22.md).
 *
 * Betaflight on the AIO flies the aircraft in ANGLE mode. The pilot's ELRS radio owns ARM and the MSP OVERRIDE
 * switch. While MSP OVERRIDE is on, channels 1 to 4 (roll, pitch, throttle, yaw) come from this program, sent as
 * MSP_SET_RAW_RC at 50 Hz. Everything else stays on the receiver. The command source is the MaixCAM over the UART
 * (protocol version 3) or, on the bench, the laptop over Wi-Fi (version 2); source_arbiter.h picks one.
 *
 * Backstops under this code:
 *   - Betaflight (2026.6.2 checked, src/main/rx/msp.c RX_MSP_RC_FRAME_FRESH_MS):
 *     if these frames stop for 300 ms, channels 1 to 4 return to the pilot's
 *     sticks. Going silent is therefore a deliberate action here (HANDBACK),
 *     not only a failure.
 *   - The pilot's override and arm switches, which no packet can move. The companion never arms: it can only hold
 *     Betaflight's arming disabled (MSP_SET_ARMING_DISABLED, the pre-arm interlock) and, on the floor or below 0.3 m
 *     only, disarm it (SAF-16, the same command while armed).
 *
 * Take-off has one trigger: the pilot's ARM switch. A take-off starts only on the pass where Betaflight goes from
 * disarmed to armed (both seen in fresh MSP_STATUS replies) with MSP OVERRIDE already on, the aircraft on the floor and
 * level, and the source in control sending an armed altitude-hold command that is not a failsafe, not a gesture and
 * not stale. Nothing else starts one: not the laptop's keys, not a face lock clearing FAILSAFE, not a gesture, not the
 * override switch. A refused ARM never takes off later by itself; on the floor the companion disarms Betaflight again
 * and the pilot cycles ARM. After the edge the props idle for takeoff_delay_s before the ramp.
 *
 * In control: any throttle above zero needs the flight controller
 * ARMED, its MSP OVERRIDE mode ON and a reply from it within 150 ms. Losing any
 * of the three in the air latches HANDBACK; on the ground nothing spins up.
 *
 * Inputs per step: the newest valid command (already CRC- and sequence-checked), the 3901-L0X range and flow, the
 * flight controller's attitude, IMU, status and battery, and the time-of-flight view (tof.h) for the shield (shield.h).
 * Output: whether to stream, the four stick values, and the arming requests for the MSP writer.
 *
 * Free of Arduino headers: the host tests drive it directly.
 */
#ifndef PURSUIT_COMPANION_H
#define PURSUIT_COMPANION_H

#include <stdint.h>

#include "../alt_hold.h"
#include "estimator.h"
#include "pursuit_link.h"
#include "shield.h"

enum CompanionMode : uint8_t {
    COMP_IDLE = 0,      /* on the ground, streaming neutral sticks, throttle low */
    COMP_FOLLOW,        /* the source's setpoints */
    COMP_HOLD,          /* level, hold height (and position on flow) */
    COMP_DESCEND,       /* level, altitude hold flying to 0 m */
    COMP_GROUNDED,      /* landed: throttle low until the pilot cycles ARM */
    COMP_HANDBACK,      /* silent: Betaflight returns the sticks to the pilot */
    COMP_TAKEOFF,       /* from the floor: props idle, then an open-loop throttle ramp (the range is blind until a few cm up) */
    COMP_BLIND_LAND,    /* last few cm: range blind again; throttle ramps to zero, then GROUNDED.
                           Also the range lost high up: hover - 0.06 for 1.5 s, then the same ramp */
};

/* Telemetry state code for a companion mode (laptop link, version 2). HANDBACK has its own code so the laptop can tell
 * "the pilot has the sticks" from HOLD. */
uint8_t companion_telem_state(uint8_t mode);

/* What to do while the command link is lost. */
enum LinkLossAction : uint8_t { LL_HOLD, LL_DESCEND, LL_HANDBACK };

/* Decides the response to a lost command link. lost_s counts from the moment
 * the link was declared lost (PURSUIT_LINK_TIMEOUT_MS after the last valid
 * command). Defined in link_policy.cpp. */
LinkLossAction link_loss_policy(float lost_s, bool height_valid, float height_m);
/* How long the link-loss HOLD lasts before the committed landing (link_policy.cpp). */
float link_loss_hold_s();

struct CompanionConfig {
    float angle_limit_deg   = 25.0f;   /* must equal Betaflight angle_limit */
    float yaw_rate_full_dps = 200.0f;  /* yaw rate at full stick (ACTUAL rates, linear) */
    float max_cmd_angle_deg = 12.0f;   /* follow envelope (PULP-Frontnet 12 deg) */
    float max_cmd_yaw_dps   = 46.0f;   /* 0.8 rad/s */
    float hover_seed        = 0.45f;   /* DERIVED, measure in the tethered hover; stored in flash by the 'h' command */
    /* False: no take-off (FW-09). main_companion.cpp sets it from flash: true once a measured hover_seed is stored. The
     * default is for harnesses that run on the placeholder. */
    bool  hover_seed_measured = true;
    float tof_max_m         = 1.8f;    /* VL53L0X on the 3901-L0X: 2 m rated */
    /* 1.0 m, not 1.5: until range validity against true height has been logged over the real floor, keep
     * the aircraft where a range loss is survivable. Raise only with that log. Height above the take-off floor: a
     * surface that comes under the aircraft does not lift it (floor offset, below). */
    float alt_ceiling_m     = 1.0f;
    /* Below this the range reads "on the floor". MUST be above the 3901-L0X's reading when landed (measure it at
     * bring-up, docs/BUILD.md s3, and set it with margin). */
    float land_height_m     = 0.05f;
    float land_dwell_s      = 0.3f;
    /* Ground contact while descending (EC-04): setpoint at or below land_height_m, height under ground_max_h, and the
     * height within ground_dh_m of where it was for ground_dwell_s: the aircraft is on the floor even if the range
     * never reads under land_height_m. Finish blind. (A vertical-speed test sat inside the filter's own 0.14 m/s
     * noise and never fired.) */
    float ground_dh_m       = 0.03f;
    float ground_dwell_s    = 1.0f;
    float ground_max_h      = 0.20f;
    float max_throttle      = 0.85f;
    float max_tilt_for_range_deg = 30.0f;   /* beyond this the range is not a height */
    /* No legs (frame B v2): the 3901-L0X lens sits a few mm above the floor when landed, below the VL53L0X's
     * working range. Take-off and the last centimetres are flown open loop. */
    float takeoff_delay_s     = 1.0f;   /* props at idle after the ARM edge, before the ramp (est) */
    float takeoff_ramp_per_s  = 0.5f;   /* throttle per second from zero */
    float takeoff_over_hover  = 0.15f;  /* ramp ceiling = hover_seed + this, never above max_throttle */
    float takeoff_valid_m     = 0.10f;  /* first trusted height (3901-L0X rated from 8 cm): hand over to the altitude hold */
    float takeoff_timeout_s   = 3.0f;   /* no height this long into the ramp: abort, ramp down */
    float takeoff_max_tilt_deg = 15.0f; /* tipped over on the floor: never spin up */
    float takeoff_min_vbat_v  = 3.60f;  /* disarmed cell reading needed to take off (PWR-06: about 4 min of hover left) */
    /* The floor, for SAF-16: the companion may disarm Betaflight only below this (the last trusted height) or at rest
     * on the floor after a cut, and takes off only from the floor: the range blind or under takeoff_valid_m, with the
     * last trusted height under this. */
    float floor_max_h_m       = 0.30f;
    /* Onboard build (main_companion.cpp): take off only with the MaixCAM in control, and only once the access point
     * is down. The laptop bench build keeps Wi-Fi up in flight. Defaults are for harnesses. */
    bool  takeoff_onboard_only = false;
    bool  wifi_in_flight       = true;
    /* At the hand-over the ramp is up to takeoff_over_hover above hover: that surplus is what accelerates the
     * aircraft off the floor, not a hover error. It is carried across as a feed-forward that bleeds out at this rate
     * (the ramp's own rate) while the aircraft climbs above the hold's slewing setpoint, so the hand-over has no
     * throttle step; below the setpoint it stays, and what is left once the aircraft has settled at its target is
     * hover it needs (hover_seed too low): it moves into the integrator. Only
     * the part that shows hover_seed is too high (a hand-over before the ramp reached its cap) goes into the
     * integrator. Seeding the integrator with the whole surplus held the aircraft 0.3 m above its setpoint for
     * seconds (SIL finding D-01). */
    float handover_bleed_per_s = 0.5f;
    float handover_settled_m   = 0.10f;   /* settled at the target: within this of it (the PER-07 band) ... */
    float handover_settled_ms  = 0.15f;   /* ... and climbing or sinking slower than this */
    /* Average of the throttle the height hold has actually been flying on (time constant, s). The range-loss sink
     * and a height re-seat start from it. */
    float flown_avg_tau_s     = 1.0f;
    float blind_below_m       = 0.10f;  /* range lost below this last height = the floor is close */
    float blind_land_s        = 0.8f;   /* ramp from the last throttle to zero */
    /* Range lost higher up with the flight controller still answering: sink at hover minus this for
     * range_loss_sink_s, then the blind ramp. The pilot's throttle stick does not centre, so a HANDBACK there gives
     * the aircraft whatever the stick happens to say. A range that comes back during the sink resumes a landing.
     * "Hover" here is the lower of the altitude hold's estimate and the throttle it has been flying on
     * (flown_avg_tau_s): a hover_seed that is too high, before the learner has moved it, made the sink a climb to
     * 2.4 m and a 5.7 m/s touchdown (SIL finding D-17). */
    float range_loss_sink_thr = 0.06f;
    float range_loss_sink_s   = 1.5f;
    /* Range faults (V-01). A reading repeated to the millimetre range_stuck_n times (0.5 s at 30 Hz; real noise is 2
     * to 3 cm) is a frozen sensor: range lost at once. A no-reading or quality-0 frame is no new sample, not a loss:
     * with the filter live the height rides on its prediction for range_ride_through_s (EC-05). A height re-seat in
     * flight that shortens the range (a new surface, or a strap tail or hand under the lens) commands no climb: the
     * target is re-referenced by the step (the aircraft keeps its height above the take-off floor) and goes to
     * reseat_probe_m below the re-seat height, never above it whatever the command asks; unless the mean of the last
     * four range samples follows that descent by reseat_confirm_m within reseat_probe_s, the range is lost for the
     * rest of the flight. */
    uint16_t range_stuck_n      = 15;
    float range_ride_through_s  = 0.15f;
    float range_age_extra_s     = 0.0165f;   /* half the VL53L0X budget: the sample is this much older (EC-01) */
    float reseat_min_step_m     = 0.05f;
    float reseat_probe_m        = 0.08f;
    float reseat_confirm_m      = 0.05f;
    float reseat_probe_s        = 1.0f;
    float reseat_min_clear_m    = 0.20f;     /* over a confirmed new surface, at least this above it (ceiling first) */
    /* Vision FAILSAFE (and a stale camera frame): HOLD, then a committed landing after this long; sooner without flow
     * (no position hold, the aircraft drifts). */
    float failsafe_land_s        = 10.0f;
    float failsafe_land_noflow_s = 3.0f;
    /* A command whose camera frame is older than this, or whose frame counter has not moved for this long, is a HOLD
     * (FRONTIER section 2.5 item 4): a frozen pipeline that still sends fresh sequence numbers cannot keep it
     * following. Onboard commands only: the laptop's own pump substitutes its HOLD. */
    float frame_age_max_s        = PURSUIT_FRAME_AGE_MAX_MS / 1000.0f;
    /* Position hold on optical flow. HOLD: lean = -hold_kp_deg_per_m x position - hold_kp_deg_per_ms x velocity,
     * position integrated from HOLD entry (EC-02 b). FOLLOW, vision commands with a lock: the sideways velocity and its
     * integral are leaned against (EC-02 a), so trim error and drafts do not slide it sideways. */
    float hold_kp_deg_per_ms  = 10.0f;  /* deg of lean per m/s of drift */
    float hold_max_deg        = 8.0f;
    float hold_kp_deg_per_m   = 5.0f;
    float follow_vy_ki_deg_per_m = 2.0f;
    float follow_vy_i_max_deg    = 3.0f;
    float kf_reseed_after_s   = 0.5f;   /* range absent this long: start the height filter afresh */
    /* More than this fraction of range samples rejected over about 1 s: the filter has lost the floor; fly on the
     * raw range until it agrees again. */
    float kf_reject_max       = 0.30f;
    HeightKF::Config kf;
    FlowVelocity::Config flow;
    /* Boot latch: after any reset the companion stays silent (the pilot has the sticks) until the pilot's ARM edge
     * launches it from the floor. */
    bool  boot_latched        = true;
    /* Battery, loaded volts at the flight controller: two 1S LiHV packs in parallel on the carrier (GNB 1050 mAh). */
    float vbat_cap_v          = 3.30f;  /* below this for vbat_hold_s: throttle capped at hover + 0.15, latched */
    float vbat_land_v         = 3.15f;  /* below this for vbat_hold_s: committed landing */
    float vbat_hold_s         = 2.0f;
    /* A reading older than vbat_stale_s or outside the plausible band is a fault (FW-07): no take-off, and in flight
     * the BATTERY light and a committed landing after vbat_fault_land_s. */
    float vbat_stale_s        = 2.0f;
    float vbat_min_plausible_v = 2.5f;
    float vbat_max_plausible_v = 4.4f;
    float vbat_fault_land_s   = 10.0f;
    /* backstop landing (PWR-08: 84 % of the minimum capacity): two GNB 1050 mAh packs, 2100 mAh rated (spec,
     * hardware/carrier/SURVEY.md section 3; no minimum capacity published), so 1764 mAh (est). Charged to 4.20 V on the
     * TP4056 they hold less than rated; the 3.15 V landing is meant to act first. Was 2450 mAh, from the P30B's 2900 mAh
     * minimum, more than the two packs hold, so it could never act. */
    float mah_land            = 1764.0f;
    /* Upsets (FW-02, CB-03). On the floor or in the take-off: over tip_floor_deg for 2 passes cuts to GROUNDED and
     * disarms. In flight: a cut only when inverted, or over tip_air_deg for tip_air_s (a recoverable bump keeps the
     * landing it has). A guard strike (specific force more than contact_g from 1 g, or a rate over contact_rate_dps)
     * starts a committed landing. Thresholds are est, to be set above the gate-3 hover peaks. */
    float tip_floor_deg       = 25.0f;
    float tip_air_deg         = 60.0f;
    float tip_air_s           = 0.3f;
    float tip_inverted_deg    = 90.0f;
    float contact_g           = 1.5f;
    float contact_rate_dps    = 400.0f;
    /* At rest on the floor: still, with about 1 g, for rest_s at idle. Lets SAF-16 disarm after a cut or a landing
     * whose last trusted height was high. */
    float rest_gyro_dps       = 30.0f;
    float rest_s              = 0.5f;
    /* Commands without ALT_HOLD carry raw throttle. Only a tethered bench may pass it through;
     * otherwise the companion holds the height it had. */
    bool  bench_throttle      = false;
    /* The front time-of-flight sensor must stream before a take-off (the onboard build). The laptop bench build may
     * fly without it: then the front counts as blind for the shield (0.3 m/s toward it). */
    bool  front_tof_required  = true;
    ShieldConfig shield;
};

struct CompanionInput {
    bool           new_cmd;        /* a fresh, valid, newer command arrived this step */
    pursuit_cmd_t  cmd;            /* that command (ignored when new_cmd is false); an onboard command converted */
    /* The command's camera frame (onboard commands): age at receipt (t_ms - exposure_ms) and the frame counter. */
    bool           cmd_has_frame = false;
    uint32_t       cmd_frame_age_ms = 0;
    uint32_t       cmd_frame = 0;
    uint8_t        cmd_source = 0; /* CmdSource of the source in control (source_arbiter.h) */
    float          range_m;        /* 3901-L0X distance, metres */
    bool           range_valid;    /* recent reading (under 200 ms), quality > 0, distance >= 0 (RangeSample::valid) */
    bool           range_new;      /* range_m arrived since the last step: the height filter updates only on these */
    uint16_t       range_same_n = 0;   /* this many valid readings in a row with the same millimetre value */
    float          range_age_s = 0.0f; /* age of range_m at this pass */
    bool           range_frames_ok = true;  /* the 3901-L0X is sending range frames (any, within 200 ms) */
    bool           flow_streaming = true;   /* and flow frames */
    float          roll_deg;       /* from MSP_ATTITUDE */
    float          pitch_deg;
    bool           att_valid;      /* MSP_ATTITUDE fresh (under 100 ms). False: no tilt correction, so no height, and
                                      never level enough to take off */
    bool           imu_valid;      /* MSP_RAW_IMU fresh AND its scale learned: accel and gyro below are meaningful */
    /* AccScaleLearner has the accelerometer's counts per g. Until then no take-off: without it the height filter is
     * off and the hold flies on the raw range (SIL finding D-07). main_companion.cpp sets it from the learner on every
     * pass; the default is only for harnesses that do not model the learner. */
    bool           acc_learned = true;
    float          acc_x_g = 0.0f, acc_y_g = 0.0f;
    float          acc_z_g;        /* body z specific force, g (1.0 level and still) */
    float          gyro_roll_dps;
    float          gyro_pitch_dps;
    float          gyro_yaw_dps = 0.0f;
    bool           flow_new;       /* 3901-L0X flow counts arrived since the last step */
    int32_t        flow_x, flow_y; /* raw counts summed over every packet since the last step */
    uint8_t        flow_quality;   /* worst quality among them */
    float          flow_dt_s;      /* the real time those counts cover */
    bool           fc_disarmed_seen;   /* MSP_STATUS has shown it disarmed since this boot (readout only: the ARM edge
                                          needs a fresh disarmed STATUS on the pass before, which says more) */
    bool           fc_armed;       /* MSP_STATUS within 500 ms: armed */
    bool           fc_disarmed = false; /* MSP_STATUS within 500 ms: disarmed (stale is neither, FW-05) */
    bool           fc_override_on; /* MSP_STATUS: MSP OVERRIDE mode active (bit found through MSP_BOXIDS) */
    bool           fc_override_known = true;  /* the MSP OVERRIDE bit was found through MSP_BOXIDS */
    bool           fc_profile_ok = true;      /* Betaflight on PID, rate and battery profile 0 (FC-04) */
    bool           fc_alive;       /* a reply from the flight controller within the last 150 ms */
    float          vbat;           /* loaded pack volts from MSP_ANALOG; 0 = unknown */
    float          vbat_age_s = 0.0f;   /* since that reading */
    float          ibat_a = 0.0f;
    float          mah_drawn = 0.0f;    /* Betaflight's count since its power-up */
    ShieldView     tof;            /* front and rear sectors (tof.h: the front's 16 zones folded into one nearest
                                      distance and one guaranteed range); absent by default */
    bool           wifi_on = false;     /* the companion's access point is up */
};

struct CompanionOutput {
    bool     stream;               /* false: send nothing, the pilot gets the sticks */
    uint16_t ch[4];                /* AETR microseconds */
    uint8_t  mode;                 /* CompanionMode */
    float    throttle;             /* 0..1 before mapping */
    float    height_m;             /* tilt-corrected (Kalman-filtered when the IMU is fresh), for telemetry */
    float    height_sigma_m;       /* its standard deviation: the filter's, or the range noise when it is the raw range */
    bool     height_valid;
    float    vz_ms;
    float    vx_ms, vy_ms;         /* flow ground velocity, body frame, 0 when not valid */
    bool     flow_valid;
    bool     height_raw;           /* the filter is rejecting too much: height_m is the raw range */
    uint8_t  reason;               /* PURSUIT_REASON_* */
    uint8_t  shield;               /* PURSUIT_SHIELD_* */
    bool     arming_hold;          /* the pre-arm interlock wants Betaflight's arming held disabled */
    bool     ground_disarm;        /* disarm Betaflight now (on the floor only) */
    float    land_in_s;            /* until a committed landing starts; negative: none pending */
};

/* Throttle 0..1 to the channel value Betaflight turns back into the same fraction (checked in
 * Betaflight 2026.6.2 src/main/fc/rc.c): rcCommand = (us - min_check) * 1000 / (2000 - min_check), min_check 1050.
 * Zero is sent as 1000 so the flight controller still sees "throttle low" for arming. */
uint16_t companion_throttle_us(float thr);
/* An angle (deg) or rate (deg/s) to a stick channel: centre 1500, +-500 at full (limit). */
uint16_t companion_stick_us(float value, float full);

class Companion {
public:
    explicit Companion(const CompanionConfig &cfg = CompanionConfig());
    void set_flow_calibration(float sx, float sy, bool swap) { flow_.set_calibration(sx, sy, swap); }
    /* A measured hover_seed (FW-09): re-seeds the hold's baseline, the take-off ramp cap and the flown average. */
    void set_hover_seed(float seed, bool measured);
    CompanionOutput step(const CompanionInput &in, float dt_s);
    CompanionMode mode() const { return mode_; }
    /* For the status light (status_light.h): the command the companion is acting on and how old it is. */
    bool have_cmd() const { return have_cmd_; }
    float cmd_age_s() const { return age_s_; }
    const pursuit_cmd_t &last_cmd() const { return last_; }
    /* This step the pilot's ARM edge would have launched it, but a precondition failed (reason()). A refused ARM never
     * starts later by itself. main_companion.cpp prints the reason on USB. */
    bool takeoff_refused() const { return refused_; }
    uint8_t refusal() const { return refusal_; }
    bool batt_cap() const { return cap_latched_ || batt_fault_; }
    bool batt_land() const { return vcrit_s_ >= c_.vbat_hold_s; }
    bool batt_fault() const { return batt_fault_; }
    /* Armed on the ground: no thrust until the pilot cycles ARM. */
    bool latched() const { return latched_; }
    bool frame_stale() const { return frame_stale_; }
    /* A required or fitted time-of-flight sensor is not streaming. */
    bool tof_blind() const { return tof_blind_; }
    /* The interlock's reason this pass (PURSUIT_REASON_NONE when it passes). */
    uint8_t interlock() const { return interlock_; }
    float floor_offset_m() const { return floor_off_; }
    bool reseat_probe_active() const { return probe_s_ > 0.0f; }
    /* The altitude hold's slewed setpoint, range terms (tests and the readout). */
    float hold_setpoint_m() const { return alt_.setpoint(); }
    /* The command source changed (source_arbiter.h; added 2026-11-18). An ARM edge on the same pass
     * is refused (a source that took over this pass has not commanded yet; on the floor the companion disarms and the
     * pilot cycles ARM), and the old source's light claim and LOCKED flag are dropped so the strip never shows it on
     * the new source's watch. Flight state (HOLD and its timers, the height filter) is untouched: link-loss behaviour
     * runs on unchanged. */
    void on_source_switch();

private:
    void sticks(float roll_deg, float pitch_deg, float yaw_dps, float thr, uint16_t *ch) const;
    float hold_throttle(float target_m, float h, bool hv, float dt);
    void set_hold_cap(float cap);
    uint8_t interlock_reason(const CompanionInput &in) const;
    float hold_target(float sp_true) const;
    /* While a re-seat is unconfirmed: reseat_probe_m below the re-seat height, and never above it whatever t asks. */
    float probe_target(float t) const { return (t < probe_base_ ? t : probe_base_) - c_.reseat_probe_m; }

    CompanionConfig c_;
    AltitudeHold alt_;
    AltHoldConfig ah_;
    float hold_cap_ = 1.0f;
    CompanionMode mode_ = COMP_IDLE;
    pursuit_cmd_t last_{};
    bool  have_cmd_ = false;
    float age_s_ = 0.0f;           /* since the last new command */
    float lost_s_ = 0.0f;          /* since the link was declared lost */
    float hold_m_ = 0.0f;          /* height captured when HOLD began (range terms) */
    float low_s_ = 0.0f;           /* time below land_height_m */
    float contact_s_ = 0.0f;       /* time in ground contact while descending */
    float contact_ref_h_ = 0.0f;
    float failsafe_s_ = 0.0f;      /* time in vision FAILSAFE */
    bool  latched_ = false;
    bool  committed_land_ = false; /* link-loss, battery, failsafe, gesture or keep-out DESCEND: finish it */
    uint8_t land_reason_ = PURSUIT_REASON_NONE;
    float last_valid_h_ = 0.0f;    /* most recent trusted height; 0 before any (on the floor) */
    float h_prev_ = 0.0f;          /* the height of the previous pass (re-seat steps) */
    float last_thr_ = 0.0f;        /* throttle sent on the previous step */
    float ramp_thr_ = 0.0f;        /* TAKEOFF / BLIND_LAND throttle */
    float ramp_rate_ = 0.0f;       /* BLIND_LAND decrement per second */
    float sink_s_ = 0.0f;          /* BLIND_LAND after a high range loss: time left at the sink throttle */
    bool  sink_next_ = false;      /* the BLIND_LAND being entered starts with the sink */
    float t_mode_ = 0.0f;          /* time in TAKEOFF */
    float ramp_t_ = 0.0f;          /* time on the take-off ramp (after the idle delay) */
    float takeoff_max_ = 0.6f;
    HeightKF kf_;
    FlowVelocity flow_;
    VelocityBound vb_;
    float range_gap_s_ = 1e9f;     /* time since the last valid range */
    float since_range_s_ = 0.0f;   /* time since the last new range sample */
    float kf_rej_ = 0.0f;          /* rejected fraction of range samples, about 1 s average */
    bool  kf_raw_ = false;         /* flying on the raw range */
    bool  kf_live_ = false;        /* the filter has run on every step since its last seed */
    bool  range_untrusted_ = false;    /* a re-seat probe failed: no height from the range until the ground */
    float floor_off_ = 0.0f;       /* re-seat steps since take-off: the range minus the height above the take-off floor */
    float probe_s_ = 0.0f;         /* re-seat probe: time left */
    float probe_base_ = 0.0f;      /* the height the probe must leave */
    float probe_ring_[4] = {0, 0, 0, 0};
    uint8_t probe_n_ = 0;
    float vlow_s_ = 0.0f, vcrit_s_ = 0.0f, vfault_s_ = 0.0f;
    bool  cap_latched_ = false;
    bool  batt_fault_ = false;
    float vbat_disarmed_ = 0.0f;   /* last plausible reading while Betaflight was known disarmed */
    float vbat_disarmed_age_ = 1e9f;
    float manual_hold_m_ = -1.0f;  /* height held while commands lack ALT_HOLD */
    bool  refused_ = false;
    uint8_t refusal_ = PURSUIT_REASON_NONE;
    float handover_ff_ = 0.0f;     /* the take-off ramp's surplus, bleeding out after the hand-over */
    bool  handover_new_ = false;   /* the hand-over is this step: set handover_ff_ from the first hold output */
    float flown_thr_ = 0.0f;       /* average throttle the height hold has been flying on (flown_avg_tau_s) */
    bool  fc_was_disarmed_ = false;    /* the previous pass saw Betaflight disarmed in a fresh STATUS */
    bool  switch_pending_ = false;
    /* camera frame of the command in use */
    bool  cmd_has_frame_ = false;
    float frame_age0_s_ = 0.0f;
    uint32_t last_frame_ = 0;
    float frame_same_s_ = 0.0f;
    bool  frame_stale_ = false;
    /* flow position hold and the sideways integral */
    float px_ = 0.0f, py_ = 0.0f, vy_int_ = 0.0f;
    /* upsets and the floor */
    uint8_t tip_n_ = 0;
    float tip_s_ = 0.0f;
    float rest_t_ = 0.0f;
    bool  at_rest_ = false;
    bool  ground_disarm_ = false;  /* latched request, cleared once Betaflight is seen disarmed */
    uint8_t interlock_ = PURSUIT_REASON_NONE;
    bool  tof_blind_ = false;
    uint8_t shield_bits_ = 0;
    uint8_t land_frames_ = 0;      /* consecutive front frames inside the shield's backoff_m (rule 3, shield.h) */
    uint32_t land_frame_ = 0;      /* the last front frame counted there */
    uint8_t reason_ = PURSUIT_REASON_NONE;
};

#endif
