/* Time-of-flight zones for the shield. See tof.h. */
#include "tof.h"

#include <cmath>
#include <string.h>

namespace {
constexpr float DEG = 3.14159265f / 180.0f;

/* Target status classes (UM2884 Table 4). */
bool status_valid(uint8_t s) { return s == 5 || s == 6 || s == 9 || s == 10; }

/* VL53L1X range status (Pololu driver): 0 valid, 3 valid with the minimum range clipped, 6 valid without the wrap
 * check; 1 sigma, 2 signal, 4 out of bounds, 7 wrap target: nothing trustworthy in range (no return). */
uint8_t rear_state(uint8_t s)
{
    if (s == 0 || s == 3 || s == 6) return PURSUIT_ZONE_VALID;
    if (s == 1 || s == 2 || s == 4 || s == 7 || s == 255) return PURSUIT_ZONE_NO_RETURN;
    return PURSUIT_ZONE_INVALID;
}

bool counted(uint32_t state)
{
    return state == PURSUIT_ZONE_VALID || state == PURSUIT_ZONE_NO_RETURN || state == PURSUIT_ZONE_INVALID;
}

uint16_t sat_u16(float x) { return x <= 0.0f ? 0 : (x >= 65535.0f ? 65535 : (uint16_t)lroundf(x)); }
}

/* The 4x4 minimums of DS13754 (tof.h TofConfig: Rev 13 Table 19, Table 17 in Rev 2 and Rev 5), between the dark and
 * the 5 klx anchors. */
uint16_t tof_guard_mm(const TofConfig &c, bool corner, float amb)
{
    const float dark = (float)(corner ? c.guard_corner_dark_mm : c.guard_inner_dark_mm);
    const float bright = (float)(corner ? c.guard_corner_bright_mm : c.guard_inner_bright_mm);
    if (!std::isfinite(amb) || amb <= c.amb_dark_kcps) return (uint16_t)dark;
    if (amb <= c.amb_bright_kcps && c.amb_bright_kcps > c.amb_dark_kcps) {
        const float t = (amb - c.amb_dark_kcps) / (c.amb_bright_kcps - c.amb_dark_kcps);
        return sat_u16(dark + t * (bright - dark));
    }
    return sat_u16(bright * c.amb_bright_kcps / amb);
}

uint8_t tof_wire_index(const TofConfig &c, uint8_t i)
{
    const uint8_t w = TOF_FRONT_W;
    uint8_t r = (uint8_t)((i / w) % w), col = (uint8_t)(i % w);
    for (uint8_t t = 0; t < (c.turns_cw & 3u); ++t) {      /* one clockwise quarter turn: (r, c) to (w - 1 - c, r) */
        const uint8_t next_r = (uint8_t)(w - 1 - col);
        col = r;
        r = next_r;
    }
    return (uint8_t)(r * w + col);
}

bool tof_corner_zone(uint8_t wi)
{
    const uint8_t w = TOF_FRONT_W, r = (uint8_t)(wi / w), col = (uint8_t)(wi % w);
    return (r == 0 || r == w - 1) && (col == 0 || col == w - 1);
}

float tof_floor_range_m(float h_m, float e_deg, float a_deg, float roll_deg, float pitch_deg)
{
    if (!(h_m > 0.0f)) return -1.0f;
    const float e = e_deg * DEG, a = a_deg * DEG, ph = roll_deg * DEG, th = pitch_deg * DEG;
    const float x = cosf(e) * cosf(a), y = cosf(e) * sinf(a), z = -sinf(e);   /* body axes: forward, right, down */
    const float z1 = y * sinf(ph) + z * cosf(ph);                              /* roll first, then pitch */
    const float down = x * sinf(th) + z1 * cosf(th);
    if (down < 0.02f) return -1.0f;
    return h_m / down;
}

TofFloorSpan tof_zone_floor(const TofConfig &c, uint8_t wi, float h_m, float roll_deg, float pitch_deg)
{
    TofFloorSpan s;
    const uint8_t w = TOF_FRONT_W, r = (uint8_t)(wi / w), col = (uint8_t)(wi % w);
    const float zone_deg = c.front_fov_deg / (float)w;
    const float e_top = c.front_fov_deg * 0.5f - (float)r * zone_deg + c.front_tilt_deg;   /* + up */
    const float a_left = -c.front_fov_deg * 0.5f + (float)col * zone_deg;                 /* + right */
    bool all = true;
    float near_m = 1e9f, far_m = 0.0f;
    for (int k = 0; k < 4; ++k) {
        const float e = e_top - (float)(k >> 1) * zone_deg;
        const float a = a_left + (float)(k & 1) * zone_deg;
        const float d = tof_floor_range_m(h_m, e, a, roll_deg, pitch_deg);
        if (d > 0.0f) {
            if (d < near_m) near_m = d;
            if (d > far_m) far_m = d;
        } else {
            all = false;
        }
    }
    if (near_m < 1e9f) s.near_m = near_m;
    if (all) s.far_m = far_m;
    return s;
}

