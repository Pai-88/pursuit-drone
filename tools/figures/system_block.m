% SYSTEM_BLOCK  docs/media/system_block.png and .svg: the current system.
%
%   matlab -batch "run('tools/figures/system_block.m')"
%
% Deployment core of 2026-11-17 (docs/deploy/DEPLOY_CORE.md): Betaflight AIO
% flies the aircraft, the XIAO ESP32-S3 companion flies height and follow
% setpoints through MSP override, detection and identity run on the ground.
% Interface names and rates are the ones in firmware/src/companion/
% main_companion.cpp and vision/pursuit/config.py. Plain boxes, no data.

S = pf_style();
W = 14.2; H = 7.4;                          % drawing size, inches
f = pf_figure(W, H);
ax = axes(f, 'Position', [0 0 1 1]);
hold(ax, 'on'); axis(ax, 'off');
set(ax, 'XLim', [0 W], 'YLim', [0 H], 'DataAspectRatio', [1 1 1]);

fsT = 9.5;                                   % block name
fsS = 7.8;                                   % block detail
fsL = 7.8;                                   % link label

% --------------------------------------------------------------- regions --
region(ax, [0.15 0.15 3.55 7.05], 'ground station', S);
region(ax, [4.95 0.15 14.05 7.05], 'aircraft', S);
xg = (3.55 + 4.95) / 2;                      % labels of links that cross the gap

% ---------------------------------------------------------------- blocks --
%           x0    y0    w     h
rRx   = [0.40  5.85  2.95  0.95];
rPC   = [0.40  2.00  2.95  2.10];
rTx   = [0.40  0.40  2.95  0.95];
rVtx  = [5.90  5.85  2.70  0.95];
rCam  = [9.80  5.85  2.30  0.95];
rFlow = [5.10  4.45  1.95  0.85];
rV2   = [7.30  4.45  2.10  0.85];
rXiao = [5.10  2.00  3.50  1.80];
rAio  = [9.75  2.00  2.40  1.80];
rMot  = [12.95 2.45  0.85  0.90];

box(ax, rRx, '5.8 GHz USB receiver', {'analog video in, UVC out'}, S, fsT, fsS, '-');
box(ax, rPC, 'laptop or Raspberry Pi 5', ...
    {'detect: YOLO11, person class', 'track: multi-object + Kalman', ...
     'identity: ArcFace face match', 'control: follow setpoints'}, S, fsT, fsS, '-');
box(ax, rTx, 'ELRS 2.4 GHz transmitter', {'pilot, Radiomaster T8L'}, S, fsT, fsS, '-');
box(ax, rVtx, '5.8 GHz video transmitter', {'on the AIO, 25 mW, OSD'}, S, fsT, fsS, '-');
box(ax, rCam, 'camera', {'BetaFPV C04, analog'}, S, fsT, fsS, '-');
box(ax, rFlow, 'MATEK 3901-L0X', {'optical flow + range'}, S, fsT, fsS, '-');
box(ax, rV2, 'onboard vision board', {'optional'}, S, fsT, fsS, '--');
box(ax, rXiao, 'XIAO ESP32-S3 companion', ...
    {'safety: link loss, handback, landing', 'height Kalman filter [h, v_z], 50 Hz', ...
     'flow ground velocity, position hold', 'status light, 10 x WS2812B'}, S, fsT, fsS, '-');
box(ax, rAio, 'Betaflight AIO', ...
    {'BetaFPV Matrix 1S, STM32G473', 'Betaflight 2026.6.2', ...
     'angle + rate loops, ESC, ELRS rx'}, S, fsT, fsS, '-');
box(ax, rMot, '4 motors', {'brushless'}, S, fsT, fsS, '-');

% ----------------------------------------------------------------- links --
yv = rRx(2) + rRx(4) / 2;
link(ax, [rCam(1) rVtx(1) + rVtx(3)], [yv yv], S);
lab(ax, mean([rCam(1) rVtx(1) + rVtx(3)]), yv, 'analog video', 'above', fsL, S);
link(ax, [rVtx(1) rRx(1) + rRx(3)], [yv yv], S);
lab(ax, xg, yv, {'5.8 GHz', 'analog FM'}, 'above', fsL, S);

xc = rRx(1) + rRx(3) / 2;
link(ax, [xc xc], [rRx(2) rPC(2) + rPC(4)], S);
lab(ax, xc, mean([rRx(2) rPC(2) + rPC(4)]), 'USB (UVC)', 'right', fsL, S);

% Wi-Fi: commands up, telemetry back
y1 = rXiao(2) + 1.20; y2 = rXiao(2) + 0.55;
link(ax, [rPC(1) + rPC(3) rXiao(1)], [y1 y1], S);
lab(ax, xg, y1, {'Wi-Fi UDP 14550', 'commands, 30 Hz'}, 'above', fsL, S);
link(ax, [rXiao(1) rPC(1) + rPC(3)], [y2 y2], S);
lab(ax, xg, y2, {'UDP 14551', 'telemetry'}, 'below', fsL, S);

