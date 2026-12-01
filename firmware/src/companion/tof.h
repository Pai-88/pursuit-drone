/* Time-of-flight zones for the shield: the portable half. Free of Arduino headers: host-tested in test/test_tof.
 *
 *   front  VL53L5CX module, 4x4 zones in continuous mode at 30 Hz (DECISIONS_2026-11-22.md section 4 item 2), 45 x 45
 *          deg (DS13754 Table 2), so 11.25 x 11.25 deg a zone (calc), mounted level under the camera cradle.
 *   rear   VL53L1X module, optional (not fitted in the build as ordered), one zone, short distance mode, 27 deg
 *          (DS12385 Table 2), on the tail.
 * tof_hw.cpp (Arduino, a task on core 0) runs ST's driver for both and leaves raw results in a TofRaw; once a pass the
 * loop hands the newest copy to TofProcessor, which turns it into zone words (pursuit_link.h), the ShieldView the
 * companion's shield uses, and the pursuit_tof_t frame the MaixCAM gets.
 *
 * Why 4x4 and not 8x8: a no-return counts as an object at the guaranteed range (below) and the keep-out is 1.5 m. In
 * 8x8 at 15 Hz ST guarantees a 17 % grey target only to 0.6 m (corner zones) and 0.9 m (inner) even in the dark, so
 * the pre-arm interlock could never pass; in 4x4 at 30 Hz the minimums are 1.8 and 1.9 m in the dark (0.85 and 0.9 m
 * at 5 klx). The cost is zone detail: 16 zones of 11.25 deg instead of 64 of 5.6 deg. The wire carries the 16 zones as
 * they are (PURSUIT_TOF_ROWS x PURSUIT_TOF_COLS, from vision/pursuit/protocol.py), one frame per sensor frame.
 *
 * Zone order on the wire: front[r * 4 + c], row 0 the top of the view, column 0 the aircraft's left. How a driver zone
 * reaches that order (spec, calc):
 *   1. DS13754 Rev 13 Figure 17, "the physical view is from the device top into the lens": with the 2D code at the top
 *      left and Tx on the right, zone 0 is the bottom left of the SPAD array, 3 bottom right, 12 top left, 15 top right.
 *   2. Section 7.1.3: the Rx lens flips the image both ways, so in that same view zone 0 sees the top right of the scene.
 *      Looking into the lens, the viewer's right is the aircraft's left when the sensor faces forward. A package
 *      upright in that view therefore has driver zone i = wire zone i (TOF_FRONT_TURNS_CW = 0).
 *   3. Pololu 3417 dimension diagram 0J1873, top view: pin row on the left, VDD at the top, and the package drawn as in
 *      Figure 17. The r4 mount (cad/concepts2/quatrefoil_r4/build/r4_pololu.py) faces that side forward with the pin
 *      row up and VDD toward the aircraft's left, one quarter turn clockwise seen from in front of the aircraft. The
 *      carrier's long edge is level and the package's long axis is vertical, Rx at the top.
 * So driver row r, column c lands on wire row 3 - c, column r: zones 3, 7, 11, 15 look up, 0, 4, 8, 12 down, 0 to 3 to
 * the aircraft's left and 12 to 15 to its right. This comes from the documents; bench check in
 * hardware/carrier/bringup.md section 7a.
 *
 * Each zone gets a state (PURSUIT_ZONE_*):
 *   VALID      target status 5, 6, 9 or 10 (5 is 100 % valid; 6 and 9 50 %, UM2884 Table 4; 10 "range valid, no target
 *              detected at previous range"): counted at its distance.
 *   NO_RETURN  no target detected (number of targets 0, or status 255): counted at the guaranteed range for a dark
 *              target at the ambient light the zone reports, never as open space.
 *   INVALID    any other status: counted like a no-return (at the guaranteed range), never at its own distance.
 *   FLOOR      the floor, from height and attitude. A 4x4 zone is 11.25 deg tall, so a zone that looks down sees the
 *              floor over a span of ranges (level, 0.5 m on the 3901-L0X: the bottom row from 1.33 to 2.60 m, calc) and
 *              the ray through its centre says little about the return it reports. The rule therefore uses the zone's
 *              four corner rays (tof_zone_floor): a return at or beyond the nearest floor point the zone can see, less
 *              floor_tol_frac and floor_tol_m, is the floor; anything nearer is an obstacle standing on it. The
 *              sensor's height is the lens height plus its offset from the lens at this attitude, and the nearest
 *              floor point is taken at the low end of the height's own uncertainty (TofConfig floor_sigma_k). A no-return
 *              or untrusted return is put on the floor only when all four corner rays meet the floor inside the
 *              guaranteed range (the floor then bounds all the zone can see). Not counted. Off while the height or the
 *              attitude is not valid. The rear (one zone, 27 deg) is stricter: tof_rear_floor().
 *   MASKED     the bench mask: a return at or under the zone's mask distance (a guard, prop or foot in the view), or no
 *              return at all in a masked zone. Not counted.
 * The rear's distance is never counted past its guaranteed range: not for a FLOOR, not for an object measured farther
 * away (a lit wall at 1.5 m does not say that dark cloth at 1.0 m would have been seen), not for a no-return. A return
 * inside the guaranteed range is always an object at its own distance, floor or not.
 * The shield's front distance is the nearest counted zone. The guaranteed range is a table from the ambient rate to the
 * datasheet's minimum range on a 17 % grey target (TofConfig, with its source), for the four corner zones and for the
 * rest (the datasheet's "inner"). The ambient anchors are placeholders until the bench measures the darkest clothes to
 * be worn (FRONTIER step 9).
 */
