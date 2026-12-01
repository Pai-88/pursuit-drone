function C = arch_fw_consts()
%ARCH_FW_CONSTS  Every number the arch_fw_* figures draw, read from the source files at draw time, never typed in.
%   C.<name> is the value; C.src.<name> is 'file:line' (repository-relative). Sources: the companion firmware
%   (firmware/src/companion, firmware/include, firmware/src/alt_hold.cpp), the Betaflight CLI file
%   (docs/deploy/betaflight_matrix1s.txt) and the laptop link settings (vision/pursuit/config.py).
%   A pattern that matches no line, or more than one, is an error: a figure is never drawn from a guess.
%   Derived numbers (wire times, rates) are computed in arch_fw_derived.m from these.
C = struct();
C.src = struct();

mc = 'firmware/src/companion/main_companion.cpp';
C = g(C, 'period_ms',        mc, 'constexpr uint32_t PERIOD_MS = (\d+);');
C = g(C, 'range_stale_ms',   mc, 'constexpr uint32_t RANGE_STALE_MS = (\d+);');
C = g(C, 'imu_stale_ms',     mc, 'constexpr uint32_t IMU_STALE_MS = (\d+);');
C = g(C, 'ai_rx_per_pass',   mc, 'constexpr size_t CAM_RX_PER_PASS = (\d+);');
C = g(C, 'n_leds',           mc, 'constexpr uint8_t N_LEDS = (\d+);');
C = g(C, 'cpu_mhz',          mc, 'constexpr uint32_t CPU_MHZ = (\d+);');
C = g(C, 'flow_rx_timeout_symbols', mc, 'constexpr uint8_t FLOW_RX_TIMEOUT_SYMBOLS = (\d+);');
C = g(C, 'fc_baud',          mc, 'FC\.begin\((\d+), SERIAL_8N1');
C = g(C, 'flow_baud',        mc, 'FLOW\.begin\((\d+), SERIAL_8N1');
C = g(C, 'ai_rx_buffer',     mc, 'CAM\.setRxBufferSize\((\d+)\);');
C = g(C, 'parked_ms',        mc, '\(now - s\.disarmed_since_ms\) > (\d+)');
C = g(C, 'status_fresh_ms',  mc, 'in\.fc_armed = s\.status_ok && s\.armed && \(now - s\.status_ms\) < (\d+);');
C = g(C, 'temp_period_ms',   mc, '\(uint32_t\)\(now - temp_ms\) < (\d+)u\) return;');
C = g(C, 'readout_div',      mc, '\+\+div >= (\d+)\)');
C = g(C, 'wifi_channel',     mc, 'WiFi\.softAP\(PURSUIT_AP_SSID, PURSUIT_AP_PASS, (\d+),');
C = g(C, 'wifi_dbm',         mc, 'WiFi\.setTxPower\(WIFI_POWER_(\d+_\d+)dBm\)', 1, @(s) str2double(strrep(s, '_', '.')));

fh = 'firmware/src/companion/fc_link.h';
C = g(C, 'fc_alive_ms',      fh, 'static constexpr uint32_t ALIVE_MS = (\d+);');
C = g(C, 'att_fresh_ms',     fh, 'static constexpr uint32_t ATTITUDE_FRESH_MS = (\d+);');
C = g(C, 'box_id_override',  fh, 'PERMANENT_ID_MSP_OVERRIDE = (\d+);');
fc = 'firmware/src/companion/fc_link.cpp';
C = g(C, 'poll_status_every', fc, 'if \(t % (\d+) == 0\) req_\[n_req_\+\+\] = MSP_STATUS;');
C = g(C, 'poll_analog_every', fc, 'if \(t % (\d+) == 0\) req_\[n_req_\+\+\] = MSP_ANALOG;');
C = g(C, 'poll_boxids_every', fc, 'if \(!boxes_done_ && t % (\d+) == 0\) \{');
C = g(C, 'multi_max_errors', fc, 'constexpr uint8_t MULTI_MAX_ERRORS = (\d+);');
C = g(C, 'box_max_errors',   fc, 'constexpr uint8_t BOX_MAX_ERRORS = (\d+);');

