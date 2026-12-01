% ARCH_CV_LATENCY  docs/record/fig/arch_cv_latency.pdf and .png
%
%   vision/.venv/bin/python tools/figures/arch_cv/stage_timing.py      (measured stage times)
%   vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py       (writes data/arch_vision.json)
%   matlab -batch "run('tools/figures/arch_cv/arch_cv_latency.m')"
%
% The latency budget from the light reaching the camera to the DShot frame that carries the command, one row per
% term in time order, each bar starting where the one above ends (nominal values). A thin line runs on to the term's
% upper value. Colour and the last column say how each number is known: measured (on this laptop, through the
% pipeline's own Timings), set in code (or the Betaflight CLI file), estimated (arithmetic from frame timing and
% bus rates). Every number and its arithmetic is in arch_vision.json latency.terms. The requirement is VIS-03.

[S, D] = ac_init('arch_vision');
L = D.latency;
T = L.terms;
n = numel(T);
nom = [T.nominal_ms]';
up = [T.upper_ms]';
start = [0; cumsum(nom(1:end - 1))];
tag = string({T.tag})';
grp = string({T.group})';

labels = {'exposure, half of one field', 'analogue video link', 'USB receiver, one buffered frame', ...
          'capture, YUYV to BGR', 'frame health gate', 'person detector, YOLO11s', 'tracker, ByteTrack', ...
          'face stage, SCRFD and ArcFace', 'lock, one re-identification crop', 'target filter and follow law', ...
          'Wi-Fi, UDP one way', 'companion, wait for its 50 Hz pass', 'MSP SET_RAW_RC to Betaflight', ...
          'Betaflight to the DShot300 frame'};
keys = {'exposure', 'analogue', 'usb', 'capture', 'health', 'detect', 'track', 'face', 'lock', 'control', ...
        'wifi', 'companion', 'msp', 'betaflight'};
assert(isequal(keys, {T.key}), 'term order in arch_vision.json changed: update the labels');

W = 482; H = 318;
f = pf_figure(W / 72, H / 72);
axL = 158; axR = 346; axB = 50; axT = 284;                 % axes box in points
ax = pf_axes(f, [axL / W, axB / H, (axR - axL) / W, (axT - axB) / H]);
xl = [0 160];
gap = 0.7;                                                 % extra space between the groups, rows
row = zeros(n, 1);
y = 0;
for k = 1:n
    if k > 1 && grp(k) ~= grp(k - 1), y = y + gap; end
    y = y + 1;
    row(k) = y;
end
ytot = row(end) + 1 + gap + (0:2)';
ymax = ytot(end) + 0.6;
row = ymax - row; ytot = ymax - ytot;                      % first term at the top
xlim(ax, xl); ylim(ax, [0 ymax]);
ax.XGrid = 'on';
ax.YAxis.Visible = 'off';
xticks(ax, 0:20:160);
hb = 0.62;

col = containers.Map({'measured', 'set in code', 'estimated'}, {S.accent, S.dark, S.light});
txt = containers.Map({'measured', 'set in code', 'estimated'}, {S.accent, S.dark, S.mid});
minw = 0.55;                                               % ms: the smallest bar drawn, so a 0.07 ms term shows

% group separators
for k = 2:n
    if grp(k) ~= grp(k - 1)
        ys = (row(k - 1) + row(k)) / 2;
        plot(ax, xl, [ys ys], '-', 'Color', S.grid, 'LineWidth', 0.6);
    end
end
plot(ax, xl, [1 1] * (row(end) + ytot(1)) / 2, '-', 'Color', S.light, 'LineWidth', 0.6);

% code's video latency against the estimate
vid = L.video_latency_s_in_code_ms;
iv = find(grp == "video");
plot(ax, [vid vid], [row(iv(end)) - 0.5, ymax], ':', 'Color', S.ink, 'LineWidth', 0.9);
lab(ax, vid, ymax, {'video_latency_s', sprintf('in code, %g ms', vid)}, S.ink, 'right', 'bottom', 2, 2);

for k = 1:n
    x0 = start(k); x1 = x0 + max(nom(k), minw);
    c = col(char(tag(k)));
    p = rec_hbar(ax, row(k), x0, x1, hb, c);
    if tag(k) == "estimated", set(p, 'EdgeColor', S.mid, 'LineWidth', 0.5); end
    if up(k) > nom(k) + 1e-9
        xu = x0 + up(k);
        plot(ax, [x0 + nom(k), xu], row([k k]), '-', 'Color', S.mid, 'LineWidth', 0.8);
        plot(ax, [xu xu], row(k) + hb * 0.32 * [-1 1], '-', 'Color', S.mid, 'LineWidth', 0.8);
    end
end

% totals
tot = [L.total_nominal_ms; L.total_upper_ms; L.total_with_code_video_ms];
rec_hbar(ax, ytot(1), 0, tot(1), hb, S.ink);
rec_hbar(ax, ytot(2), 0, tot(2), hb, S.mid);
p = rec_hbar(ax, ytot(3), 0, tot(3), hb, 'w'); set(p, 'EdgeColor', S.dark, 'LineWidth', 0.8);

% requirement
req = L.requirement_ms;
plot(ax, [req req], [0 ymax], '--', 'Color', S.ink, 'LineWidth', 0.9);
pf_label(ax, req, ymax, sprintf('VIS-03, %g ms', req), S.ink, 'right', 'bottom', 2, 2);

% row names
ax.YTick = [];
names = [labels, {'light to motor command', 'every term at its upper value', 'the same, video at 35 ms as in code'}];
yy = [row; ytot];
for k = 1:numel(yy)
    lab(ax, xl(1), yy(k), names{k}, S.ink, 'right', 'middle', -6, 0);
end

% value columns
fmt = @(v) sprintf('%.*f', 1 + (v < 1), v);
cN = 30; cU = 34; cT = 70;                                 % points right of the axes
for k = 1:n
    pf_label(ax, xl(2), row(k), fmt(nom(k)), S.ink, 'right', 'middle', cN, 0);
    if up(k) > nom(k) + 1e-9
        pf_label(ax, xl(2), row(k), ['to ' fmt(up(k))], S.mid, 'left', 'middle', cU, 0);
    end
    pf_label(ax, xl(2), row(k), char(tag(k)), txt(char(tag(k))), 'left', 'middle', cT, 0);
end
for j = 1:3
    pf_label(ax, xl(2), ytot(j), fmt(tot(j)), S.ink, 'right', 'middle', cN, 0);
end
pf_label(ax, xl(2), ymax, 'ms', S.dark, 'right', 'bottom', cN, 2);
pf_label(ax, xl(2), ymax, 'upper', S.dark, 'left', 'bottom', cU, 2);
pf_label(ax, xl(2), ymax, 'basis', S.dark, 'left', 'bottom', cT, 2);
xlabel(ax, {'time from the light reaching the camera (ms)', ...
            'ground station stages measured on this laptop with public test photos'});

rec_export(f, 'arch_cv_latency');

function lab(ax, x, y, str, col, ha, va, dx_pt, dy_pt)
% Label at a data point offset by points, without the TeX interpreter (names with underscores stay as written).
S = pf_style();
old = ax.Units; ax.Units = 'points'; p = ax.Position; ax.Units = old;
x = x + dx_pt / p(3) * diff(ax.XLim);
y = y + dy_pt / p(4) * diff(ax.YLim);
text(ax, x, y, str, 'Color', col, 'HorizontalAlignment', ha, 'VerticalAlignment', va, 'FontName', S.font, ...
     'FontSize', S.fs, 'Interpreter', 'none', 'Clipping', 'off');
end