TofFloorSpan tof_rear_floor(const TofConfig &c, float h_m, float h_err, float roll, float pitch)
{
    TofFloorSpan s;
    /* the sensor's own height: above and behind the lens, so a nose-up (pitch < 0) lowers it */
    const float h = h_m + c.rear_above_flow_m * cosf(roll * DEG) * cosf(pitch * DEG) +
                    c.rear_behind_flow_m * sinf(pitch * DEG);
    const float half = c.rear_fov_deg * 0.5f, tol = c.rear_floor_tol_deg;
    /* looking aft: pitch nose down raises the view */
    const float near_m = tof_floor_range_m(fmaxf(h - h_err, 0.002f), -half - tol, 0.0f, -roll, -pitch);
    const float far_m = tof_floor_range_m(fmaxf(h + h_err, 0.002f), half + tol, 0.0f, -roll, -pitch);
    if (near_m > 0.0f) s.near_m = fmaxf(near_m - c.rear_floor_tol_m, 0.0f);
    if (far_m > 0.0f) s.far_m = far_m + c.rear_floor_tol_m;
    return s;
}

void TofProcessor::set_mask(const uint16_t mask_mm[PURSUIT_TOF_ZONES])
{
    for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i) mask_[i] = mask_mm ? mask_mm[i] : 0;
}

