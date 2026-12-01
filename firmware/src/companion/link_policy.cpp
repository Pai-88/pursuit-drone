/* What the aircraft does when the command source goes quiet.
 * Added 2026-11-17 at the owner's request; rule 1 changed 2026-11-22 (review FW-01, SAF-R01).
 *
 * Called every 20 ms once the link has been lost (PURSUIT_LINK_TIMEOUT_MS,
 * 400 ms, after the last valid command). lost_s counts from that moment.
 *
 *   LL_HOLD      level, hold the height it had when the link dropped
 *   LL_DESCEND   level, fly the altitude hold down to the floor, then GROUNDED
 *   LL_HANDBACK  no usable height: Companion::step lands blind on the range-loss path (sink below hover, then the
 *                ramp to zero) while Betaflight answers, and goes silent only when Betaflight does not answer
 *                (then 300 ms later Betaflight gives roll, pitch, throttle and yaw back to the pilot's sticks)
 *
 * Whatever is returned, the companion never replays the last command:
 * roll, pitch and yaw go to zero the moment the link is declared lost.
 *
 * Policy:
 *   1. No usable height: LL_HANDBACK, which the companion turns into the blind range-loss landing whenever the
 *      flight controller is still in control. Neither HOLD nor DESCEND can work blind, and the pilot's throttle stick
 *      does not centre: one invalid range frame during a dropout used to hand the aircraft to that stick (FW-01).
 *   2. Already near the floor: DESCEND at once. Holding 15 cm up gains
 *      nothing and keeps the props spinning beside someone's feet.
 *   3. Otherwise HOLD for HOLD_S. Indoor dropouts of a second or two are
 *      common; HOLD rides them out, and FOLLOW resumes on its own when valid
 *      packets return (HOLD is not latched).
 *   4. After HOLD_S: DESCEND. A link gone this long is not a dropout. Landing
 *      needs no pilot input, so it does not depend on where the throttle
 *      stick happens to be, which is the weakness of HANDBACK.
 *      GROUNDED then latches: only the pilot's ARM cycle takes off again.
 *
 * Worst case from the 1.0 m ceiling: 0.4 s timeout + 2.0 s hold + 1.7 s
 * descent at the altitude hold's 0.6 m/s slew + the landing tail (0.3 s under 0.05 m, or 1.0 s of ground contact and
 * the 0.8 s ramp) = about 5 s to touchdown (4.9 s in the flight simulation), inside
 * the 3 m standoff of a level, hovering aircraft.
 */
#include "companion.h"

namespace {
constexpr float HOLD_S = 2.0f;          /* dropout ride-through */
constexpr float LOW_HEIGHT_M = 0.15f;   /* below this, just land */
}

LinkLossAction link_loss_policy(float lost_s, bool height_valid, float height_m)
{
    if (!height_valid) return LL_HANDBACK;
    if (height_m < LOW_HEIGHT_M) return LL_DESCEND;
    if (lost_s < HOLD_S) return LL_HOLD;
    return LL_DESCEND;
}

float link_loss_hold_s() { return HOLD_S; }