mh = 'firmware/src/companion/msp.h';
C = g(C, 'msp_status',       mh, 'MSP_STATUS     = (\d+);');
C = g(C, 'msp_raw_imu',      mh, 'MSP_RAW_IMU    = (\d+);');
C = g(C, 'msp_attitude',     mh, 'MSP_ATTITUDE   = (\d+);');
C = g(C, 'msp_analog',       mh, 'MSP_ANALOG     = (\d+);');
C = g(C, 'msp_boxids',       mh, 'MSP_BOXIDS     = (\d+);');
C = g(C, 'msp_set_raw_rc',   mh, 'MSP_SET_RAW_RC = (\d+);');
C = g(C, 'msp_multiple',     mh, 'MSP_MULTIPLE_MSP = (\d+);');
C = g(C, 'msp_max_payload',  mh, 'MSP_MAX_PAYLOAD = (\d+);');
C = g(C, 'msp_multi_reply_full', mh, 'is about (\d+) \*/');
% Payload sizes stated in msp.h's id comments: ATTITUDE three int16, RAW_IMU acc[3] gyro[3] mag[3] as int16.
C = g(C, 'att_fields',       mh, 'MSP_ATTITUDE   = \d+;  /\* (int16) roll, pitch \(0\.1 deg\), int16 yaw \(deg\)', 1, @(s) 3);
C = g(C, 'imu_fields',       mh, 'MSP_RAW_IMU    = \d+;  /\* (int16) acc\[3\] RAW sensor counts \(NOT 512 per g\), gyro\[3\] deg/s, mag\[3\]', 1, @(s) 9);

pl = 'firmware/include/pursuit_link.h';
C = g(C, 'link_timeout_ms',  pl, '#define PURSUIT_LINK_TIMEOUT_MS\s+(\d+)u');
C = g(C, 'cmd_port',         pl, '#define PURSUIT_CMD_PORT\s+(\d+)u');
C = g(C, 'telem_port',       pl, '#define PURSUIT_TELEM_PORT\s+(\d+)u');
C = g(C, 'cmd_bytes',        pl, 'sizeof\(pursuit_cmd_t\)\s+== (\d+),');
C = g(C, 'telem_bytes',      pl, 'sizeof\(pursuit_telem_t\) == (\d+),');
C = g(C, 'protocol_version', pl, '#define PURSUIT_PROTOCOL_VERSION\s+(\d+)u');

uf = 'firmware/src/companion/uart_frame.h';
C = g(C, 'uart_baud',        uf, 'constexpr uint32_t UART_BAUD = (\d+);');
C = g(C, 'uart_header',      uf, 'constexpr size_t   UART_HEADER = (\d+);');
C = g(C, 'uart_trailer',     uf, 'constexpr size_t   UART_TRAILER = (\d+);');

sa = 'firmware/src/companion/source_arbiter.h';
C = g(C, 'arb_qualify_ms',   sa, 'constexpr uint32_t ARB_QUALIFY_MS = (\d+);');

io = 'firmware/src/companion/companion_io.h';
C = g(C, 'seq_silence_ms',   io, 'uint32_t silence_ms = (\d+);');
C = g(C, 'flow_max_gap_us',  io, 'uint32_t max_gap_us = (\d+);');
C = g(C, 'stall_periods',    io, 'if \(\(int32_t\)\(now - next\) > \(int32_t\)\((\d+) \* period\)\)');

lp = 'firmware/src/companion/link_policy.cpp';
C = g(C, 'll_hold_s',        lp, 'constexpr float HOLD_S = ([\d.]+)f;');
C = g(C, 'll_low_m',         lp, 'constexpr float LOW_HEIGHT_M = ([\d.]+)f;');

