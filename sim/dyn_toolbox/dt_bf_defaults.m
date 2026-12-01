function cfg = dt_bf_defaults(sensor)
%DT_BF_DEFAULTS  Filter settings of docs/deploy/betaflight_matrix1s.txt on Betaflight 2026.6.2.
%   The CLI file sets no gyro or D-term filter, so every value is the firmware default, read from the 2026.6.2
%   source (sensors/gyro.c, gyro.h, pg/rpm_filter.c, pg/dyn_notch.c, flight/pid.c, pid.h,
%   drivers/accgyro/accgyro_spi_icm426xx.c, accgyro_spi_bmi270.c, accgyro/gyro_sync.c). The CLI file sets
%   dshot_bidir ON and motor_poles 12, which arm the RPM filter.
if nargin < 1, sensor = 'ICM42688P'; end
cfg.sensor = sensor;
switch sensor
    case 'ICM42688P'                 % DS-000347 rev 1.6: AAF second order; UI filter group delay 0.2 ms at 8 kHz
        cfg.fs_gyro = 8000;
        cfg.hw_lpf = 'NORMAL';
        cfg.hw_fc_hz = 258;
        cfg.hw_delay_s = 0.2e-3;
    case 'BMI270'                    % OSR4 at 3.2 kHz, about 750 / 4 Hz (Bosch forum figures, est)
        cfg.fs_gyro = 3200;
        cfg.hw_lpf = 'NORMAL';
        cfg.hw_fc_hz = 187.5;
        cfg.hw_delay_s = 0;
end
cfg.pid_denom = 1;                   % DEFAULT_PID_PROCESS_DENOM, flight/pid.c
cfg.throttle = 0.775;                % hover, curve a (see dt_params)
cfg.f1_hz = 458 * ones(1, 4);        % 1/rev of each motor at hover (see dt_params)
cfg.gyro_lpf2_hz = 500;
cfg.gyro_lpf1_dyn = [250 500];
cfg.gyro_lpf1_expo = 5;
cfg.rpm_harmonics = 3;
cfg.rpm_weights = [1 1 1];
cfg.rpm_q = 5.0;                     % rpm_filter_q 500
cfg.rpm_min_hz = 100;
cfg.rpm_fade_hz = 50;
cfg.static_notch = zeros(0, 2);
cfg.dyn_q = 3.0;                     % dyn_notch_q 300
cfg.dyn_notch_hz = [183.33 350 516.67]; % count 3, the start positions (p + 0.5) (600 - 100) / 3 + 100
cfg.dterm_lpf1_dyn = [75 150];
cfg.dterm_lpf1_expo = 5;
cfg.dterm_lpf2_hz = 150;
end