void TofProcessor::process(const TofRaw &raw, uint32_t now, bool front_required, bool h_valid, float h_m,
                           bool att_valid, float roll, float pitch, TofResult &o, float h_sigma)
{
    o = TofResult();
    const bool floor_on = h_valid && att_valid && std::isfinite(h_m) && h_m > 0.0f && std::isfinite(roll) &&
                          std::isfinite(pitch);
    o.floor_masked = floor_on;

    /* ---- front ---- */
    const TofRawFront &f = raw.f;
    const bool fresh = raw.front_ok && f.frame != 0 && (int32_t)(now - f.ms) <= (int32_t)c_.front_silent_ms;
    uint8_t fstate;
    if (fresh) fstate = SECTOR_STREAMING;
    else if (raw.front_found || raw.front_ok || front_required) fstate = SECTOR_BLIND;
    else fstate = SECTOR_ABSENT;
    o.view.front.state = fstate;
    if (fstate == SECTOR_STREAMING) {
        o.front_new = f.frame != front_seen_;
        front_seen_ = f.frame;
        o.front_ms = f.ms;
        /* the sensor's own height: the lens height plus the sensor's offset from the lens turned by the attitude
         * (+pitch nose down lowers a point ahead, +roll right wing down lowers a point to the right) */
        const float cr = cosf(roll * DEG), sr = sinf(roll * DEG), cp = cosf(pitch * DEG), sp = sinf(pitch * DEG);
        const float h_sensor = h_m + c_.front_above_flow_m * cr * cp - c_.front_ahead_flow_m * sp -
                               c_.front_right_flow_m * sr * cp;
        /* the low end of the height's uncertainty beyond what the fixed tolerances were set on (TofConfig) */
        const float sx2 = (std::isfinite(h_sigma) ? h_sigma * h_sigma : 0.0f) -
                          c_.floor_settled_sigma_m * c_.floor_settled_sigma_m;
        const float h_low = sx2 > 0.0f ? fmaxf(h_sensor - c_.floor_sigma_k * sqrtf(sx2), 0.002f) : h_sensor;
        float nearest = 1e9f, guard_min = 1e9f, amb_max = 0.0f;
        bool nearest_valid = false;
        uint16_t nearest_word = pursuit_zone_word(PURSUIT_ZONE_NO_RETURN, PURSUIT_ZONE_MM_MAX);
        for (uint8_t i = 0; i < TOF_FRONT_ZONES; ++i) {
            const uint8_t wi = tof_wire_index(c_, i);
            const float amb = (float)f.ambient[i];
            if (amb > amb_max) amb_max = amb;
            const uint16_t guard = tof_guard_mm(c_, tof_corner_zone(wi), amb);
            if (guard < guard_min) guard_min = guard;
            uint32_t state;
            uint32_t mm = 0;
            if (f.ntarget[i] == 0 || f.status[i] == 255) {
                state = PURSUIT_ZONE_NO_RETURN;
            } else if (status_valid(f.status[i]) && f.mm[i] > 0) {
                state = PURSUIT_ZONE_VALID;
                mm = (uint32_t)f.mm[i];
            } else {
                state = PURSUIT_ZONE_INVALID;
                mm = f.mm[i] > 0 ? (uint32_t)f.mm[i] : 0;
            }
            const uint16_t mask = mask_[wi];
            if (mask > 0 && (state != PURSUIT_ZONE_VALID || mm <= mask)) state = PURSUIT_ZONE_MASKED;
            if (floor_on && state != PURSUIT_ZONE_MASKED) {
                const TofFloorSpan fl = tof_zone_floor(c_, wi, h_sensor, roll, pitch);
                if (state == PURSUIT_ZONE_VALID) {
                    /* at or beyond the nearest floor point in the zone's view, at the low end of the height: the
                     * floor. Something standing on the floor there rises into the zones above, which meet the floor
                     * farther away or not at all. */
                    const float near_m = h_low < h_sensor ? tof_zone_floor(c_, wi, h_low, roll, pitch).near_m : fl.near_m;
                    if (near_m > 0.0f && mm * 0.001f >= near_m * (1.0f - c_.floor_tol_frac) - c_.floor_tol_m)
                        state = PURSUIT_ZONE_FLOOR;
                } else if (fl.far_m > 0.0f && fl.far_m * 1000.0f <= guard) {
                    /* the floor bounds all this zone sees inside the guaranteed range: its nearest point as the mm */
                    state = PURSUIT_ZONE_FLOOR;
                    mm = (uint32_t)lroundf(fl.near_m * 1000.0f);
                }
            }
            /* The rule for a zone that saw nothing: an object at the guaranteed range (the 4x4 minimums, tof.h), never
             * open space. An untrusted status counts there too, whatever distance it carries. */
            if (state == PURSUIT_ZONE_NO_RETURN) mm = guard;
            const uint32_t dist = (state == PURSUIT_ZONE_INVALID) ? guard : mm;
            o.zones[wi] = pursuit_zone_word(state, mm);
            if (counted(state)) {
                if (state == PURSUIT_ZONE_VALID) o.front_valid_zones++;
                const float d = dist * 0.001f;
                if (d < nearest) {
                    nearest = d;
                    nearest_valid = state == PURSUIT_ZONE_VALID;
                    nearest_word = pursuit_zone_word(state, dist);
                }
            }
        }
        o.view.front.d_m = nearest;
        o.view.front.measured = nearest_valid;
        o.view.front.frame = f.frame;
        o.view.front.guard_m = guard_min * 0.001f;
        o.front_guard_mm = (uint16_t)guard_min;
        o.front_ambient = sat_u16(amb_max);
        o.front_word = nearest_word;
    } else {
        for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i)
            o.zones[i] = pursuit_zone_word(fstate == SECTOR_ABSENT ? PURSUIT_ZONE_ABSENT : PURSUIT_ZONE_BLIND, 0);
        o.front_word = o.zones[0];
    }

    /* ---- rear ---- */
    const TofRawRear &r = raw.r;
    if (!raw.rear_fitted) {
        o.view.rear.state = SECTOR_ABSENT;
        o.rear_word = pursuit_zone_word(PURSUIT_ZONE_ABSENT, 0);
    } else if (!(raw.rear_ok && r.frame != 0 && (int32_t)(now - r.ms) <= (int32_t)c_.rear_silent_ms)) {
        o.view.rear.state = SECTOR_BLIND;
        o.rear_word = pursuit_zone_word(PURSUIT_ZONE_BLIND, 0);
        o.rear_guard_mm = c_.rear_guard_mm;
    } else {
        o.view.rear.state = SECTOR_STREAMING;
        o.rear_new = r.frame != rear_seen_;
        rear_seen_ = r.frame;
        uint32_t state = rear_state(r.status);
        uint32_t mm = (state == PURSUIT_ZONE_VALID && r.mm > 0) ? r.mm : 0;
        if (state == PURSUIT_ZONE_VALID && mm == 0) state = PURSUIT_ZONE_INVALID;
        if (floor_on && state == PURSUIT_ZONE_VALID && mm >= c_.rear_guard_mm) {
            /* inside the guaranteed range a return is always an object; past it, the floor only where the floor is */
            const float sx2 = (std::isfinite(h_sigma) ? h_sigma * h_sigma : 0.0f) -
                              c_.floor_settled_sigma_m * c_.floor_settled_sigma_m;
            const float h_err = sx2 > 0.0f ? c_.floor_sigma_k * sqrtf(sx2) : 0.0f;
            const TofFloorSpan fl = tof_rear_floor(c_, h_m, h_err, roll, pitch);
            const float d = mm * 0.001f;
            if (fl.near_m > 0.0f && d >= fl.near_m && (fl.far_m < 0.0f || d <= fl.far_m)) state = PURSUIT_ZONE_FLOOR;
        }
        const uint32_t dist = (state == PURSUIT_ZONE_VALID || state == PURSUIT_ZONE_FLOOR) ? mm : c_.rear_guard_mm;
        o.rear_word = pursuit_zone_word(state, dist);
        /* whatever it is, it never opens the rear past the guaranteed range: a return from farther away does not show
         * that a dark target nearer than it would have been seen */
        o.view.rear.d_m = (dist < c_.rear_guard_mm ? dist : c_.rear_guard_mm) * 0.001f;
        o.view.rear.measured = state == PURSUIT_ZONE_VALID && mm <= c_.rear_guard_mm;
        o.view.rear.untrusted = state == PURSUIT_ZONE_INVALID;
        o.view.rear.frame = r.frame;
        o.view.rear.guard_m = c_.rear_guard_mm * 0.001f;
        o.rear_guard_mm = c_.rear_guard_mm;
    }
}

