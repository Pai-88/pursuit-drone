function arch_fw_timing()
%ARCH_FW_TIMING  docs/record/fig/arch_fw_timing.{pdf,png}: one 20 ms companion pass to scale, and the multi-rate
%   schedule over 500 ms, from the firmware's constants (arch_fw_consts, arch_fw_derived).
%   Top: what is on each wire during one pass. Frame lengths are the code's (msp.cpp, uart_frame.h, pursuit_link.h,
%   led_strip_rmt.cpp), at the code's baud rates; Betaflight's serial task runs at serial_update_rate_hz and takes
%   one MSP command per run (betaflight_matrix1s.txt). Where an event has no fixed phase (the serial task, a range or
%   flow frame, a command), it is drawn at one example time and says so.
%   Bottom: which pass does what, from fc_link.cpp poll() (t % 5, t % 25) and main_companion.cpp loop().
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));
C = arch_fw_consts();
D = arch_fw_derived(C);
S = pf_style();
us = char(181);
g = @(v) sprintf('%g', v);
f2 = @(v) sprintf('%.2f', v);

W = 483; H = 470;
f = pf_figure(W / 72, H / 72);
xl = 150;                                                    % pt: left edge of both plots (row names to its left)
xr = 10;                                                     % pt: right margin
fs = S.fs; fsS = 7.5;
out = S.accent; inn = S.dark; aux = S.mid;

% =========================================================================== top: one pass, to scale
P = C.period_ms;
hb = 0.3;                                                    % bar half height, rows
ax = axes(f, 'Units', 'points', 'Position', [xl 262 W - xl - xr 192], 'Color', 'w');
hold(ax, 'on');
xlim(ax, [0 P + 2.5]); ylim(ax, [0.45 9.55]);
set(ax, 'YDir', 'reverse', 'YTick', [], 'XTick', 0:2:P + 2, 'TickDir', 'out', 'Box', 'off', 'FontName', S.font, ...
    'FontSize', fs, 'XColor', S.ink, 'YColor', 'none', 'LineWidth', 0.6, 'Layer', 'top', 'Clipping', 'off');
xlabel(ax, 'time from the start of a pass (ms)', 'FontSize', fs, 'Color', S.ink);
rows = {'companion core', 'UART1 to Betaflight', sprintf('Betaflight serial task, %g Hz', C.bf_serial_hz), ...
        'UART1 from Betaflight', 'UART2 to vision board', 'Wi-Fi to ground station', 'LED strip (RMT)', ...
        'UART0 from 3901-L0X', 'commands in'};
for k = 1:numel(rows)
    text(ax, -0.35, k, rows{k}, 'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', 'FontName', S.font, ...
         'FontSize', fs, 'Color', S.ink, 'Clipping', 'off', 'Interpreter', 'none');
end
plot(ax, [P P], [0.45 9.55], ':', 'Color', aux, 'LineWidth', 0.7);

% pass work: under 1 ms (DEPLOY_CORE.md estimate; the firmware measures it as `work` in the v readout)
tw = 1.0;
bar(ax, 1, 0, tw, S.ink, hb); bar(ax, 1, P, tw, S.ink, hb);
lab(ax, tw + 0.3, 1, sprintf('read the last replies, step, write; asleep to the %g ms tick', P), S.ink, fsS);
% MSP out: SET_RAW_RC then the poll, written back to back after the step
t0 = 0.55;
t1 = t0 + D.rc_ms; t2 = t1 + D.poll_ms(1);
bar(ax, 2, t0, D.rc_ms, out, hb); bar(ax, 2, t1, D.poll_ms(1), out, hb, 0.45);
lab(ax, t2 + 0.3, 2, sprintf('SET_RAW_RC %d B, %s ms; poll %d to %d B', D.rc_bytes, f2(D.rc_ms), ...
    D.poll_bytes(1), D.poll_bytes(end)), out, fsS);
% Betaflight serial task: one MSP command per run, every 1/serial_update_rate_hz (example phase)
ph = 0.4; tk = ph:D.bf_serial_ms:P + 2.5;
for t = tk
    plot(ax, [t t], 3 + [0 0.26], '-', 'Color', aux, 'LineWidth', 0.8);