ch = 'firmware/src/companion/companion.h';
for f = {'angle_limit_deg', 'yaw_rate_full_dps', 'max_cmd_angle_deg', 'max_cmd_yaw_dps', 'hover_seed', 'tof_max_m', ...
         'alt_ceiling_m', 'land_height_m', 'land_dwell_s', 'ground_vz_ms', 'ground_dwell_s', 'ground_max_h', ...
         'max_throttle', 'max_tilt_for_range_deg', 'takeoff_ramp_per_s', 'takeoff_over_hover', 'takeoff_valid_m', ...
         'takeoff_timeout_s', 'takeoff_max_tilt_deg', 'handover_bleed_per_s', 'flown_avg_tau_s', 'blind_below_m', ...
         'blind_land_s', 'range_loss_sink_thr', 'range_loss_sink_s', 'failsafe_land_s', 'failsafe_land_noflow_s', ...
         'hold_kp_deg_per_ms', 'hold_max_deg', 'kf_reseed_after_s', 'kf_reject_max', 'vbat_cap_v', 'vbat_land_v', ...
         'vbat_hold_s'}
    C = g(C, f{1}, ch, ['float\s+' f{1} '\s*=\s*([\d.]+)f;']);
end
C = g(C, 'boot_latched',     ch, 'bool\s+boot_latched\s+=\s+(true|false);', 1, @(s) double(strcmp(s, 'true')));

cc = 'firmware/src/companion/companion.cpp';
C = g(C, 'thr_us_zero',      cc, 'if \(!\(thr > 0\.0f\)\) return (\d+);');
C = g(C, 'thr_us_min',       cc, 'lroundf\(([\d.]+)f \+ [\d.]+f \* clampf\(thr');
C = g(C, 'thr_us_span',      cc, 'lroundf\([\d.]+f \+ ([\d.]+)f \* clampf\(thr');
C = g(C, 'stick_centre_us',  cc, 'ch\[0\] = us\(([\d.]+)f, [\d.]+f, roll_deg');
C = g(C, 'stick_half_us',    cc, 'ch\[0\] = us\([\d.]+f, ([\d.]+)f, roll_deg');
C = g(C, 'air_min_throttle', cc, 'a\.min_throttle = ([\d.]+)f;');
C = g(C, 'batt_cap_over_hover', cc, 'thr = fminf\(thr, alt_\.hover_effective\(\) \+ ([\d.]+)f\);');
C = g(C, 'kf_reject_tau_s',  cc, 'const float a = 1\.0f - expf\(-since_range_s_ / ([\d.]+)f\);');

eh = 'firmware/src/companion/estimator.h';
C = g(C, 'kf_accel_sigma',   eh, 'float accel_sigma = ([\d.]+)f;');
C = g(C, 'kf_range_sigma',   eh, 'float range_sigma = ([\d.]+)f;');
C = g(C, 'kf_gate',          eh, 'float gate = ([\d.]+)f;');
C = g(C, 'kf_step_n',        eh, 'int   step_n = (\d+);');
C = g(C, 'kf_step_agree_m',  eh, 'float step_agree_m = ([\d.]+)f;');
C = g(C, 'kf_reseat_jump_m', eh, 'float reseat_jump_m = ([\d.]+)f;');
C = g(C, 'kf_reseat_vz_max', eh, 'float reseat_vz_max = ([\d.]+)f;');
C = g(C, 'flow_lpf_hz',      eh, 'float lpf_hz = ([\d.]+)f;');
C = g(C, 'flow_min_quality', eh, 'uint8_t min_quality = (\d+);');
C = g(C, 'flow_min_h',       eh, 'float min_h = ([\d.]+)f, max_h = [\d.]+f;');
C = g(C, 'flow_max_h',       eh, 'float min_h = [\d.]+f, max_h = ([\d.]+)f;');
C = g(C, 'flow_max_age_s',   eh, 'float max_age_s = ([\d.]+)f;');
C = g(C, 'acc_window_s',     eh, 'float window_s = ([\d.]+)f;');
C = g(C, 'acc_still_dps',    eh, 'float still_dps = ([\d.]+)f;');

ah = 'firmware/src/alt_hold.cpp';
C = g(C, 'ah_kp',            ah, 'c\.kp = ([\d.]+)f;');
C = g(C, 'ah_ki',            ah, 'c\.ki = ([\d.]+)f;');
C = g(C, 'ah_kd',            ah, 'c\.kd = ([\d.]+)f;');
C = g(C, 'ah_i_limit',       ah, 'c\.i_limit = ([\d.]+)f;');
C = g(C, 'ah_max_climb',     ah, 'c\.max_climb_ms = ([\d.]+)f;');
C = g(C, 'ah_learn_hz',      ah, 'c\.hover_learn_hz = ([\d.]+)f;');

