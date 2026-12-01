function plot_final_build(outdir, tag)
%PLOT_FINAL_BUILD  Time histories of the final-build cases from the model's own 50 Hz logs (out/sil/ts/*.mat).
%   plot_final_build(outdir, tag): logs from outdir/ts, tag appended to every figure name (e.g. '_fixed').
%   Line graphs only: time in s, units on every axis, grid, legend, limits as dashed labelled lines, stacked panels
%   sharing the time axis, the case name as the only title. PNG and PDF into figures/.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'lib'));
if nargin < 1 || isempty(outdir), outdir = fullfile(here, 'out', 'sil'); end
if nargin < 2, tag = ''; end
ts = fullfile(outdir, 'ts');
fd = fullfile(here, 'figures');
if ~isfolder(fd), mkdir(fd); end
S = sil_idx(); L = S.L;

% --------------------------------------------------- yaw lever arm, HOLD and FOLLOW at 200 deg/s
for kind = {'hold', 'fol'}
    a = load_case(ts, sprintf('s22_%s_200_go', kind{1}));
    b = load_case(ts, sprintf('s22_%s_200_noarm_go', kind{1}));
    if isempty(a) || isempty(b), continue; end
    t0 = 14; ty = 4;
    f = fig([100 100 760 820]);
    tl = tiledlayout(f, 4, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    title(tl, sprintf('s22\\_%s\\_200\\_go', kind{1}));
    ax = gobjects(4, 1);
    ax(1) = nexttile(tl);
    plot(a.t, a.p(:, L.r) * 180 / pi, 'b-', b.t, b.p(:, L.r) * 180 / pi, 'r--'); hold on
    yline(46, 'k--', '46 deg/s companion yaw command clamp (the injected yaw enters after it)', 'LabelHorizontalAlignment', 'left');
    ylabel('yaw rate (deg/s)'); legend('lens 34.35 mm ahead of CG', 'lens at CG', 'Location', 'northeast');
    ax(2) = nexttile(tl);
    plot(a.t, a.c(:, 13), 'b-', a.t, a.p(:, L.vby), 'c-', b.t, b.c(:, 13), 'r--'); hold on
    e = a.Rr.flow_arm(1) * 200 * pi / 180;
    yline(e, 'k--', sprintf('r x arm = %.3f m/s (calc)', e), 'LabelHorizontalAlignment', 'left');
    ylabel('body-right velocity (m/s)');
    legend('companion flow v_y, lens ahead', 'CG v_y, lens ahead', 'companion flow v_y, lens at CG', 'Location', 'northeast');
    ax(3) = nexttile(tl);
    rc = @(o) (o.c(:, 5) - 1500) / 500 * o.Rr.ang_lim;
    plot(a.t, rc(a), 'b-', b.t, rc(b), 'r--'); hold on
    if strcmp(kind{1}, 'hold')
        yline([-8 8], 'k--', {'-8 deg hold_max_deg', '+8 deg hold_max_deg'}, 'Interpreter', 'none', ...
            'LabelHorizontalAlignment', 'left');
    else
        yline([-12 12], 'k--', {'-12 deg max_cmd_angle_deg', '+12 deg max_cmd_angle_deg'}, 'Interpreter', 'none', ...
            'LabelHorizontalAlignment', 'left');
    end
    ylabel('roll command (deg)'); legend('lens ahead', 'lens at CG', 'Location', 'northeast');
    ax(4) = nexttile(tl);
    k0a = find(a.t >= t0, 1); k0b = find(b.t >= t0, 1);
    plot(a.t, hypot(a.p(:, L.x) - a.p(k0a, L.x), a.p(:, L.y) - a.p(k0a, L.y)), 'b-', ...
        b.t, hypot(b.p(:, L.x) - b.p(k0b, L.x), b.p(:, L.y) - b.p(k0b, L.y)), 'r--'); hold on
    yline(0.10, 'k--', '0.10 m drift criterion', 'LabelHorizontalAlignment', 'left');
    ylabel('CG distance from yaw start (m)'); xlabel('time (s)');
    legend('lens ahead', 'lens at CG', 'Location', 'northwest');
    for k = 1:4
        grid(ax(k), 'on'); xlim(ax(k), [t0 - 2, t0 + ty + 6]);
        xline(ax(k), [t0 t0 + ty], ':', 'HandleVisibility', 'off');
    end
    linkaxes(ax, 'x');
    out(f, fd, [sprintf('slx_final_s22_%s_200', kind{1}) tag]);
end

% --------------------------------------------------- drift against time at 0, 100, 200 deg/s
f = fig([100 100 760 560]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, 's22\_hold and s22\_fol, 0 to 200 deg/s');
names = {'hold', 'HOLD on flow'; 'fol', 'FOLLOW with a lock'};
col = {'k', 'g', 'b'};
ax = gobjects(2, 1);
for i = 1:2
    ax(i) = nexttile(tl); hold on
    lg = {};
    rates = [0 100 200];
    for j = 1:3
        for arm = [1 0]
            if rates(j) == 0 && arm == 0, continue; end
            id = sprintf('s22_%s_%03d%s_go', names{i, 1}, rates(j), ternary(arm, '', '_noarm'));
            if strcmp(names{i, 1}, 'fol') && rates(j) == 0, id = 's22_cmd_000_go'; end
            o = load_case(ts, id);
            if isempty(o), continue; end
            k0 = find(o.t >= 14, 1);
            plot(o.t, hypot(o.p(:, L.x) - o.p(k0, L.x), o.p(:, L.y) - o.p(k0, L.y)), ...
                [col{j} ternary(arm, '-', '--')]);
            lg{end + 1} = sprintf('%d deg/s, %s', rates(j), ternary(arm, 'lens ahead', 'lens at CG')); %#ok<AGROW>
        end
    end
    yline(0.10, 'k--', '0.10 m drift criterion', 'LabelHorizontalAlignment', 'left', 'HandleVisibility', 'off');
    xline([14 18], ':', 'HandleVisibility', 'off');
    ylabel(sprintf('%s: CG distance (m)', names{i, 2})); grid on; xlim([12 24]);
    legend(lg, 'Location', 'northwest');
end
xlabel(ax(2), 'time (s)'); linkaxes(ax, 'x');
out(f, fd, ['slx_final_s22_drift' tag]);

% --------------------------------------------------- crouch onset
tcs = [0 3 6 10];
cs = {'k', 'b', 'g', 'm'};
oc = cell(1, numel(tcs));
for j = 1:numel(tcs), oc{j} = load_case(ts, sprintf('s23_crouch_%02d_go', tcs(j))); end
if all(~cellfun(@isempty, oc))
    t0 = 18;
    f = fig([100 100 760 900]);
    tl = tiledlayout(f, 4, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    title(tl, 's23\_crouch, onset 0 to 1.0 s');
    ax = gobjects(4, 1);
    lg = arrayfun(@(x) sprintf('crouch over %.1f s', x / 10), tcs, 'UniformOutput', false);
    ax(1) = nexttile(tl); hold on
    for j = 1:numel(tcs), plot(oc{j}.t, oc{j}.p(:, L.ph), cs{j}); end
    ylabel('box top height (m)'); legend(lg, 'Location', 'northeast');
    ax(2) = nexttile(tl); hold on
    for j = 1:numel(tcs)
        V = oc{j}.vlog;
        plot(V(:, 1), V(:, 3), [cs{j} '-']);
    end
    plot(oc{1}.vlog(:, 1), oc{1}.vlog(:, 4), 'r:');
    yline(2.0, 'k--', '2.0 m closest allowed', 'LabelHorizontalAlignment', 'left', 'HandleVisibility', 'off');
    ylabel('range (m)'); legend([cellfun(@(x) ['box range, ' x], lg, 'UniformOutput', false), {'ground-plane range, step'}], ...
        'Location', 'east');
    ax(3) = nexttile(tl); hold on
    for j = 1:numel(tcs)
        V = oc{j}.vlog;
        stairs(V(:, 1), V(:, 7), cs{j});
    end
    yline(0, 'k:', 'HandleVisibility', 'off');
    ylabel({'pitch command (deg)', '+ nose down'}); legend(lg, 'Location', 'northeast');
    ax(4) = nexttile(tl); hold on
    for j = 1:numel(tcs), plot(oc{j}.t, oc{j}.p(:, L.pitch) * 180 / pi, cs{j}); end
    ylabel({'aircraft pitch (deg)', '+ nose down'}); xlabel('time (s)'); legend(lg, 'Location', 'northeast');
    for k = 1:4
        grid(ax(k), 'on'); xlim(ax(k), [t0 - 1, t0 + 4]);
        xline(ax(k), t0, ':', 'HandleVisibility', 'off');
    end
    linkaxes(ax, 'x');
    out(f, fd, ['slx_final_s23_crouch_onset' tag]);
    % the true range over the whole crouch
    f = fig([100 100 760 380]);
    hold on
    for j = 1:numel(tcs)
        o = oc{j};
        plot(o.t, hypot(o.p(:, L.px) - o.p(:, L.x), o.p(:, L.py) - o.p(:, L.y)), cs{j});
    end
    yline(2.0, 'k--', '2.0 m closest allowed (SAF-R04)', 'LabelHorizontalAlignment', 'left', 'HandleVisibility', 'off');
    yline(1.5, 'k-.', '1.5 m keep-out', 'LabelHorizontalAlignment', 'left', 'HandleVisibility', 'off');
    xline([18 24], ':', 'HandleVisibility', 'off');
    grid on; xlim([14 28]); ylim([1.2 3.6]);
    xlabel('time (s)'); ylabel('CG to person (m)'); legend(lg, 'Location', 'southwest');
    title('s23\_crouch, range');
    out(f, fd, ['slx_final_s23_range' tag]);
end

% --------------------------------------------------- battery: two GNB packs against the companion thresholds
o = load_case(ts, 's07_battery_tomin_go');
if ~isempty(o)
    f = fig([100 100 760 820]);
    tl = tiledlayout(f, 4, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    title(tl, 's07\_battery\_tomin\_go');
    ax = gobjects(4, 1);
    ax(1) = nexttile(tl);
    plot(o.t, o.p(:, L.Vrep), 'b-', o.t, o.p(:, L.V), 'c-'); hold on
    yline(3.30, 'k--', '3.30 V throttle cap', 'LabelHorizontalAlignment', 'left');
    yline(3.15, 'k--', '3.15 V committed landing', 'LabelHorizontalAlignment', 'left');
    ylabel('cell (V)'); legend('reported to the companion', 'at the board', 'Location', 'northeast');
    ax(2) = nexttile(tl);
    plot(o.t, o.p(:, L.I), 'b-'); hold on
    yline(o.Rr.i_lim_total, 'k--', sprintf('%.0f A total limit', o.Rr.i_lim_total), 'LabelHorizontalAlignment', 'left');
    ylabel('cell current (A)'); legend('cell', 'Location', 'east');
    ax(3) = nexttile(tl);
    plot(o.t, o.c(:, 4), 'b-'); hold on
    yline(0.85, 'k--', '0.85 max_throttle', 'Interpreter', 'none', 'LabelHorizontalAlignment', 'left');
    ylabel('companion throttle (-)'); legend('throttle', 'Location', 'southeast');
    ax(4) = nexttile(tl);
    plot(o.t, o.p(:, L.h), 'b-'); hold on
    yline([0.4 0.6], 'k--', {'0.4 m', '0.6 m: 0.5 m +/- 0.1 m'}, 'LabelHorizontalAlignment', 'left');
    ylabel('height (m)'); xlabel('time (s)'); legend('feet plane', 'Location', 'southwest'); ylim([0 0.7]);
    for k = 1:4, grid(ax(k), 'on'); end
    linkaxes(ax, 'x'); xlim(ax(1), [0 o.t(end)]);
    out(f, fd, ['slx_final_s07_battery' tag]);
end
end

function f = fig(pos)
% A white figure in the light theme with MATLAB's default fonts.
f = figure('Color', 'w', 'Position', pos, 'Visible', 'off');
try
    theme(f, 'light');
catch
end
end

function o = load_case(ts, id)
fn = fullfile(ts, [id '.mat']);
if ~isfile(fn), o = []; return; end
o = load(fn);
S = sil_idx();
o.t = o.p(:, S.L.t);
end

function out(f, fd, name)
exportgraphics(f, fullfile(fd, [name '.png']), 'Resolution', 200, 'BackgroundColor', 'white');
exportgraphics(f, fullfile(fd, [name '.pdf']), 'ContentType', 'vector', 'BackgroundColor', 'white');
close(f);
end

function v = ternary(c, a, b)
if c, v = a; else, v = b; end
end