end
i_rc = find(tk >= t1, 1); i_po = i_rc + 1;                   % first run after each frame, one command per run
plot(ax, tk(i_rc), 3 + 0.13, 'o', 'MarkerSize', 3.4, 'MarkerFaceColor', out, 'MarkerEdgeColor', out);
plot(ax, tk(i_po), 3 + 0.13, 'o', 'MarkerSize', 3.4, 'MarkerFaceColor', inn, 'MarkerEdgeColor', inn);
lab(ax, tk(i_rc) - 0.25, 3 - 0.06, sprintf('one MSP command per run, every %g ms: SET_RAW_RC, then the poll', ...
    D.bf_serial_ms), aux, fsS, 'bottom');
% reply: ATTITUDE + RAW_IMU every pass; with STATUS and ANALOG about 76 B
tr = tk(i_po) + 0.1;
bar(ax, 4, tr, D.reply_ms, inn, hb);
bar(ax, 4, tr + D.reply_ms, D.reply_full_ms - D.reply_ms, inn, hb, 0.3);
lab(ax, tr + D.reply_full_ms + 0.3, 4, sprintf('reply %d B; %d B with STATUS', D.reply_bytes, D.reply_full_bytes), inn, fsS);
arrow(ax, [tr + D.reply_ms, 4 + hb + 0.08], [P - 0.05, 4 + hb + 0.08], inn);
% telemetry, last in the pass
tt = 0.95;
bar(ax, 5, tt, D.uart_tel_ms, out, hb);
lab(ax, tt + D.uart_tel_ms + 0.3, 5, sprintf('telemetry frame %d B, %s ms at %d baud', D.uart_tel_bytes, ...
    f2(D.uart_tel_ms), C.uart_baud), out, fsS);
plot(ax, tt, 6, 'v', 'MarkerSize', 4, 'MarkerFaceColor', out, 'MarkerEdgeColor', out);
lab(ax, tt + 0.4, 6, sprintf('pursuit_telem_t %d B to UDP %d', C.telem_bytes, C.telem_port), out, fsS);
% LED strip: 24 bits per LED, T0 or T1 RMT ticks each
tl = 0.8;
bar(ax, 7, tl, D.led_frame_us(2) / 1000, out, hb);
lab(ax, tl + D.led_frame_us(2) / 1000 + 0.3, 7, sprintf('%d LEDs x 24 bits, %.0f to %.0f %ss, sent by the RMT', ...
    C.n_leds, D.led_frame_us(1), D.led_frame_us(2), us), out, fsS);
% 3901-L0X frames at their own times; the receive callback stamps each 2 symbols after its burst ends
trg = 3.0; tfl = 9.8;
bar(ax, 8, trg, D.range_frame_ms, inn, hb);
bar(ax, 8, tfl, D.flow_frame_ms, inn, hb, 0.45);
plot(ax, trg + D.range_frame_ms + D.rx_timeout_ms, 8 - hb - 0.1, 'v', 'MarkerSize', 3.2, 'MarkerFaceColor', inn, ...
     'MarkerEdgeColor', inn);
lab(ax, trg + D.range_frame_ms + 0.45, 8, sprintf('range %d B', D.range_bytes), inn, fsS);
lab(ax, trg + D.range_frame_ms + D.rx_timeout_ms + 0.35, 8 - hb - 0.12, ...
    'stamped on arrival', inn, fsS - 0.5);
lab(ax, tfl + D.flow_frame_ms + 0.3, 8, sprintf('flow %d B (example times)', D.flow_bytes), inn, fsS);
% a command: held in the socket or UART buffer until the next pass reads it
tc = 13.0;
plot(ax, tc, 9, 'v', 'MarkerSize', 4, 'MarkerFaceColor', inn, 'MarkerEdgeColor', inn);
arrow(ax, [tc + 0.25, 9], [P - 0.1, 9], inn);
lab(ax, tc - 0.4, 9, sprintf('%g Hz, any phase; read by the next pass', C.cmd_send_hz), inn, fsS, 'middle', 'right');

