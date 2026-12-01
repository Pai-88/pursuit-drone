function tb_figs()
%TB_FIGS  The study's figures, docs/record/fig/trk_tb_*.pdf and .png, in the record's plain light style.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(fullfile(root, 'tools', 'figures'));
E = [tb_summary('eval70'); tb_summary('evalL')];
X = tb_summary('sens');
q = load(fullfile(here, 'out', 'trace.mat'));
z = load(fullfile(here, 'out', 'zone_map.mat'));
P = tb_params();
fig_scene(P, q);
fig_zones(P, z.R);
fig_rules(E);
fig_filters(E);
fig_latency(E);
fig_crossing(E);
fig_timeline(P, q);
fig_sens(X);
end

% ---------------------------------------------------------------------- helpers
function v = val(T, name, col)
v = T.(col)(T.name == name);
if isempty(v), v = NaN; end
end

function ax = dotaxes(f, pos, labels, showlabels)
S = pf_style();
ax = pf_axes(f, pos);
n = numel(labels);
set(ax, 'YDir', 'reverse', 'YLim', [0.4 n + 0.6], 'YTick', 1:n, 'YColor', S.ink);
if showlabels, set(ax, 'YTickLabel', labels); else, set(ax, 'YTickLabel', []); end
ax.XGrid = 'on';
end