#ifndef PURSUIT_COMPANION_TOF_H
#define PURSUIT_COMPANION_TOF_H

#include <stdint.h>

#include "pursuit_link.h"
#include "shield.h"

/* The front sensor's zones are the wire's: 4 x 4, row-major (pursuit_link.h). */
constexpr uint8_t TOF_FRONT_W = (uint8_t)PURSUIT_TOF_COLS;
constexpr uint8_t TOF_FRONT_ZONES = (uint8_t)PURSUIT_TOF_ZONES;
static_assert(PURSUIT_TOF_ROWS == 4 && PURSUIT_TOF_COLS == 4,
              "the front sensor runs 4x4 and TofConfig's guaranteed-range table is for 4x4: change them together");

/* The front sensor's mount: quarter turns clockwise, seen from in front of the aircraft looking at the sensor, from the
 * package upright in DS13754 Figure 17. The one place this turn is set (derivation in the header comment). */
constexpr uint8_t TOF_FRONT_TURNS_CW = 1;

/* ---- raw results, as the hardware task leaves them ---- */
struct TofRawFront {
    uint32_t frame = 0;                       /* ranging results read since boot (0: none yet) */
    uint32_t ms = 0;                          /* millis() when the newest was read */
    int16_t  mm[TOF_FRONT_ZONES] = {0};       /* driver order */
    uint8_t  status[TOF_FRONT_ZONES] = {0};
    uint8_t  ntarget[TOF_FRONT_ZONES] = {0};
    uint32_t ambient[TOF_FRONT_ZONES] = {0};  /* kcps/SPAD */
};
struct TofRawRear {
    uint32_t frame = 0;
    uint32_t ms = 0;
    uint16_t mm = 0;
    uint8_t  status = 255;            /* VL53L1X range status (Pololu driver's RangeStatus) */
};
struct TofRaw {
    bool     front_found = false;     /* a device answered at the front address */
    bool     front_ok = false;        /* initialised and ranging */
    bool     rear_fitted = false;     /* found on the bus at boot (tof_boot.h) */
    bool     rear_ok = false;         /* initialised and ranging */
    uint16_t i2c_errors = 0;          /* bus errors and recoveries since boot, wraps */
    TofRawFront f;
    TofRawRear  r;
};