% MSP to the flight controller, replies back
link(ax, [rXiao(1) + rXiao(3) rAio(1)], [y1 y1], S);
lab(ax, mean([rXiao(1) + rXiao(3) rAio(1)]), y1, {'MSP v1, UART', '115200, 50 Hz'}, 'above', fsL, S);
link(ax, [rAio(1) rXiao(1) + rXiao(3)], [y2 y2], S);
lab(ax, mean([rXiao(1) + rXiao(3) rAio(1)]), y2, {'attitude, IMU,', 'arm state'}, 'below', fsL, S);

% flight controller to motors
ym = rMot(2) + rMot(4) / 2;
link(ax, [rAio(1) + rAio(3) rMot(1)], [ym ym], S);
lab(ax, mean([rAio(1) + rAio(3) rMot(1)]), ym, {'DShot300', 'bidir.'}, 'above', fsL, S);

% sensors into the companion
xf = rFlow(1) + 0.55;
link(ax, [xf xf], [rFlow(2) rXiao(2) + rXiao(4)], S);
lab(ax, xf, mean([rFlow(2) rXiao(2) + rXiao(4)]), {'MSP v2, UART', '115200, 30 Hz'}, 'right', fsL, S);
xv = rV2(1) + 0.55;
link2(ax, [xv xv], [rV2(2) rXiao(2) + rXiao(4)], S, '--');
lab(ax, xv, mean([rV2(2) rXiao(2) + rXiao(4)]), {'UART 460800', 'commands, 30 Hz'}, 'right', fsL, S);

% pilot radio into the flight controller
yt = rTx(2) + rTx(4) / 2; xa = rAio(1) + rAio(3) / 2;
plot(ax, [rTx(1) + rTx(3) xa], [yt yt], '-', 'Color', S.ink, 'LineWidth', 0.7);
link(ax, [xa xa], [yt rAio(2)], S);
lab(ax, mean([rTx(1) + rTx(3) xa]), yt, 'ELRS 2.4 GHz: arm, disarm, MSP override switch', 'above', fsL, S);

% ---------------------------------------------------------------- export --
out = fullfile(pf_root(), 'docs', 'media', 'system_block');
exportgraphics(f, [out '.png'], 'Resolution', 200, 'BackgroundColor', 'white');
try
    exportgraphics(f, [out '.svg'], 'ContentType', 'vector', 'BackgroundColor', 'white');
catch
    print(f, [out '.svg'], '-dsvg', '-vector');
end
close(f);
fprintf('wrote %s.png and .svg\n', out);

% ======================================================= local functions ==
function region(ax, xy, name, S)
% Faint dashed outline grouping the blocks on one side of the radio links.
rectangle(ax, 'Position', [xy(1) xy(2) xy(3) - xy(1) xy(4) - xy(2)], ...
          'EdgeColor', S.light, 'LineStyle', '--', 'LineWidth', 0.6);
text(ax, xy(1) + 0.12, xy(4) - 0.05, name, 'Color', S.mid, ...
     'FontName', S.font, 'FontSize', 8, 'VerticalAlignment', 'top');
end

function box(ax, r, name, lines, S, fsT, fsS, ls)
% Plain rectangle; name on the first line, details below in grey.
rectangle(ax, 'Position', r, 'EdgeColor', S.ink, 'LineWidth', 0.7, ...
          'LineStyle', ls, 'FaceColor', 'w');
pt = 1 / 72;                                  % one point, in inches
nT = 1.35 * fsT * pt; nS = 1.30 * fsS * pt;
hTot = nT + numel(lines) * nS;
y = r(2) + r(4) / 2 + hTot / 2;
text(ax, r(1) + r(3) / 2, y - nT / 2, name, 'Color', S.ink, 'FontName', S.font, ...
     'FontSize', fsT, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle');
y = y - nT;
for k = 1:numel(lines)
    text(ax, r(1) + r(3) / 2, y - nS / 2, lines{k}, 'Color', S.dark, ...
         'FontName', S.font, 'FontSize', fsS, 'HorizontalAlignment', 'center', ...
         'VerticalAlignment', 'middle', 'Interpreter', 'none');
    y = y - nS;
end
end

function link(ax, x, y, S)
link2(ax, x, y, S, '-');
end

function link2(ax, x, y, S, ls)
% Straight arrow from (x(1), y(1)) to (x(2), y(2)), small filled head.
plot(ax, x, y, ls, 'Color', S.ink, 'LineWidth', 0.7);
d = [x(2) - x(1), y(2) - y(1)]; d = d / norm(d); n = [-d(2) d(1)];
L = 0.11; Wd = 0.045;
tip = [x(2) y(2)]; base = tip - L * d;
P = [tip; base + Wd * n; base - Wd * n];
patch(ax, P(:, 1), P(:, 2), S.ink, 'EdgeColor', 'none');
end

function lab(ax, x, y, str, where, fs, S)
% Link label beside its line, never on it.
off = 0.07;
switch where
    case 'above', va = 'bottom'; ha = 'center'; y = y + off;
    case 'below', va = 'top';    ha = 'center'; y = y - off;
    case 'right', va = 'middle'; ha = 'left';   x = x + off;
end
text(ax, x, y, str, 'Color', S.dark, 'FontName', S.font, 'FontSize', fs, ...
     'HorizontalAlignment', ha, 'VerticalAlignment', va, 'Interpreter', 'none');
end
