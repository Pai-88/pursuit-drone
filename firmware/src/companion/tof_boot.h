/* Which range sensors are on the bus: the boot sequence that finds an optional rear VL53L1X without either sensor ever
 * answering at the other's address. Free of Arduino headers: host-tested in test/test_tof. tof_hw.cpp runs it once, in
 * the sensor task, before any sensor is started.
 *
 * Both parts wake at 0x29. The old detection read the rear's XSHUT pin with the 45 kOhm pull-down. A Pololu 3415 pulls
 * XSHUT to 2.8 V through 47 kOhm and 1 kOhm, so the pin sat at 1.35 V (calc), under the 2.475 V VIH: not detected, the
 * rear left running, and both at 0x29 (docs/review/REAR_SENSOR_STUDY_2026-11-30.md section 5). Nothing here reads a
 * level or depends on a module's resistors:
 *   1. XSHUT low: a fitted rear is in reset. What answers now is the front (0x30 if it was moved earlier this power-up).
 *   2. Move the front to 0x30, only its address register, no firmware load. Go on only if 0x30 answers and 0x29 does not.
 *   3. Release XSHUT (high impedance) and look for a VL53L1X model ID at 0x29, the only part that can be there.
 *   4. XSHUT low again; 0x29 must fall silent, or the line does not control the part that answered.
 *   5. Put the front back at 0x29 if step 2 moved it. The start (tof_hw.cpp) is then the same as it always was: the
 *      front first, alone; the rear released after the front has been moved to 0x30.
 * Any doubt ends with the rear held in reset and reported as not fitted: the aircraft never backs away. No front: the
 * rear is never released, because a front that wakes late would wake at 0x29. After the start the rear is moved to 0x31,
 * so nothing runs at 0x29 and a front that resets in flight wakes there alone.
 */
#ifndef PURSUIT_COMPANION_TOF_BOOT_H
#define PURSUIT_COMPANION_TOF_BOOT_H

#include <stdint.h>

constexpr uint8_t TOF_ADDR_DEFAULT = 0x29;
constexpr uint8_t TOF_ADDR_FRONT_MOVED = 0x30;
constexpr uint8_t TOF_ADDR_REAR_MOVED = 0x31;
constexpr uint16_t TOF_REAR_MODEL_ID = 0xEACC;      /* VL53L1X register 0x010F (the Pololu driver checks the same) */

/* The bus and the one pin, as tof_hw.cpp has them; a model of both in the host tests. */
class TofBootIo {
public:
    virtual ~TofBootIo() {}
    virtual void rear_hold(bool off) = 0;                      /* XSHUT: true low, false high impedance; never high */
    virtual void wait_ms(uint32_t ms) = 0;
    virtual bool probe(uint8_t addr) = 0;                      /* something acknowledges addr */
    virtual void front_move(uint8_t from, uint8_t to) = 0;     /* VL53L5CX address register only */
    virtual uint16_t rear_model_id(uint8_t addr) = 0;          /* 0 on a bus error */
};

constexpr uint32_t TOF_XSHUT_LOW_MS = 10;
constexpr uint32_t TOF_REAR_BOOT_MS = 5;                       /* VL53L1X boot is 1.2 ms maximum */
constexpr int TOF_REAR_TRIES = 4;

inline bool tof_rear_detect(TofBootIo &io)
{
    io.rear_hold(true);
    io.wait_ms(TOF_XSHUT_LOW_MS);
    const bool at_moved = io.probe(TOF_ADDR_FRONT_MOVED);
    const bool at_default = io.probe(TOF_ADDR_DEFAULT);
    if (at_moved && at_default) return false;                  /* two parts with the rear held: not ours to control */
    if (!at_moved && !at_default) return false;                /* no front */
    if (at_default) {
        io.front_move(TOF_ADDR_DEFAULT, TOF_ADDR_FRONT_MOVED);
        /* not moved: the front is where it was and the rear stays held; something left at 0x29: not controlled */
        if (!io.probe(TOF_ADDR_FRONT_MOVED) || io.probe(TOF_ADDR_DEFAULT)) return false;
    }
    io.rear_hold(false);
    bool found = false;
    for (int i = 0; i < TOF_REAR_TRIES && !found; ++i) {
        io.wait_ms(TOF_REAR_BOOT_MS);
        found = io.probe(TOF_ADDR_DEFAULT) && io.rear_model_id(TOF_ADDR_DEFAULT) == TOF_REAR_MODEL_ID;
    }
    io.rear_hold(true);
    io.wait_ms(TOF_XSHUT_LOW_MS);
    if (io.probe(TOF_ADDR_DEFAULT)) return false;              /* XSHUT did not put it out: the front stays at 0x30 */
    if (at_default) io.front_move(TOF_ADDR_FRONT_MOVED, TOF_ADDR_DEFAULT);
    return found;
}

/* Every start and restart: release the rear only when it is fitted, the front answers at 0x30 and nothing does at 0x29. */
inline bool tof_rear_release(TofBootIo &io, bool fitted)
{
    if (!fitted || !io.probe(TOF_ADDR_FRONT_MOVED) || io.probe(TOF_ADDR_DEFAULT)) return false;
    io.rear_hold(false);
    io.wait_ms(TOF_REAR_BOOT_MS);
    return true;
}

#endif
