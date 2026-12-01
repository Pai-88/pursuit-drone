function D = arch_fw_derived(C)
%ARCH_FW_DERIVED  Numbers computed from arch_fw_consts: rates of the 20 ms schedule and wire times of every frame.
%   Each field states its arithmetic here; the inputs are C fields with their file:line in C.src.
%   UART bytes are 10 bits on the wire (8N1, main_companion.cpp FC/FLOW/CAM.begin(..., SERIAL_8N1, ...)).

% ---- schedule (main_companion.cpp PERIOD_MS; fc_link.cpp poll(): t % 5, t % 25)
D.loop_hz      = 1000 / C.period_ms;                         % 50 Hz pass, also SET_RAW_RC, telemetry, light
D.status_hz    = D.loop_hz / C.poll_status_every;            % MSP_STATUS in the MULTIPLE poll every 5th tick
D.analog_hz    = D.loop_hz / C.poll_analog_every;            % MSP_ANALOG every 25th tick
D.readout_hz   = D.loop_hz / C.readout_div;                  % USB 'v' line every 10th pass
D.temp_hz      = 1000 / C.temp_period_ms;                    % chip temperature once a second
D.bf_serial_ms = 1000 / C.bf_serial_hz;                      % Betaflight serial task period, one MSP command per run
D.cmd_ms       = 1000 / C.cmd_send_hz;                       % laptop command period
D.range_ms     = 1000 / C.range_rate_hz;                     % 3901-L0X range period (about 30 Hz)
% Fallback when MSP_MULTIPLE_MSP is refused (fc_link.cpp poll(), one command per tick in rotation)
D.fb_analog_hz = D.loop_hz / C.poll_analog_every;                                  % t % 25 == 0
D.fb_status_hz = D.loop_hz / C.poll_status_every - D.fb_analog_hz;                 % t % 5 == 0, not % 25
D.fb_att_hz    = (D.loop_hz - D.loop_hz / C.poll_status_every) / 2;                % even t, the rest
D.fb_imu_hz    = D.fb_att_hz;                                                      % odd t, the rest

% ---- wire times
bit115 = 10 / C.fc_baud;                                      % s per byte at 115200 8N1
bitai  = 10 / C.uart_baud;                                    % s per byte at 460800 8N1
D.msp_v1_overhead = 6;                                        % msp.cpp msp_v1_encode: $ M dir len cmd ... ck
D.msp_v2_overhead = 9;                                        % msp.h: $ X dir flag cmd(2) size(2) ... crc
D.rc_bytes     = D.msp_v1_overhead + 2 * 4;                   % MSP_SET_RAW_RC, 4 channels u16 (main_companion.cpp)
D.poll_bytes   = D.msp_v1_overhead + [2 3 4];                 % MULTIPLE request: 2 ids, +STATUS, +ANALOG
D.reply_bytes  = D.msp_v1_overhead + (1 + 2 * C.att_fields) + (1 + 2 * C.imu_fields);  % ATTITUDE + RAW_IMU
D.reply_full_bytes = D.msp_v1_overhead + C.msp_multi_reply_full;                       % msp.h "about 70"
D.range_bytes  = D.msp_v2_overhead + 5;                       % MSP2_SENSOR_RANGEFINDER: u8 + i32 (msp.h)
D.flow_bytes   = D.msp_v2_overhead + 9;                       % MSP2_SENSOR_OPTIC_FLOW: u8 + i32 + i32 (msp.h)
D.uart_tel_bytes = C.uart_header + C.telem_bytes + C.uart_trailer;   % 44
D.uart_cmd_bytes = C.uart_header + C.cmd_bytes + C.uart_trailer;     % 40
D.rc_ms        = 1e3 * D.rc_bytes * bit115;
D.poll_ms      = 1e3 * D.poll_bytes * bit115;
D.reply_ms     = 1e3 * D.reply_bytes * bit115;
D.reply_full_ms = 1e3 * D.reply_full_bytes * bit115;
D.range_frame_ms = 1e3 * D.range_bytes * bit115;
D.flow_frame_ms  = 1e3 * D.flow_bytes * bit115;
D.uart_tel_ms  = 1e3 * D.uart_tel_bytes * bitai;
D.uart_cmd_ms  = 1e3 * D.uart_cmd_bytes * bitai;
D.rx_timeout_ms = 1e3 * C.flow_rx_timeout_symbols * bit115;   % receive callback after 2 idle symbols
% LED strip: RMT tick = clk_div / APB; a bit is T0H+T0L or T1H+T1L ticks; 24 bits per LED (led_strip_rmt.cpp)
tick_us = C.rmt_clk_div / C.rmt_apb_mhz;
D.led_bit_us   = tick_us * [C.rmt_t1h + C.rmt_t1l, C.rmt_t0h + C.rmt_t0l];
D.led_frame_us = 24 * C.n_leds * D.led_bit_us;
% Throttle and stick map (companion.cpp companion_throttle_us, sticks)
D.thr_us_max   = C.thr_us_min + C.thr_us_span;
D.takeoff_cap  = min(C.hover_seed + C.takeoff_over_hover, C.max_throttle);
end
