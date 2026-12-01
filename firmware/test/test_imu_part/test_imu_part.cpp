/* The ICM-42686-P substitution (rev E.1) is three facts: which WHO_AM_I
 * values are accepted, which FS_SEL each part needs, and that the chosen
 * FS_SEL means the SAME physical full scale on both, so the LSB scaling the
 * rest of the firmware assumes is unchanged. Pin all three. */
#include <unity.h>
#include <initializer_list>
#include "icm42688_part.h"

using namespace imu_part;

void setUp() {}
void tearDown() {}

void test_both_parts_are_accepted_and_nothing_else_is()
{
    TEST_ASSERT_TRUE(known(0x47));
    TEST_ASSERT_TRUE(known(0x44));
    TEST_ASSERT_FALSE(known(0x00));   /* bus with no pull-ups reads 0x00 */
    TEST_ASSERT_FALSE(known(0xFF));   /* or 0xFF */
    TEST_ASSERT_FALSE(known(0x67));   /* ICM-42670-P: different register map */
    TEST_ASSERT_FALSE(known(0xDB));   /* ICM-42688-V: not qualified */
}

void test_fs_sel_lands_on_2000dps_16g_for_both_parts()
{
    TEST_ASSERT_EQUAL_UINT8(0, fs_sel_for(WHOAMI_42688P));
    TEST_ASSERT_EQUAL_UINT8(1, fs_sel_for(WHOAMI_42686P));
    for (uint8_t w : {WHOAMI_42688P, WHOAMI_42686P}) {
        TEST_ASSERT_EQUAL_FLOAT(2000.0f, gyro_full_scale_dps(w, fs_sel_for(w)));
        TEST_ASSERT_EQUAL_FLOAT(16.0f,  accel_full_scale_g(w, fs_sel_for(w)));
    }
}

void test_the_42686_at_fs_sel_0_would_have_halved_every_reading()
{
    /* The failure this guards against: leave FS_SEL at 0 on a 42686 and the
     * gyro reads 8.2 LSB/dps instead of 16.4, so every rate the PIDs see is
     * half the truth and the loop gains are effectively doubled. */
    TEST_ASSERT_EQUAL_FLOAT(4000.0f, gyro_full_scale_dps(WHOAMI_42686P, 0));
    TEST_ASSERT_EQUAL_FLOAT(32.0f,   accel_full_scale_g(WHOAMI_42686P, 0));
}

void test_config_bytes()
{
    TEST_ASSERT_EQUAL_HEX8(0x06, config_byte(WHOAMI_42688P));   /* FS_SEL 0, 1 kHz */
    TEST_ASSERT_EQUAL_HEX8(0x26, config_byte(WHOAMI_42686P));   /* FS_SEL 1, 1 kHz */
}

int main(int, char **)
{
    UNITY_BEGIN();
    RUN_TEST(test_both_parts_are_accepted_and_nothing_else_is);
    RUN_TEST(test_fs_sel_lands_on_2000dps_16g_for_both_parts);
    RUN_TEST(test_the_42686_at_fs_sel_0_would_have_halved_every_reading);
    RUN_TEST(test_config_bytes);
    return UNITY_END();
}