struct TofConfig {
    /* 4x4 in continuous mode at 30 Hz: the rate the guaranteed-range table below is for. UM2884 Table 2 allows 1 to
     * 60 Hz in 4x4 (and 15 Hz at most in 8x8). */
    uint8_t  front_hz = 30;
    float    front_fov_deg = 45.0f;   /* DS13754 Table 2, both axes: 11.25 deg a zone */
    float    front_tilt_deg = 0.0f;   /* mount, + looks up; level as drawn */
    /* Sensor centre above the 3901-L0X lens: z 8.4 - 0.85 mm in Quatrefoil r3 (r3_layout.py TOF_Z, FLOW z0) (calc) */
    float    front_above_flow_m = 0.00755f;
    /* and ahead of and right of it: aperture x 71.25 + 1.02 board + 1.5 package - 35.0 mm lens; y 10.2 mm right of the
     * centreline (r4_pololu.py, r3_layout.py FLOW) (calc). A nose-down pitch puts the sensor lower than the lens by
     * 0.0388 sin(pitch): 8 mm at 12 deg (calc), on a floor return 0.10 m out at the hand-over, more than the tolerance. */
    float    front_ahead_flow_m = 0.0388f;
    float    front_right_flow_m = 0.0102f;
    uint8_t  turns_cw = TOF_FRONT_TURNS_CW;   /* a real package can turn but never mirror */
    /* A sector is blind when its newest frame is older than this. Front: a frame every 33 ms at 30 Hz, read within
     * about 5 ms of being ready (tof_hw.cpp polls every 4 ms), so the newest is at most about 38 ms old; one missed
     * frame leaves it 67 to 72 ms old, which the shield still uses, and a second makes the sector blind on a pass 80 to
     * 100 ms after the last frame (calc). The 15 Hz design used 100 ms, 1.5 of its 67 ms periods. Rear: the VL53L1X
     * ranges every 66 ms, so its 100 ms stays (1.5 periods). */
    uint32_t front_silent_ms = 80;
    uint32_t rear_silent_ms = 100;
    /* Guaranteed range on a 17 % grey target, mm: the "Minimum" values of ST DS13754 for 4x4 continuous ranging at
     * 30 Hz, in the dark and at 5 klx (Rev 13 Table 19, as cited in DECISIONS_2026-11-22.md section 4 item 2; the same
     * table is Table 17 in Rev 2 and Rev 5, where these values were read): inner zones 1900 dark / 900 at 5 klx, corner
     * zones 1800 / 850. "Corner" is the four corner zones only; every other zone is inner (Rev 5 Figure 17, "INNER =
     * all zones not identified as the corner"). ST's conditions (section 5.2.1): the target fills the field of view, no
     * cover glass, 90 % detection rate, the driver's default settings, which tof_hw.cpp keeps. */
    uint16_t guard_inner_dark_mm = 1900, guard_inner_bright_mm = 900;
    uint16_t guard_corner_dark_mm = 1800, guard_corner_bright_mm = 850;
    /* Ambient rates of those anchors, kcps/SPAD: placeholders (est), set by FRONTIER step 9 with the lights on and off,
     * in 4x4 at 30 Hz. Linear between them; past the bright anchor the range falls as 1/ambient. */
    float    amb_dark_kcps = 2.0f;
    float    amb_bright_kcps = 40.0f;
    /* Rear VL53L1X, short distance mode (ambient-immune: DS12385 Table 19, typical 1.2 to 1.3 m on 17 % grey up to
     * 200 kcps/SPAD; the minimum is not published, so the guard is the long-mode dark minimum for 17 %, 800 mm,
     * Table 17). est until the bench measures it. 800 mm is a guarantee only for that table's mode and target (long
     * mode, 100 ms, 17 % grey filling the field, dark), not for the short mode run here. The number is the link's
     * PURSUIT_REAR_CLEAR_MM, so an empty room reads clear to the companion and to the vision alike. */
    uint16_t rear_guard_mm = PURSUIT_REAR_CLEAR_MM;
    float    rear_fov_deg = 27.0f;
    float    rear_above_flow_m = 0.03f;    /* est */
    float    rear_behind_flow_m = 0.115f;  /* lens x 35.0, tail pocket x -80.5 mm (calc; no mount is drawn, est) */
    /* How well a rear return must agree with the floor to be called it: the beam's angle (mount and attitude) and the
     * range. est until the bench measures them. The height adds its own uncertainty, as in front. */
    float    rear_floor_tol_deg = 2.0f;
    float    rear_floor_tol_m = 0.05f;
    float    floor_tol_m = 0.10f;
    float    floor_tol_frac = 0.15f;
    /* The height the floor test uses is the companion's filter output, with its own standard deviation. floor_tol_m and
     * floor_tol_frac were set on a settled filter (1.7 cm after a frame, docs/record/notes/control.md section 4, calc);
     * the part of the filter's sigma above that is taken off the height before the floor's nearest point is found, k
     * sigmas of it. Right after the filter is seeded from one range sample (sigma 3 cm, est) the floor in the row under
     * the horizon moves by 60 % per 6 cm of height error at 0.1 m (calc): the SIL's take-off hand-over on curve b read
     * a floor return as an object at 0.5 m and landed (s01_gate3_b, 29 Nov). On a settled filter the test is as before. */
    float    floor_sigma_k = 3.0f;
    float    floor_settled_sigma_m = 0.017f;
};