void tof_frame_build(const TofResult &r, uint32_t seq, uint16_t i2c_errors, pursuit_tof_t *f)
{
    memset(f, 0, sizeof(*f));
    f->flags = (uint8_t)((r.front_new ? PURSUIT_TOF_FRONT_NEW : 0u) | (r.rear_new ? PURSUIT_TOF_REAR_NEW : 0u) |
                         (r.floor_masked ? PURSUIT_TOF_FLOOR_MASKED : 0u));
    f->seq = seq;
    f->clock_ms = r.front_ms;
    f->front_guard_mm = r.front_guard_mm;
    f->rear_guard_mm = (pursuit_zone_state(r.rear_word) == PURSUIT_ZONE_ABSENT) ? 0 : r.rear_guard_mm;
    f->front_ambient = r.front_ambient;
    f->rear_ambient = r.rear_ambient;
    f->rear = r.rear_word;
    f->i2c_errors = i2c_errors;
    for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i) f->front[i] = r.zones[i];
    pursuit_tof_seal(f);
}

bool TofFramePacer::pass(const TofResult &r, uint32_t now_ms, uint16_t i2c_errors, pursuit_tof_t &out)
{
    if (have_t_) {
        tokens_ += (float)(uint32_t)(now_ms - t_) * 0.001f * hz_;
        if (tokens_ > burst_) tokens_ = burst_;
    }
    have_t_ = true;
    t_ = now_ms;
    if (r.front_new || r.rear_new) {
        if (pending_) merged_++;
        pending_ = true;
        pending_flags_ |= (uint8_t)((r.front_new ? PURSUIT_TOF_FRONT_NEW : 0u) | (r.rear_new ? PURSUIT_TOF_REAR_NEW : 0u));
    }
    if (!pending_ || tokens_ < 1.0f) return false;
    tokens_ -= 1.0f;
    tof_frame_build(r, seq_++, i2c_errors, &out);
    out.flags = (uint8_t)((out.flags & PURSUIT_TOF_FLOOR_MASKED) | pending_flags_);
    pursuit_tof_seal(&out);
    pending_ = false;
    pending_flags_ = 0;
    sent_++;
    return true;
}

void TofMaskCapture::add(const TofResult &r)
{
    if (r.view.front.state != SECTOR_STREAMING) return;
    n_++;
    for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i) {
        if (pursuit_zone_state(r.zones[i]) != PURSUIT_ZONE_VALID) continue;
        const uint32_t mm = pursuit_zone_mm(r.zones[i]);
        if (mm < max_ && mm > seen_[i]) seen_[i] = (uint16_t)mm;
    }
}

int TofMaskCapture::result(uint16_t mask_mm[PURSUIT_TOF_ZONES]) const
{
    int n = 0;
    for (int i = 0; i < (int)PURSUIT_TOF_ZONES; ++i) {
        mask_mm[i] = seen_[i] ? (uint16_t)(seen_[i] + margin_) : 0;
        if (mask_mm[i]) n++;
    }
    return n;
}