sh = 'firmware/src/companion/status_light.h';
C = g(C, 'light_fresh_s',    sh, 'constexpr float LIGHT_FRESH_S = ([\d.]+)f;');
C = g(C, 'light_budget_ma',  sh, 'constexpr float LIGHT_BUDGET_MA = ([\d.]+)f;');

lr = 'firmware/src/companion/led_strip_rmt.cpp';
C = g(C, 'rmt_clk_div',      lr, 'cfg\.clk_div = (\d+);');
C = g(C, 'rmt_t0h',          lr, 'constexpr uint16_t T0H = (\d+), T0L = \d+, T1H = \d+, T1L = \d+;');
C = g(C, 'rmt_t0l',          lr, 'constexpr uint16_t T0H = \d+, T0L = (\d+), T1H = \d+, T1L = \d+;');
C = g(C, 'rmt_t1h',          lr, 'constexpr uint16_t T0H = \d+, T0L = \d+, T1H = (\d+), T1L = \d+;');
C = g(C, 'rmt_t1l',          lr, 'constexpr uint16_t T0H = \d+, T0L = \d+, T1H = \d+, T1L = (\d+);');
C = g(C, 'rmt_apb_mhz',      lr, 'the RMT counts the (\d+) MHz APB clock divided by');

es = 'firmware/src/companion/estimator.h';
C = g(C, 'range_rate_hz',    es, 'the 3901-L0X reports at about (\d+) Hz, the loop runs at');

bf = 'docs/deploy/betaflight_matrix1s.txt';
C = g(C, 'bf_serial_hz',     bf, '^set serial_update_rate_hz = (\d+)');
C = g(C, 'bf_msp_baud',      bf, '^serial UART1 1 (\d+) ');
C = g(C, 'bf_override_mask', bf, '^set msp_override_channels_mask = (\d+)');
C = g(C, 'bf_angle_limit',   bf, '^set angle_limit = (\d+)');
C = g(C, 'bf_yaw_rc_rate',   bf, '^set yaw_rc_rate = (\d+)');
C = g(C, 'bf_pid_denom',     bf, '^set pid_process_denom = (\d+)');
C = g(C, 'bf_msp_fresh_ms',  ch, 'if these frames stop for (\d+) ms, channels 1 to 4 return to the pilot');

vc = 'vision/pursuit/config.py';
C = g(C, 'cmd_send_hz',      vc, '^\s+send_hz: float = ([\d.]+)');
C = g(C, 'laptop_timeout_ms', vc, '^\s+timeout_ms: int = (\d+)');
C = g(C, 'laptop_cmd_port',  vc, '^\s+port: int = (\d+)');
C = g(C, 'laptop_telem_port', vc, '^\s+telem_port: int = (\d+)');
end

% ---------------------------------------------------------------------------------------------------------------------
function C = g(C, name, rel, pat, tok_i, conv)
% One value: the line of file rel that matches pat (exactly one line), its tok_i-th capture group, converted.
if nargin < 5, tok_i = 1; end
if nargin < 6, conv = @str2double; end
persistent cache
if isempty(cache), cache = containers.Map(); end
if ~isKey(cache, rel)
    p = fullfile(pf_root(), rel);
    if ~isfile(p), error('arch_fw_consts:file', 'missing source file %s', rel); end
    cache(rel) = splitlines(string(fileread(p)));
end
L = cache(rel);
hit = find(~cellfun(@isempty, regexp(cellstr(L), pat, 'once')));
if numel(hit) ~= 1
    error('arch_fw_consts:match', '%s: pattern for %s matched %d lines in %s', name, name, numel(hit), rel);
end
t = regexp(char(L(hit)), pat, 'tokens', 'once');
v = conv(t{tok_i});
if ~isfinite(v), error('arch_fw_consts:value', '%s: no number in "%s"', name, strtrim(L(hit))); end
C.(name) = v;
C.src.(name) = sprintf('%s:%d', rel, hit);
end