/* What one pass produces. */
struct TofResult {
    ShieldView view;                  /* for the shield */
    uint16_t   front_word = 0;        /* nearest counted front zone (telemetry front) */
    uint16_t   rear_word = 0;         /* the rear zone (ABSENT with no rear sensor) */
    uint16_t   zones[PURSUIT_TOF_ZONES] = {0};    /* wire order */
    uint16_t   front_guard_mm = 0, rear_guard_mm = 0;
    uint16_t   front_ambient = 0, rear_ambient = 0;
    bool       front_new = false, rear_new = false, floor_masked = false;
    uint32_t   front_ms = 0;          /* when the front frame was read */
    uint8_t    front_valid_zones = 0; /* zones counted at a measured distance (readout) */
};

/* The height floor masking runs on this pass (the companion's, from the previous pass): the trusted height when there
 * is one; on the ground, in the take-off and in the last blind centimetres (low_mode), the landed lens height, since the
 * floor is right there; otherwise none. Without it, on the pass the take-off hands over (the previous pass still
 * blind) the floor in the lower rows counted as an obstacle a few centimetres away and the shield's hold-and-land
 * fired at once. */
static inline bool tof_floor_height(bool height_valid, float height_m, bool low_mode, float landed_m, float &h)
{
    if (height_valid) {
        h = height_m;
        return true;
    }
    h = low_mode ? landed_m : 0.0f;
    return low_mode;
}

/* The guaranteed range for one front zone (mm) at an ambient rate, from the table above. corner: one of the four
 * corner zones. */
uint16_t tof_guard_mm(const TofConfig &c, bool corner, float ambient_kcps);
/* Wire index (row-major from the top left, PURSUIT_TOF_COLS per row) of driver zone i. */
uint8_t tof_wire_index(const TofConfig &c, uint8_t i);
/* One of the four corner zones of the 4 x 4 grid, by wire index (a quarter turn maps corners to corners). */
bool tof_corner_zone(uint8_t wire_index);
/* Expected slant range to the floor for a ray at elevation e (deg, + up) and azimuth a (deg, + right) from a sensor
 * h_m above the floor, under roll (+ right wing down) and pitch (+ nose down). Negative if the ray never meets it. */
float tof_floor_range_m(float h_m, float e_deg, float a_deg, float roll_deg, float pitch_deg);
/* The floor as one front zone sees it, from its four corner rays, the sensor h_m above the floor at this attitude.
 * near_m: the nearest floor point in the zone's view (negative if no corner ray meets the floor). far_m: the farthest
 * (negative unless all four corner rays meet the floor). */
struct TofFloorSpan {
    float near_m = -1.0f;
    float far_m = -1.0f;
};
TofFloorSpan tof_zone_floor(const TofConfig &c, uint8_t wire_index, float h_m, float roll_deg, float pitch_deg);

