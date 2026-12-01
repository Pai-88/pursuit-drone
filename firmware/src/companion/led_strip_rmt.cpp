// Added 2026-11-18.
/* RMT driver for the status-light strip (led_strip.h). ESP-IDF 4.4 legacy RMT driver, which is what Arduino core
 * 2.0.17 ships (platformio.ini pins the companion to espressif32@6.9.0, whose framework is that core). The driver is installed ONCE at boot; each frame is one non-blocking
 * rmt_write_items() call. (Adafruit NeoPixel on this core installs and removes the driver and waits for the end of
 * the frame on every show(), which is why it is not used here.)
 *
 * Timing: the RMT counts the 80 MHz APB clock divided by 2, 25 ns per tick. APB stays at 80 MHz at a 160 or 80 MHz
 * CPU clock, so setCpuFrequencyMhz() does not change these numbers. The WS2812-2020 V1.0 datasheet (the part on
 * the strip) gives T0H 220 to 380 ns and T1L 220 to 420 ns. Chosen:
 *   T0H 12 ticks = 300 ns   (centre of 220 to 380)
 *   T0L 34 ticks = 850 ns
 *   T1H 32 ticks = 800 ns
 *   T1L 13 ticks = 325 ns   (nearest tick to the 320 ns centre of 220 to 420)
 * The older WS2812B figures used before (T0H 400 ns, T1L 450 ns) sat outside both windows. The reset gap (over
 * 280 us low) is the idle time between frames, which are 20 ms apart.
 */
#if defined(ARDUINO)
#include "led_strip.h"

#include <driver/rmt.h>

#include "status_light.h"

namespace {
constexpr rmt_channel_t CH = RMT_CHANNEL_0;
constexpr uint16_t T0H = 12, T0L = 34, T1H = 32, T1L = 13;   /* 25 ns ticks: 300, 850, 800, 325 ns */
rmt_item32_t items[LIGHT_MAX_LEDS * 24];
uint8_t n = 0;
bool started = false;
uint32_t skipped = 0;
}

bool led_strip_begin(int gpio, uint8_t n_leds)
{
    n = n_leds > LIGHT_MAX_LEDS ? LIGHT_MAX_LEDS : n_leds;
    rmt_config_t cfg = RMT_DEFAULT_CONFIG_TX((gpio_num_t)gpio, CH);
    cfg.clk_div = 2;
    /* Two 48-word blocks: the driver refills from items[] every 48 bits (60 us) instead of every 24, which leaves
     * the refill interrupt plenty of slack beside Wi-Fi. Channel 1's memory is borrowed; nothing else uses RMT. */
    cfg.mem_block_num = 2;
    cfg.tx_config.idle_output_en = true;
    cfg.tx_config.idle_level = RMT_IDLE_LEVEL_LOW;
    if (rmt_config(&cfg) != ESP_OK) return false;
    if (rmt_driver_install(CH, 0, 0) != ESP_OK) return false;
    started = true;
    return true;
}

bool led_strip_show(const uint8_t *grb)
{
    if (!started || n == 0) return false;
    if (rmt_wait_tx_done(CH, 0) != ESP_OK) {   /* zero timeout: a poll, never a wait */
        skipped++;
        return false;
    }
    rmt_item32_t *it = items;
    for (uint8_t i = 0; i < 3u * n; ++i) {
        const uint8_t byte = grb[i];
        for (int b = 7; b >= 0; --b, ++it) {    /* MSB first */
            const bool one = (byte >> b) & 1u;
            it->level0 = 1;
            it->duration0 = one ? T1H : T0H;
            it->level1 = 0;
            it->duration1 = one ? T1L : T0L;
        }
    }
    return rmt_write_items(CH, items, 24 * n, false) == ESP_OK;
}

uint32_t led_strip_skipped() { return skipped; }
#endif
