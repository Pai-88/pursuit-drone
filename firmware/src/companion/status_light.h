// Added 2026-11-18.
/* The "living light": a short WS2812B-2020 / SK6805 strip on the canopy ridge that shows the PERSON BEING
 * FOLLOWED what the aircraft thinks. Two pure functions, no Arduino headers, host-tested
 * (test/test_status_light):
 *
 *   light_for     decides WHAT to show. The companion's own state wins over the laptop's claim, because only
 *                 the companion knows the truth at the aircraft. LOCKED is shown only in FOLLOW, with a command
 *                 younger than LIGHT_FRESH_S that is armed, carries FLAG_LOCKED, no FAILSAFE, and says LOCKED.
 *   light_render  turns that into GRB bytes for t_ms, inside a current budget.
 *
 * Priority, highest first (DEPLOY_CORE.md "Status light"):
 *   1 HANDBACK, flight controller not known disarmed   solid red       the radio has the sticks: not following you
 *   2 battery cap, battery landing or battery fault      red fast blink  2 Hz, 50 % duty
 *   3 IDLE / GROUNDED / HANDBACK, FC known disarmed      dim white       on the ground, nothing can spin
 *   4 HOLD / DESCEND / BLIND_LAND                        red slow pulse  2 s period
 *   5 a range sensor blind (front required, or rear fitted)      red slow pulse
 *   6 no command, or the last one older than the link timeout   red slow pulse
 *   7 GROUNDED with the FC armed, or the FC silent       red slow pulse
 *   8 the source's claim: PILOT white dashed, LOCKED steady target colour, UNSURE steady amber,
 *     SEARCHING / NONE soft white breathing; unknown codes amber. LOCKED that fails the FOLLOW-and-fresh test
 *     shows amber in FOLLOW (it was following, now unsure) and white breathing elsewhere (not following yet).
 * "Known disarmed" is a fresh MSP_STATUS that says disarmed (review FW-05): a stale one is not proof that nothing can
 * spin. The strip is optional (DECISIONS_2026-11-22.md); the firmware decides the same pattern without it and sends
 * it in telemetry.
 */
#ifndef PURSUIT_STATUS_LIGHT_H
#define PURSUIT_STATUS_LIGHT_H

#include <stdint.h>

#include "companion.h"
#include "pursuit_link.h"

/* A LOCKED claim older than this is not shown as LOCKED. The laptop sends at 30 Hz; 150 ms is four missed
 * packets, and equals the laptop pump's own staleness limit (vision/pursuit/link.py CommandPump). */
constexpr float LIGHT_FRESH_S = 0.15f;

/* Default target colour when the command's colour is 0,0,0: cyan. */
constexpr uint8_t LIGHT_DEFAULT_R = 0, LIGHT_DEFAULT_G = 255, LIGHT_DEFAULT_B = 255;

/* Strip current model: WS2812B-2020 datasheet, 12 mA per channel at full duty (SK6805-EC20 is lower).
 * The PWM budget below plus about 1 mA quiescent per LED puts the 10-LED strip at about 60 mA. */
constexpr float LIGHT_MA_PER_CHANNEL = 12.0f;
constexpr float LIGHT_BUDGET_MA = 50.0f;
constexpr uint8_t LIGHT_MAX_LEDS = 16;

struct LightInput {
    uint8_t mode;          /* CompanionMode */
    bool    have_cmd;      /* any valid command since boot */
    float   cmd_age_s;     /* since the last new valid command */
    uint8_t cmd_flags;     /* PURSUIT_FLAG_* of that command */
    uint8_t cmd_light;     /* PURSUIT_LIGHT_* of that command */
    uint8_t rgb[3];        /* its colour */
    bool    fc_alive;      /* Betaflight answered within 150 ms */
    bool    fc_armed;      /* Betaflight reports ARMED (fresh status) */
    bool    fc_disarmed;   /* Betaflight reports DISARMED (fresh status) */
    bool    tof_blind;     /* the front sensor (required) or a fitted rear sensor is not streaming */
    bool    batt_cap;      /* companion battery throttle cap active */
    bool    batt_land;     /* companion battery landing threshold crossed */
};

struct LightShow {
    uint8_t show;          /* PURSUIT_SHOW_* */
    uint8_t r, g, b;       /* base colour at full scale, before animation and the current cap */
};

LightShow light_for(const LightInput &in);

/* The companion's view, packed for light_for. */
LightInput light_input(const Companion &c, const CompanionInput &in);

/* Fills grb[3 * n] (WS2812 wire order G, R, B) for time t_ms. Returns the modelled strip current in mA (PWM only),
 * which never exceeds budget_ma: each pattern is scaled so its brightest frame fits. */
float light_render(const LightShow &s, uint32_t t_ms, uint8_t n, uint8_t *grb, float budget_ma = LIGHT_BUDGET_MA);

#endif