/* The floor as the rear cone sees it: ranges (m) between which a return agrees with the floor, given the lens height and
 * attitude, within rear_floor_tol_deg, rear_floor_tol_m and h_err_m (how far the height may be out). near_m: negative if
 * the cone's lower edge never meets the floor, even tolerances included. far_m: negative if its upper edge does not
 * (then nothing bounds it). */
TofFloorSpan tof_rear_floor(const TofConfig &c, float h_m, float h_err_m, float roll_deg, float pitch_deg);

class TofProcessor {
public:
    explicit TofProcessor(const TofConfig &c = TofConfig()) : c_(c) {}
    const TofConfig &config() const { return c_; }
    /* Bench mask, mm per wire zone (0 = not masked). */
    void set_mask(const uint16_t mask_mm[PURSUIT_TOF_ZONES]);
    const uint16_t *mask() const { return mask_; }
    /* One pass. h_valid / h_m: the companion's height of the flow lens above the floor (last pass). front_required:
     * a missing front sensor is blind (the onboard build), not absent (the laptop bench build). h_sigma_m: the height's
     * standard deviation (the companion's filter); 0 takes the height as exact. */
    void process(const TofRaw &raw, uint32_t now_ms, bool front_required, bool h_valid, float h_m, bool att_valid,
                 float roll_deg, float pitch_deg, TofResult &out, float h_sigma_m = 0.0f);

private:
    TofConfig c_;
    uint16_t mask_[PURSUIT_TOF_ZONES] = {0};
    uint32_t front_seen_ = 0, rear_seen_ = 0;   /* frame counters last turned into words */
};

/* Fills and seals a ToF frame from a pass's result. */
void tof_frame_build(const TofResult &r, uint32_t seq, uint16_t i2c_errors, pursuit_tof_t *f);

/* When to send a ToF frame to the MaixCAM. A pass with a new front or rear result makes a frame pending; a pending
 * frame goes out while the token bucket (hz on average, burst frames at most) allows it, built from the newest result
 * with the NEW flags of every result it stands for. The 30 Hz front read on a 20 ms loop arrives 20 or 40 ms apart: a
 * bucket of two refilled at PURSUIT_TOF_HZ (30) loses none of those frames, and the UART stays inside its line budget
 * (pursuit_link.h) whatever the sensors run at, the 4x4 mode's 60 Hz maximum included. */
class TofFramePacer {
public:
    explicit TofFramePacer(float hz = (float)PURSUIT_TOF_HZ, float burst = 2.0f)
        : hz_(hz), burst_(burst), tokens_(burst) {}
    /* One pass. True when out holds a sealed frame to send now. */
    bool pass(const TofResult &r, uint32_t now_ms, uint16_t i2c_errors, pursuit_tof_t &out);
    uint32_t sent() const { return sent_; }
    uint32_t merged() const { return merged_; }   /* results that went out inside a later frame */

private:
    float hz_, burst_, tokens_;
    uint32_t t_ = 0;
    bool have_t_ = false;
    bool pending_ = false;
    uint8_t pending_flags_ = 0;
    uint32_t seq_ = 0, sent_ = 0, merged_ = 0;
};

/* Bench mask capture: feed passes of an empty room (props off, the aircraft as it flies); every zone that showed a
 * valid return under capture_max_mm gets the farthest such return plus margin_mm as its mask. */
class TofMaskCapture {
public:
    explicit TofMaskCapture(uint16_t capture_max_mm = 500, uint16_t margin_mm = 50)
        : max_(capture_max_mm), margin_(margin_mm) {}
    void add(const TofResult &r);
    int frames() const { return n_; }
    /* Writes the mask; returns how many zones are masked. */
    int result(uint16_t mask_mm[PURSUIT_TOF_ZONES]) const;

private:
    uint16_t max_, margin_;
    uint16_t seen_[PURSUIT_TOF_ZONES] = {0};
    int n_ = 0;
};

#endif