% =========================================================================== bottom: 500 ms schedule
Tz = 500;
bx = axes(f, 'Units', 'points', 'Position', [xl 34 W - xl - xr 196], 'Color', 'w');
hold(bx, 'on');
xlim(bx, [0 Tz + 6]); ylim(bx, [0.4 11.6]);
set(bx, 'YDir', 'reverse', 'YTick', [], 'XTick', 0:100:Tz, 'TickDir', 'out', 'Box', 'off', 'FontName', S.font, ...
    'FontSize', fs, 'XColor', S.ink, 'YColor', 'none', 'LineWidth', 0.6, 'Layer', 'top', 'Clipping', 'off');
xlabel(bx, 'time (ms)', 'FontSize', fs, 'Color', S.ink);
pass = 0:P:Tz;
sch = {
 sprintf('pass, %g Hz', D.loop_hz),                         pass,                               S.ink
 sprintf('SET_RAW_RC, %g Hz', D.loop_hz),                   pass,                               out
 sprintf('poll ATTITUDE, RAW_IMU, %g Hz', D.loop_hz),       pass,                               out
 sprintf('poll STATUS, %g Hz', D.status_hz),                0:P * C.poll_status_every:Tz,       out
 sprintf('poll ANALOG (vbat), %g Hz', D.analog_hz),         0:P * C.poll_analog_every:Tz,       out
 sprintf('telemetry UDP and UART2, %g Hz', D.loop_hz),      pass,                               out
 sprintf('status light, %g Hz', D.loop_hz),                 pass,                               out
 sprintf('commands in, %g Hz', C.cmd_send_hz),              13:D.cmd_ms:Tz,                     inn
 sprintf('range in, about %g Hz', C.range_rate_hz),         3:D.range_ms:Tz,                    inn
 sprintf('chip temperature, %g Hz', D.temp_hz),             0,                                  aux
 sprintf('USB line, %g Hz while on', D.readout_hz),         0:P * C.readout_div:Tz,             aux
};
for k = 1:size(sch, 1)
    text(bx, -6, k, sch{k, 1}, 'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', 'FontName', S.font, ...
         'FontSize', fs, 'Color', S.ink, 'Clipping', 'off', 'Interpreter', 'none');
    plot(bx, [0 Tz + 6], [k k], '-', 'Color', S.grid, 'LineWidth', 0.5);
    for t = sch{k, 2}
        plot(bx, [t t], k + [-0.3 0.3], '-', 'Color', sch{k, 3}, 'LineWidth', 1.1);
    end
end
tight_pdf_png(f, 'arch_fw_timing');
end

% ================================================================================================== helpers ==
function bar(ax, row, t0, dt, col, h, alpha)
if nargin < 7, alpha = 1; end
patch(ax, t0 + [0 dt dt 0], row + h * [-1 -1 1 1], col, 'EdgeColor', 'none', 'FaceAlpha', alpha);
end

function lab(ax, x, y, str, col, fs, va, ha)
if nargin < 7, va = 'middle'; end
if nargin < 8, ha = 'left'; end
S = pf_style();
text(ax, x, y, str, 'HorizontalAlignment', ha, 'VerticalAlignment', va, 'FontName', S.font, 'FontSize', fs, ...
     'Color', col, 'Interpreter', 'none', 'Clipping', 'off');
end

function arrow(ax, p, q, col, Lh)
% Straight line p -> q with a small head, sized in points so it is the same on both axes.
if nargin < 5, Lh = 4.5; end
plot(ax, [p(1) q(1)], [p(2) q(2)], '-', 'Color', col, 'LineWidth', 0.6);
old = ax.Units; ax.Units = 'points'; pos = ax.Position; ax.Units = old;
sx = pos(3) / diff(ax.XLim); sy = pos(4) / diff(ax.YLim);     % pt per data unit
d = ([q(1) - p(1), q(2) - p(2)] .* [sx sy]); d = d / norm(d);
n = [-d(2) d(1)];
tip = q; base = [q(1) - Lh * d(1) / sx, q(2) - Lh * d(2) / sy];
w = 1.8;
P = [tip; base + w * n ./ [sx sy]; base - w * n ./ [sx sy]];
patch(ax, P(:, 1), P(:, 2), col, 'EdgeColor', 'none');
end

function tight_pdf_png(f, name)
base = fullfile(pf_root(), 'docs', 'record', 'fig', name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white', 'Padding', 'figure');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white', 'Padding', 'figure');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
