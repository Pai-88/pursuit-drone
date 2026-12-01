// Added 2026-11-18.
/* WS2812B-2020 / SK6805 strip on the ESP32-S3 RMT peripheral, non-blocking.
 *
 * led_strip_show() builds the RMT items (24 per LED for the 10 LEDs; the `v` readout shows the CPU time) and starts
 * the transmission; the RMT hardware then clocks the bits out on its own (10 x 24 bits of 45 or 46 ticks of 25 ns,
 * 270 to 276 us of wire time) while the loop
 * carries on. If the previous frame is somehow still on the wire it returns false and skips this frame rather than
 * wait: the control loop never blocks on the light. Arduino only (led_strip_rmt.cpp); the host build leaves it out.
 */
#ifndef PURSUIT_LED_STRIP_H
#define PURSUIT_LED_STRIP_H

#include <stdint.h>

bool led_strip_begin(int gpio, uint8_t n_leds);   /* false: no RMT channel, the strip stays dark */
bool led_strip_show(const uint8_t *grb);           /* grb[3 * n_leds]; false: not started, or previous frame busy */
uint32_t led_strip_skipped();                      /* frames skipped because the previous one was still sending */

#endif