% ------------------------------------------------------------------- the room
function fig_scene(P, q)
S = pf_style();
f = pf_figure(5.6, 4.6);
ax = pf_axes(f, [0.10 0.11 0.86 0.85]);
Tr = q.S;
plot(ax, [0 5 5 0 0], [0 0 6 6 0], '-', 'Color', S.ink, 'LineWidth', 1.0);
plot(ax, Tr.p1(:, 2), Tr.p1(:, 1), '-', 'Color', S.ink, 'LineWidth', S.lw);
plot(ax, q.Y{1}.y, q.Y{1}.x, '--', 'Color', S.mid, 'LineWidth', 1.0);
plot(ax, q.Y{2}.y, q.Y{2}.x, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, Tr.p2(2), Tr.p2(1), 'o', 'MarkerSize', 7, 'MarkerFaceColor', S.dark, 'MarkerEdgeColor', 'none');
plot(ax, Tr.a0(2), Tr.a0(1), 's', 'MarkerSize', 6, 'MarkerFaceColor', S.accent, 'MarkerEdgeColor', 'none');
ev = [Tr.t_w1, Tr.t_w1_end, Tr.t_x1e, Tr.t_x2e, Tr.t_w4e];
lb = {'starts walking', 'stops, turns 90 deg', 'crouches here', 'turns back', 'last stop'};
al = {'left', 'left', 'right', 'center', 'right'};
va = {'middle', 'bottom', 'top', 'bottom', 'bottom'};
dx = [6 5 2 0 -2];  dy = [0 4 -6 5 5];
ev(3) = Tr.t_c0;  ev(4) = Tr.t_x2e;
for i = 1:5
    k = find(Tr.t >= ev(i), 1);
    plot(ax, Tr.p1(k, 2), Tr.p1(k, 1), 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', S.ink, 'MarkerEdgeColor', 'none');
    pf_label(ax, Tr.p1(k, 2), Tr.p1(k, 1), lb{i}, S.ink, al{i}, va{i}, dx(i), dy(i));
end
axis(ax, 'equal');
xlim(ax, [-0.1 5.1]);  ylim(ax, [-0.1 6.1]);
xlabel(ax, 'east (m)');  ylabel(ax, 'north (m)');
pf_label(ax, Tr.p2(2), Tr.p2(1), 'second person', S.dark, 'left', 'middle', 6, 0);
pf_label(ax, Tr.a0(2), Tr.a0(1), 'aircraft start', S.accent, 'left', 'middle', 6, 0);
pf_label(ax, 2.05, 2.55, 'aircraft, camera gate', S.accent, 'left', 'middle', 4, 0);
pf_label(ax, 1.12, 2.3, 'as written', S.mid, 'right', 'middle', -3, 0);
tb_export(f, 'trk_tb_scene');
end

% --------------------------------------------------------------- the 4x4 zones
function fig_zones(P, Z)
S = pf_style();
G = tb_tof_setup(P);
C = P.cam;
f = pf_figure(6.5, 3.9);
ax = pf_axes(f, [0.055 0.13 0.25 0.82]);
Rbc = tb_rot_bc(C.tilt_deg);
[Rwb, ~] = tb_rot_wb(0, 0);
Q = tb_person(P, [3 0], 0, 1.75, 0);
[~, ~, ~, bt] = tb_detect(P, [0 0 -C.height], Rbc' * 0 + Rwb * Rbc, Q, zeros(1, 4), 0, 0);
b = bt(1, :);
h = b(4) - b(2);
patch(ax, [b(1) b(3) b(3) b(1)], [b(2) b(2) b(4) b(4)], S.grid, 'EdgeColor', S.dark, 'LineWidth', 0.8);
patch(ax, [b(1) b(3) b(3) b(1)], b(2) + h * [0.15 0.15 0.70 0.70], S.light, 'EdgeColor', 'none');
for i = 1:G.nz
    r = G.foot(i, :);
    plot(ax, r([1 2 2 1 1]), r([3 3 4 4 3]), '-', 'Color', S.accent, 'LineWidth', 0.7);
    plot(ax, G.px(i, 1), G.px(i, 2), '.', 'Color', S.accent, 'MarkerSize', 5);
end
plot(ax, [0 C.W C.W 0 0], [0 0 C.H C.H 0], '-', 'Color', S.ink, 'LineWidth', 0.8);
set(ax, 'YDir', 'reverse', 'DataAspectRatio', [1 1 1]);
xlim(ax, [-30 C.W + 30]);  ylim(ax, [-8 C.H + 8]);
xlabel(ax, 'detector input (px)');
pf_label(ax, (b(1) + b(3)) / 2, b(2), 'person at 3 m', S.ink, 'center', 'bottom', 0, 3);

ax2 = pf_axes(f, [0.43 0.13 0.43 0.82]);
imagesc(ax2, Z.ranges, 1:numel(Z.rhos), 100 * Z.person);
colormap(ax2, [linspace(1, S.accent(1), 64)', linspace(1, S.accent(2), 64)', linspace(1, S.accent(3), 64)']);
clim(ax2, [0 100]);
set(ax2, 'YDir', 'normal', 'Layer', 'top');
contour(ax2, Z.ranges, 1:numel(Z.rhos), 100 * Z.person, [50 50], 'Color', S.ink, 'LineWidth', 0.8);
tk = [0.12 0.17 0.25 0.35 0.50 0.70];
yt = interp1(log(Z.rhos), 1:numel(Z.rhos), log(tk));
set(ax2, 'YTick', yt, 'YTickLabel', compose('%.2f', tk));
xlim(ax2, [min(Z.ranges) max(Z.ranges)]);  ylim(ax2, [1 numel(Z.rhos)]);
plot(ax2, [3 3], [1 numel(Z.rhos)], '--', 'Color', S.ink, 'LineWidth', 0.9);
pf_label(ax2, 3, 1, '3 m standoff', S.ink, 'left', 'bottom', 3, 3);
pf_label(ax2, 2.58, interp1(log(Z.rhos), 1:numel(Z.rhos), log(0.60)), '50 %', S.ink, 'left', 'middle', 4, 0);
xlabel(ax2, 'range to the person (m), wall 1 m behind');
ylabel(ax2, 'clothes reflectance at 940 nm');
cb = colorbar(ax2, 'Position', [0.885 0.13 0.018 0.82], 'TickDirection', 'out', 'Box', 'off');
cb.Label.String = 'zone returns on the person (%)';
cb.FontName = S.font;  cb.FontSize = S.fs;  cb.Color = S.ink;  cb.Label.Color = S.ink;
tb_export(f, 'trk_tb_zones');
end

% -------------------------------------------------------------- the range rules
function fig_rules(E)
S = pf_style();
nm = ["kf0_box_70", "kf0_asis_70", "kf0_camera_70", "kf0_camrule_70", "kf0_gated_70", "kfR_gated_70"];
lb = {'box height only', 'ToF fusion as written', 'ground plane, as written', 'camera rule, no ToF', ...
      'camera gate on the ToF', 'gate, retuned filter'};
f = pf_figure(6.5, 3.0);
a1 = dotaxes(f, [0.245 0.16 0.35 0.80], lb, true);
a2 = dotaxes(f, [0.635 0.16 0.34 0.80], lb, false);
plot(a1, 100 * [0.9 0.9], [0.4 6.6], '--', 'Color', S.mid, 'LineWidth', 0.8);
plot(a2, [2 2], [0.4 6.6], '--', 'Color', S.mid, 'LineWidth', 0.8);
for i = 1:numel(nm)
    c = S.dark;  if i >= 5, c = S.accent; end
    plot(a1, 100 * [val(E, nm(i), 'band_p05'), val(E, nm(i), 'band')], [i i], '-', 'Color', c, 'LineWidth', 1.0);
    plot(a1, 100 * val(E, nm(i), 'band'), i, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'none');
    plot(a1, 100 * val(E, nm(i), 'band_p05'), i, '|', 'MarkerSize', 6, 'Color', c);
    plot(a2, [val(E, nm(i), 'rmin_min'), val(E, nm(i), 'rmin_p05')], [i i], '-', 'Color', c, 'LineWidth', 1.0);
    plot(a2, val(E, nm(i), 'rmin_p05'), i, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'none');
    plot(a2, val(E, nm(i), 'rmin_min'), i, '|', 'MarkerSize', 6, 'Color', c);
end
xlim(a1, [0 100]);  xlim(a2, [0 3]);
xlabel(a1, 'time in band (%): mean, worst 5 %');
xlabel(a2, 'closest approach (m): 5th pct, minimum');
tb_export(f, 'trk_tb_rules');
end

% -------------------------------------------------------------------- filters
function fig_filters(E)
S = pf_style();
fl = ["kf0", "ekf", "imm"];
lb = {'target_kf.py', 'trackingEKF', 'trackingIMM'};
rg = ["box", "asis", "gated"];
rl = {'no fusion', 'fusion as written', 'camera gate'};
col = {S.mid, S.dark, S.accent};
cols = ["r_rms", "r_p95", "b_rms", "b_p95"];
xl = {'range RMS (m)', 'range 95th pct (m)', 'bearing RMS (deg)', 'bearing 95th pct (deg)'};
f = pf_figure(6.5, 2.7);
w = 0.185;  x0 = 0.125;  gap = 0.035;
for c = 1:4
    ax = dotaxes(f, [x0 + (c - 1) * (w + gap), 0.20, w, 0.68], cellstr(lb), c == 1);
    set(ax, 'TickLabelInterpreter', 'none');
    mx = 0;
    for i = 1:3
        for j = 1:3
            v = val(E, fl(i) + "_" + rg(j) + "_70", cols(c));
            y = i + (j - 2) * 0.22;
            plot(ax, v, y, 'o', 'MarkerSize', 4.8, 'MarkerFaceColor', col{j}, 'MarkerEdgeColor', 'none');
            mx = max(mx, v);
        end
    end
    xlim(ax, [0 1.12 * mx]);
    xlabel(ax, xl{c});
end
xt = [0.125, 0.30, 0.56];
for j = 1:3
    annotation(f, 'textbox', [xt(j) 0.91 0.3 0.07], 'String', rl{j}, 'Color', col{j}, 'EdgeColor', 'none', ...
        'FontName', S.font, 'FontSize', S.fs, 'Margin', 0, 'VerticalAlignment', 'middle');
end
tb_export(f, 'trk_tb_filters');
end

% -------------------------------------------------------------------- latency
function fig_latency(E)
S = pf_style();
L = [45 70 100];
ser = {"kf0_asis", 'as written', S.mid; "kf0_gated", 'current, gate', S.dark; "kfR_gated", 'retuned, gate', S.accent; ...
       "ekf_gated", 'EKF, gate', [0.45 0.62 0.78]; "imm_gated", 'IMM, gate', S.light * 0.8};
pn = {'band', 100, 'time in band (%)'; 'rmin_p05', 1, 'closest, 5th pct (m)'; ...
      'lag', 1, 'walk-start lag (s)'; 'r_rms', 1, 'range RMS (m)'};
f = pf_figure(6.5, 4.5);
w = 0.285;  h = 0.36;
pos = [0.08 0.595; 0.565 0.595; 0.08 0.115; 0.565 0.115];
for p = 1:4
    ax = pf_axes(f, [pos(p, 1) pos(p, 2) w h]);
    ax.YGrid = 'on';
    set(ax, 'XTick', L);
    yy = zeros(size(ser, 1), 1);
    for s = 1:size(ser, 1)
        v = arrayfun(@(m) val(E, ser{s, 1} + "_" + m, pn{p, 1}), L) * pn{p, 2};
        plot(ax, L, v, '-o', 'Color', ser{s, 3}, 'LineWidth', 1.1, 'MarkerSize', 3.5, ...
            'MarkerFaceColor', ser{s, 3}, 'MarkerEdgeColor', 'none');
        yy(s) = v(end);
    end
    xlim(ax, [40 105]);
    d = ylim(ax);  ylim(ax, d + [-0.04 0.04] * diff(d));
    if p > 2, xlabel(ax, 'exposure to motor command (ms)'); end
    ylabel(ax, pn{p, 3});
    pf_endlabels(ax, 105 * ones(size(yy)), yy, ser(:, 2)', ser(:, 3)', 9);
end
tb_export(f, 'trk_tb_latency');
end

% ------------------------------------------------------------------- crossing
function fig_crossing(E)
S = pf_style();
fl = ["kf0", "ekf", "imm"];
lb = {'target_kf.py', 'trackingEKF', 'trackingIMM'};
rg = ["box", "asis", "gated"];
rl = {'no fusion', 'fusion as written', 'camera gate'};
col = {S.mid, S.dark, S.accent};
L = [45 70 100];
cols = ["lost_x", "swap_x"];
xl = {'runs losing the lock at a crossing (%)', 'runs with the track on the other person (%)'};
f = pf_figure(6.5, 3.0);
for c = 1:2
    ax = dotaxes(f, [0.135 + (c - 1) * 0.44, 0.17, 0.39, 0.70], cellstr(lb), c == 1);
    set(ax, 'TickLabelInterpreter', 'none');
    for i = 1:3
        for j = 1:3
            y = i + (j - 2) * 0.24;
            v = arrayfun(@(m) 100 * val(E, fl(i) + "_" + rg(j) + "_" + m, cols(c)), L);
            plot(ax, [min(v) max(v)], [y y], '-', 'Color', col{j}, 'LineWidth', 1.0);
            plot(ax, v(2), y, 'o', 'MarkerSize', 5, 'MarkerFaceColor', col{j}, 'MarkerEdgeColor', 'none');
        end
    end
    xlim(ax, [0 100]);
    xlabel(ax, xl{c});
end
xt = [0.135, 0.31, 0.57];
for j = 1:3
    annotation(f, 'textbox', [xt(j) 0.90 0.3 0.07], 'String', rl{j}, 'Color', col{j}, 'EdgeColor', 'none', ...
        'FontName', S.font, 'FontSize', S.fs, 'Margin', 0, 'VerticalAlignment', 'middle');
end
tb_export(f, 'trk_tb_crossing');
end

% ------------------------------------------------------------------- timeline
function fig_timeline(P, q)
S = pf_style();
Tr = q.S;
f = pf_figure(6.5, 4.2);
ttl = {'ToF fusion as written', 'camera gate on the ToF'};
for p = 1:2
    y = q.Y{p};
    ax = pf_axes(f, [0.085 0.56 - (p - 1) * 0.455 0.80 0.40]);
    patch(ax, [0 60 60 0], [2.5 2.5 3.5 3.5], S.grid, 'EdgeColor', 'none');
    for w = [Tr.t_x1 Tr.t_x1e; Tr.t_c0 Tr.t_c1; Tr.t_x2 Tr.t_x2e]'
        patch(ax, [w(1) w(2) w(2) w(1)], [0.5 0.5 6 6], S.light, 'EdgeColor', 'none', 'FaceAlpha', 0.35);
    end
    rt = y.rtof;  rt(isnan(y.tofwho)) = NaN;        % only frames that really used a ToF zone
    plot(ax, Tr.t, rt, '.', 'Color', S.mid, 'MarkerSize', 2.5);
    plot(ax, Tr.t, y.rhat, '-', 'Color', S.dark, 'LineWidth', 0.7);
    plot(ax, Tr.t, y.r, '-', 'Color', S.accent, 'LineWidth', S.lw);
    xlim(ax, [0 60]);  ylim(ax, [0.5 6]);
    ylabel(ax, 'range (m)');
    text(ax, 0.8, 5.65, ttl{p}, 'Color', S.ink, 'FontName', S.font, 'FontSize', S.fs, 'VerticalAlignment', 'middle');
    if p == 1
        set(ax, 'XTickLabel', []);
        pf_label(ax, (Tr.t_x1 + Tr.t_x1e) / 2, 6, 'crossing', S.dark, 'center', 'bottom', 0, 1);
        pf_label(ax, (Tr.t_c0 + Tr.t_c1) / 2, 6, 'crouch', S.dark, 'center', 'bottom', 0, 1);
        pf_label(ax, (Tr.t_x2 + Tr.t_x2e) / 2, 6, 'crossing', S.dark, 'center', 'bottom', 0, 1);
    else
        xlabel(ax, 'time (s)');
    end
    if p == 1
        pf_endlabels(ax, 60, y.r(end), {'true'}, {S.accent}, 9);
        text(ax, 8.0, 4.3, 'estimate, on ToF readings', 'Color', S.dark, 'FontName', S.font, ...
            'FontSize', S.fs, 'VerticalAlignment', 'middle');
    else
        ke = find(~isnan(y.rhat), 1, 'last');
        pf_label(ax, 60, y.r(end), 'true', S.accent, 'left', 'bottom', 4, 1);
        pf_label(ax, 60, y.rhat(ke), 'estimate', S.dark, 'left', 'top', 4, -1);
    end
end
tb_export(f, 'trk_tb_timeline');
end

function fig_sens(X)
S = pf_style();
cs = ["base", "light clothes, 0.60", "grey clothes, 0.17", "dull wall, 0.30", "minimum-spec sensor", ...
      "closest-target order", "daylit room, 5 klx"];
lb = {'study values', 'light clothes (0.60)', 'grey clothes (0.17)', 'dull wall (0.30)', 'minimum-spec sensor', ...
      'closest-target order', 'daylit room (5 klx)'};
f = pf_figure(6.5, 3.2);
a1 = dotaxes(f, [0.225 0.15 0.36 0.76], lb, true);
a2 = dotaxes(f, [0.625 0.15 0.35 0.76], lb, false);
plot(a1, [90 90], [0.4 7.6], '--', 'Color', S.mid, 'LineWidth', 0.8);
plot(a2, [2 2], [0.4 7.6], '--', 'Color', S.mid, 'LineWidth', 0.8);
for i = 1:numel(cs)
    b1 = 100 * val(X, cs(i) + "|asis", 'band');   b2 = 100 * val(X, cs(i) + "|gated", 'band');
    r1 = val(X, cs(i) + "|asis", 'rmin_p05');     r2 = val(X, cs(i) + "|gated", 'rmin_p05');
    plot(a1, [b1 b2], [i i], '-', 'Color', S.light, 'LineWidth', 1.0);
    plot(a2, [r1 r2], [i i], '-', 'Color', S.light, 'LineWidth', 1.0);
    plot(a1, b1, i, 'o', 'MarkerSize', 5, 'MarkerFaceColor', S.dark, 'MarkerEdgeColor', 'none');
    plot(a1, b2, i, 'o', 'MarkerSize', 5, 'MarkerFaceColor', S.accent, 'MarkerEdgeColor', 'none');
    plot(a2, r1, i, 'o', 'MarkerSize', 5, 'MarkerFaceColor', S.dark, 'MarkerEdgeColor', 'none');
    plot(a2, r2, i, 'o', 'MarkerSize', 5, 'MarkerFaceColor', S.accent, 'MarkerEdgeColor', 'none');
end
xlim(a1, [0 100]);  xlim(a2, [0 3]);
xlabel(a1, 'time in 3.0 +/- 0.5 m (%)');
xlabel(a2, 'closest approach, 5th percentile (m)');
annotation(f, 'textbox', [0.225 0.935 0.2 0.05], 'String', 'fusion as written', 'Color', S.dark, 'EdgeColor', 'none', ...
    'FontName', S.font, 'FontSize', S.fs, 'Margin', 0, 'VerticalAlignment', 'middle');
annotation(f, 'textbox', [0.44 0.935 0.2 0.05], 'String', 'camera gate', 'Color', S.accent, 'EdgeColor', 'none', ...
    'FontName', S.font, 'FontSize', S.fs, 'Margin', 0, 'VerticalAlignment', 'middle');
tb_export(f, 'trk_tb_sens');
end
