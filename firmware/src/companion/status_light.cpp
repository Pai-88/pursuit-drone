// Added 2026-11-18.
/* Status light decision and rendering. See status_light.h for the priority table. */
#include "status_light.h"

#include <math.h>

namespace {
constexpr float LINK_TIMEOUT_S = PURSUIT_LINK_TIMEOUT_MS / 1000.0f;
constexpr float TWO_PI = 6.28318531f;

LightShow make(uint8_t show, uint8_t r, uint8_t g, uint8_t b)
{
    LightShow s;
    s.show = show;
    s.r = r;
    s.g = g;
    s.b = b;
    return s;
}

LightShow white(uint8_t show) { return make(show, 255, 255, 255); }
LightShow red(uint8_t show) { return make(show, 255, 0, 0); }

bool on_ground(uint8_t m) { return m == COMP_IDLE || m == COMP_GROUNDED || m == COMP_HANDBACK; }

/* 0..1 raised cosine with the given period, squared so the eye sees an even swell. */
float swell(uint32_t t_ms, uint32_t period_ms)
{
    const float ph = (float)(t_ms % period_ms) / (float)period_ms;
    const float v = 0.5f - 0.5f * cosf(TWO_PI * ph);
    return v * v;
}
}

LightShow light_for(const LightInput &in)
{
    const bool disarmed = in.fc_alive && in.fc_disarmed && !in.fc_armed;   /* positively known: nothing can spin */

    if (in.mode == COMP_HANDBACK && !disarmed) return red(PURSUIT_SHOW_HANDBACK);
    if (in.batt_land || in.batt_cap) return red(PURSUIT_SHOW_BATTERY);
    if (on_ground(in.mode) && disarmed) return white(PURSUIT_SHOW_GROUND);
    if (in.mode == COMP_HOLD || in.mode == COMP_DESCEND || in.mode == COMP_BLIND_LAND) return red(PURSUIT_SHOW_ALERT);
    if (in.tof_blind) return red(PURSUIT_SHOW_ALERT);
    if (!in.have_cmd || !(in.cmd_age_s < LINK_TIMEOUT_S)) return red(PURSUIT_SHOW_ALERT);
    if (in.mode == COMP_GROUNDED || !in.fc_alive) return red(PURSUIT_SHOW_ALERT);

    /* FOLLOW, TAKEOFF, or IDLE with the flight controller armed and a live link: the laptop's claim, checked. */
    switch (in.cmd_light) {
    case PURSUIT_LIGHT_PILOT:
        return white(PURSUIT_SHOW_PILOT);
    case PURSUIT_LIGHT_LOCKED: {
        const uint8_t f = in.cmd_flags;
        const bool truly = in.mode == COMP_FOLLOW && in.cmd_age_s < LIGHT_FRESH_S && (f & PURSUIT_FLAG_ARMED) &&
                           (f & PURSUIT_FLAG_LOCKED) && !(f & PURSUIT_FLAG_FAILSAFE);
        if (truly) {
            if (in.rgb[0] == 0 && in.rgb[1] == 0 && in.rgb[2] == 0)
                return make(PURSUIT_SHOW_LOCKED, LIGHT_DEFAULT_R, LIGHT_DEFAULT_G, LIGHT_DEFAULT_B);
            return make(PURSUIT_SHOW_LOCKED, in.rgb[0], in.rgb[1], in.rgb[2]);
        }
        if (in.mode == COMP_FOLLOW) return make(PURSUIT_SHOW_UNSURE, 255, 110, 0);
        return white(PURSUIT_SHOW_SEARCHING);
    }
    case PURSUIT_LIGHT_NONE:
    case PURSUIT_LIGHT_SEARCHING:
        return white(PURSUIT_SHOW_SEARCHING);
    case PURSUIT_LIGHT_UNSURE:
    default:
        return make(PURSUIT_SHOW_UNSURE, 255, 110, 0);
    }
}

LightInput light_input(const Companion &c, const CompanionInput &in)
{
    LightInput li{};
    li.mode = (uint8_t)c.mode();
    li.have_cmd = c.have_cmd();
    li.cmd_age_s = c.cmd_age_s();
    const pursuit_cmd_t &cmd = c.last_cmd();
    li.cmd_flags = cmd.flags;
    li.cmd_light = cmd.light;
    li.rgb[0] = cmd.light_r;
    li.rgb[1] = cmd.light_g;
    li.rgb[2] = cmd.light_b;
    li.fc_alive = in.fc_alive;
    li.fc_armed = in.fc_armed;
    li.fc_disarmed = in.fc_disarmed;
    li.tof_blind = c.tof_blind();
    li.batt_cap = c.batt_cap();
    li.batt_land = c.batt_land();
    return li;
}

float light_render(const LightShow &s, uint32_t t_ms, uint8_t n, uint8_t *grb, float budget_ma)
{
    if (n > LIGHT_MAX_LEDS) n = LIGHT_MAX_LEDS;
    /* level(t) in 0..peak, and which LEDs are lit */
    float level = 0.0f, peak = 0.0f;
    bool dashed = false;
    switch (s.show) {
    case PURSUIT_SHOW_GROUND:    level = peak = 0.04f; break;
    case PURSUIT_SHOW_SEARCHING: peak = 0.60f; level = 0.06f + (peak - 0.06f) * swell(t_ms, 3000); break;
    case PURSUIT_SHOW_LOCKED:    level = peak = 1.0f; break;
    case PURSUIT_SHOW_UNSURE:    level = peak = 1.0f; break;
    case PURSUIT_SHOW_PILOT:     level = peak = 0.60f; dashed = true; break;
    case PURSUIT_SHOW_ALERT:     peak = 1.0f; level = 0.06f + (peak - 0.06f) * swell(t_ms, 2000); break;
    case PURSUIT_SHOW_BATTERY:   peak = 1.0f; level = ((t_ms % 500u) < 250u) ? peak : 0.0f; break;
    case PURSUIT_SHOW_HANDBACK:  level = peak = 1.0f; break;
    default:                     level = peak = 0.0f; break;
    }

    /* Current cap: scale so the pattern's BRIGHTEST frame fits the budget; animation then only dims below it, so
     * a breathing pattern keeps its full swing instead of flattening against the cap. */
    uint8_t lit = 0;
    for (uint8_t i = 0; i < n; ++i)
        if (!dashed || (i % 2u) == 0u) lit++;
    const float peak_ma = peak * lit * LIGHT_MA_PER_CHANNEL * ((float)s.r + (float)s.g + (float)s.b) / 255.0f;
    const float scale = (peak_ma > budget_ma && peak_ma > 0.0f) ? budget_ma / peak_ma : 1.0f;
    const float k = level * scale;

    float ma = 0.0f;
    for (uint8_t i = 0; i < n; ++i) {
        const bool on = !dashed || (i % 2u) == 0u;
        /* floor, not round: rounding up could put the brightest frame a hair over the budget */
        const uint8_t r = on ? (uint8_t)(s.r * k) : 0;
        const uint8_t g = on ? (uint8_t)(s.g * k) : 0;
        const uint8_t b = on ? (uint8_t)(s.b * k) : 0;
        grb[3 * i + 0] = g;
        grb[3 * i + 1] = r;
        grb[3 * i + 2] = b;
        ma += LIGHT_MA_PER_CHANNEL * ((float)r + (float)g + (float)b) / 255.0f;
    }
    return ma;
}
