/* The time-of-flight sensors' hardware half (tof_hw.cpp, Arduino only): ST's drivers, the I2C bus and a task on core 0.
 *
 * Wiring (XIAO ESP32-S3; FRONTIER_2026-11-21.md section 2.3):
 *   D5  GPIO6  I2C SCL, 400 kHz      D10 GPIO9  I2C SDA    (the only pins left free beside D0 and D2)
 *   D0  GPIO1  rear VL53L1X XSHUT, optional. Not a strapping pin, so a module that pulls it up is harmless at reset
 *              (D2 must not be pulled up). The sensor task pulls it low, finds the rear on the bus
 *              (tof_boot.h) and leaves it low unless a rear was found, in which case it is released (high impedance,
 *              the module's pull-up raises it) once the front is off the shared address. It is never driven high.
 *   3V3 to both modules from the XIAO's regulator; leads under 8 cm.
 * Front: VL53L5CX at 0x29 (the default, 0x52 in ST's 8-bit form); moved to 0x30 when a rear sensor is fitted, because
 * the VL53L1X also starts at 0x29; the rear then moves to 0x31, so nothing runs at 0x29. 4x4 continuous ranging at TofConfig::front_hz (30 Hz), the driver's other settings
 * left at their defaults (the conditions of the datasheet's range table, tof.h), outputs limited to the distance, the
 * target status, the number of targets and the ambient rate (platformio.ini VL53L5CX_DISABLE_*): 192 bytes a frame
 * (calc from the driver's block sizes; 576 in 8x8), about 5 ms of each 33 ms frame at 400 kHz in the library's 32-byte
 * reads (calc).
 * Rear: VL53L1X short distance mode, 50 ms budget, 66 ms period.
 *
 * The task polls both sensors, copies each new result into a TofRaw under a lock, counts bus errors, and after a run
 * of failures clears the bus (nine SCL pulses) and starts both sensors again; meanwhile no new frames arrive, so the
 * loop sees the front go blind within 80 ms and the rear within 100 ms (TofConfig). The loop never touches the I2C bus.
 */
#ifndef PURSUIT_COMPANION_TOF_HW_H
#define PURSUIT_COMPANION_TOF_HW_H

#include <stdint.h>

#include "tof.h"
#include "tof_boot.h"

constexpr int TOF_PIN_SCL = 6;          /* D5 */
constexpr int TOF_PIN_SDA = 9;          /* D10 */
constexpr int TOF_PIN_REAR_XSHUT = 1;   /* D0 */
constexpr uint32_t TOF_I2C_HZ = 400000;

/* Drive strength of the two I2C pads, set after every Wire.begin() (circuit 9, docs/record/notes/electrical.md). The
 * ESP32-S3's default, 2, drives SCL at the VL53L5CX to -0.78 to -0.89 V through the lead's inductance (sim), past the
 * sensor's -0.5 V absolute minimum (spec, DS13754 Table 9). At 0, with the 2 kOhm pull-ups at the XIAO, the line stays
 * at 0.20 to 0.37 V at the module, and its low level is 0.22 to 0.40 V (sim). Strength 1 also clears, at -0.07 V
 * or higher, but with 1.5 times the driver resistance to spare where 0 has 3 times. Strengths 0 to 2 are estimates. */
constexpr uint8_t TOF_I2C_DRIVE = 0;

/* Puts both I2C pads at TOF_I2C_DRIVE through set(gpio, level): gpio_set_drive_capability on the XIAO, a recorder in
 * the host tests. */
inline void tof_i2c_apply_drive(void (*set)(int gpio, uint8_t level))
{
    set(TOF_PIN_SCL, TOF_I2C_DRIVE);
    set(TOF_PIN_SDA, TOF_I2C_DRIVE);
}

/* Starts the task on core 0 (it initialises the sensors itself: the VL53L5CX firmware upload takes a few seconds at
 * 400 kHz). The front runs 4x4 (TOF_FRONT_ZONES); front_hz 1 to 60 (UM2884 Table 2, 4x4). */
void tof_hw_begin(uint8_t front_hz);
/* The newest raw results. */
void tof_hw_snapshot(TofRaw &out);
/* A line of text about what was found at boot (for USB); nullptr until the sensors have been started. */
const char *tof_hw_boot_report();

#endif
