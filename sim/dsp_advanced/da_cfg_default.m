function c = da_cfg_default()
%DA_CFG_DEFAULT  Betaflight 2026.6.2 filter defaults, by CLI name.
%   The deployed CLI file sets no gyro or D-term filter, so these are the firmware values:
%   sensors/gyro.c (gyro), flight/pid.c (D term), pg/rpm_filter.c, pg/dyn_notch.c at tag 2026.6.2.
c.gyro_hardware_lpf = 'NORMAL';
c.gyro_lpf1_type = 'PT1';
c.gyro_lpf1_static_hz = 250;
c.gyro_lpf1_dyn_min_hz = 250;
c.gyro_lpf1_dyn_max_hz = 500;
c.gyro_lpf1_dyn_expo = 5;
c.gyro_lpf2_type = 'PT1';
c.gyro_lpf2_static_hz = 500;
c.gyro_notch1_hz = 0;
c.gyro_notch1_cutoff = 0;
c.gyro_notch2_hz = 0;
c.gyro_notch2_cutoff = 0;
c.rpm_filter_harmonics = 3;
c.rpm_filter_weights = [100 100 100];
c.rpm_filter_q = 500;
c.rpm_filter_min_hz = 100;
c.rpm_filter_fade_range_hz = 50;
c.rpm_filter_lpf_hz = 150;
c.dyn_notch_count = 3;
c.dyn_notch_q = 300;
c.dyn_notch_min_hz = 100;
c.dyn_notch_max_hz = 600;
c.dterm_lpf1_type = 'PT1';
c.dterm_lpf1_static_hz = 75;
c.dterm_lpf1_dyn_min_hz = 75;
c.dterm_lpf1_dyn_max_hz = 150;
c.dterm_lpf1_dyn_expo = 5;
c.dterm_lpf2_type = 'PT1';
c.dterm_lpf2_static_hz = 150;
c.dterm_notch_hz = 0;
c.dterm_notch_cutoff = 0;
end
