#pragma once
#include <stdint.h>

/* Which ICM-4268x is on the board, and what FS_SEL means on it.
 *
 * Rev E.1 (2026-10-19): the ICM-42688-P went out of stock at every Western
 * distributor, so the Aisler-built board carries the pin- and
 * register-compatible wide-range ICM-42686-P; the rev A board still has a
 * 42688. The two differ in WHO_AM_I and in the FS_SEL table, which on the
 * 42686 is shifted one step wider. This header is the whole of that
 * difference, kept free of Arduino so the host tests can pin it down.
 *
 * Sources: ICM-42688-P datasheet DS-000347 (GYRO_CONFIG0 / ACCEL_CONFIG0,
 * WHO_AM_I 0x47) and ICM-42686-P datasheet DS-000348 (WHO_AM_I 0x44,
 * gyro FS_SEL 0 = +/-4000 dps, accel FS_SEL 0 = +/-32 g). */
namespace imu_part {

constexpr uint8_t WHOAMI_42688P = 0x47;
constexpr uint8_t WHOAMI_42686P = 0x44;

constexpr bool known(uint8_t whoami)
{
    return whoami == WHOAMI_42688P || whoami == WHOAMI_42686P;
}

/* FS_SEL value that gives +/-2000 dps and +/-16 g on this part: the full
 * scale the control loop was designed around (16.4 LSB/dps, 2048 LSB/g). */
constexpr uint8_t fs_sel_for(uint8_t whoami)
{
    return whoami == WHOAMI_42686P ? 1u : 0u;
}

/* Datasheet FS tables, so a test can prove fs_sel_for() lands on the same
 * physical range for both parts. 42688: FS_SEL 0..7 = 2000, 1000, 500,
 * 250, 125, 62.5, 31.25, 15.625 dps; accel 0..3 = 16, 8, 4, 2 g.
 * 42686: 0..7 = 4000, 2000, 1000, 500, 250, 125, 62.5, 31.25 dps;
 * accel 0..4 = 32, 16, 8, 4, 2 g. Each step halves the previous. */
constexpr float gyro_full_scale_dps(uint8_t whoami, uint8_t fs_sel)
{
    return (whoami == WHOAMI_42686P ? 4000.0f : 2000.0f) / (float)(1u << fs_sel);
}
constexpr float accel_full_scale_g(uint8_t whoami, uint8_t fs_sel)
{
    return (whoami == WHOAMI_42686P ? 32.0f : 16.0f) / (float)(1u << fs_sel);
}

/* GYRO_CONFIG0 / ACCEL_CONFIG0 byte: FS_SEL in [7:5], ODR in [3:0]. */
constexpr uint8_t ODR_1KHZ = 0x06;
constexpr uint8_t config_byte(uint8_t whoami)
{
    return (uint8_t)((fs_sel_for(whoami) << 5) | ODR_1KHZ);
}

}  /* namespace imu_part */
