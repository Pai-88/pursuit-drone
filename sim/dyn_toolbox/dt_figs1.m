function dt_figs1()
%DT_FIGS1  Record figures of the filter study: docs/record/fig/dyn_tb_filter_*, dyn_tb_modes_loop, dyn_tb_rate_loop.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(fullfile(root, 'tools', 'figures'), fullfile(root, 'tools', 'figures', 'record'));
set(groot, 'DefaultFigureVisible', 'off');
q = load(fullfile(here, 'out', 'study1.mat')); R = q.R;
q = load(fullfile(here, 'out', 'fe_modes.mat')); M = q.M;
A = dt_mass_props(); P = dt_params(A);
St = pf_style();
S = dt_bf_stack(R.cfg.default);
fm = M.free.f_hz(7:end);

% ---- stack response
f = unique([logspace(log10(5), log10(3000), 3000) 183.33 350 516.67 P.f1_hz(2) * (1:3)]);
[Hg, ~] = dt_eval(S.gyro, f);
[Hd, ~] = dt_eval(S.dterm, f);
fig = pf_figure(6.4, 5.0);
ax = pf_axes(fig, [0.10 0.57 0.72 0.40]);
set(ax, 'XScale', 'log');
yl = [-60 5]; xl = [10 3000];
bands(ax, P, yl, St);
plot(ax, f, max(20 * log10(abs(Hg)), -80), '-', 'Color', St.accent, 'LineWidth', St.lw);
plot(ax, f, max(20 * log10(abs(Hg .* Hd)), -80), '-', 'Color', St.ink, 'LineWidth', 0.9);
plot(ax, fm(fm < 3000), (yl(1) + 1.6) * ones(nnz(fm < 3000), 1), '|', 'Color', St.dark, 'MarkerSize', 5);
xlim(ax, xl); ylim(ax, yl); ax.YGrid = 'on';
xticks(ax, [10 20 50 100 200 500 1000 2000]); xticklabels(ax, {'10', '20', '50', '100', '200', '500', '1000', '2000'});
ylabel(ax, 'gain (dB)');
pf_label(ax, 10, yl(1) + 1.6, 'frame modes (CalculiX)', St.dark, 'left', 'bottom', 2, 4);
pf_endlabels(ax, xl(2) * [1 1], [-18 -36], {'gyro path', 'gyro + D filters'}, {St.accent, St.ink}, 10);
text(ax, 71, yl(2), '50 to 100 Hz', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
text(ax, P.f1_hz(2), yl(2), '1/rev', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
text(ax, P.f2_hz(2), yl(2), '2/rev', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');

ax2 = pf_axes(fig, [0.10 0.10 0.72 0.37]);
fp = logspace(log10(5), log10(170), 500);
[Hg2, ~] = dt_eval(S.gyro, fp);
[Hd2, ~] = dt_eval(S.dterm, fp);
dl = -360 * fp(:) * S.sensor_delay_s;
pg = rad2deg(unwrap(angle(Hg2))) + dl;
pd = pg + rad2deg(unwrap(angle(Hd2)));
set(ax2, 'XScale', 'log');
yl2 = [-240 0];
patch(ax2, [50 100 100 50], yl2([1 1 2 2]), St.grid, 'EdgeColor', 'none');
plot(ax2, fp, pg, '-', 'Color', St.accent, 'LineWidth', St.lw);
plot(ax2, fp, pd, '-', 'Color', St.ink, 'LineWidth', 0.9);
xlim(ax2, [5 170]); ylim(ax2, yl2); ax2.YGrid = 'on';
xticks(ax2, [5 10 20 50 80 100 150]); xticklabels(ax2, {'5', '10', '20', '50', '80', '100', '150'});
xlabel(ax2, 'frequency (Hz)'); ylabel(ax2, 'phase (deg)');
T = R.phase.default;
for k = find(ismember(T.f_hz, [50 80 100]))
    plot(ax2, T.f_hz(k), T.gyro_phase_deg(k), 'o', 'Color', St.accent, 'MarkerFaceColor', St.accent, 'MarkerSize', 3.5);
    plot(ax2, T.f_hz(k), T.dpath_phase_deg(k), 'o', 'Color', St.ink, 'MarkerFaceColor', St.ink, 'MarkerSize', 3.5);
    pf_label(ax2, T.f_hz(k), T.gyro_phase_deg(k), sprintf('%.0f', T.gyro_phase_deg(k)), St.accent, 'center', 'bottom', 0, 4);
    pf_label(ax2, T.f_hz(k), T.dpath_phase_deg(k), sprintf('%.0f', T.dpath_phase_deg(k)), St.ink, 'center', 'top', 0, -4);
end
pf_endlabels(ax2, 170 * [1 1], [-205 -232], {'gyro path (P term)', 'with D filters'}, {St.accent, St.ink}, 10);
rec_export(fig, 'dyn_tb_filter_stack');

% ---- phase by block
fig = pf_figure(6.4, 3.0);
ax = pf_axes(fig, [0.11 0.16 0.66 0.78]);
g = T.groups;
idx = find(ismember(T.f_hz, [50 80 100]));
B = -T.block_phase_deg(:, idx)';
col = [St.accent; 0.36 0.60 0.78; St.ink; 0.62 0.78 0.89; St.dark; St.mid; St.light; 0.88 0.88 0.88];
h = barh(ax, 1:3, B, 'stacked', 'BarWidth', 0.62, 'EdgeColor', 'w', 'LineWidth', 0.5);
for k = 1:numel(h), h(k).FaceColor = col(k, :); end
set(ax, 'YDir', 'reverse', 'YTick', 1:3, 'YTickLabel', {'50 Hz', '80 Hz', '100 Hz'});
xl = [0 190]; xlim(ax, xl); ylim(ax, [0.5 3.5]); ax.XGrid = 'on';
xlabel(ax, 'phase lag added by the default filter stack (deg)');
for k = 1:3
    x0 = 0;
    for b = 1:size(B, 2)
        if B(k, b) >= 7
            tc = 'w'; if b >= 6 || b == 4, tc = St.ink; end
            text(ax, x0 + B(k, b) / 2, k, sprintf('%.0f', B(k, b)), 'Color', tc, 'HorizontalAlignment', 'center', 'FontSize', St.fs - 1);
        end
        x0 = x0 + B(k, b);
    end
    text(ax, x0 + 2, k, sprintf('%.0f', x0), 'Color', St.ink, 'FontWeight', 'bold');
end
names = {'sensor filter 258 Hz', 'gyro lowpass 2', 'RPM notches', 'gyro lowpass 1', 'dynamic notches', 'sensor delay', 'D lowpass 1', 'D lowpass 2'};
ay = axes(fig, 'Position', [0.79 0.16 0.20 0.78], 'Visible', 'off'); hold(ay, 'on'); xlim(ay, [0 1]); ylim(ay, [0 8.6]);
set(ay, 'YDir', 'reverse');
for k = 1:numel(names)
    patch(ay, [0 0.08 0.08 0], k - [0.72 0.72 0.28 0.28], col(k, :), 'EdgeColor', 'none');
    text(ay, 0.12, k - 0.5, names{k}, 'Color', St.ink, 'FontName', St.font, 'FontSize', St.fs - 0.5);
end
rec_export(fig, 'dyn_tb_filter_phase');

% ---- modes through the loop
Q = R.modes.free;
fig = pf_figure(6.4, 3.5);
ax = pf_axes(fig, [0.10 0.14 0.76 0.82]);
set(ax, 'XScale', 'log');
xl = [40 1300]; yl = [-130 22];
bands(ax, P, yl, St);
plot(ax, xl, [0 0], '-', 'Color', St.ink, 'LineWidth', 0.6);
keep = Q.f_hz <= xl(2);
plot(ax, Q.f_hz(keep), Q.peak_db.yaw(keep), '^', 'Color', St.mid, 'MarkerFaceColor', St.mid, 'MarkerSize', 3.2);
plot(ax, Q.f_hz(keep), Q.peak_db.pitch(keep), 's', 'Color', St.ink, 'MarkerFaceColor', St.ink, 'MarkerSize', 3);
plot(ax, Q.f_hz(keep), Q.peak_db.roll(keep), 'o', 'Color', St.accent, 'MarkerFaceColor', St.accent, 'MarkerSize', 3.2);
xlim(ax, xl); ylim(ax, yl); ax.YGrid = 'on';
xticks(ax, [50 100 200 500 1000]); xticklabels(ax, {'50', '100', '200', '500', '1000'});
xlabel(ax, 'frame mode frequency, whole 110.2 g aircraft (Hz)');
ylabel(ax, 'loop gain at the mode (dB)');
pf_label(ax, 72.19, Q.peak_db.yaw(1), {'72 Hz twist,', 'seen on yaw'}, St.dark, 'center', 'bottom', 0, 5);
pf_label(ax, 117.8, Q.peak_db.roll(3), '118 Hz roll bending', St.accent, 'left', 'bottom', 3, 5);
pf_label(ax, 129.9, Q.peak_db.pitch(6), '130 Hz pitch bending', St.ink, 'left', 'middle', 7, -3);
pf_label(ax, xl(1), 0, 'loop gain 1', St.ink, 'left', 'bottom', 3, 1);
text(ax, 71, yl(2), '50 to 100 Hz', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
text(ax, P.f1_hz(2), yl(2), '1/rev', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
text(ax, P.f2_hz(2), yl(2), '2/rev', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
pf_endlabels(ax, xl(2) * [1 1 1], [-40 -60 -80], {'roll', 'pitch', 'yaw'}, {St.accent, St.ink, St.mid}, 10);
rec_export(fig, 'dyn_tb_modes_loop');

% ---- rate loop, default gains
fl = unique([logspace(0, log10(1000), 1600) fm(fm < 1000)']);
o = struct('curve', 'a', 'tau', 0.040, 'gain', 1, 'flex', true, 'zeta', P.zeta, 'yaw_sign', 1);
Lf = dt_rate_loop(S, P, M, 'roll', fl, o);
o.flex = false;
Lr = dt_rate_loop(S, P, M, 'roll', fl, o);
m = R.loop.default_roll_a_40;
fig = pf_figure(6.4, 4.4);
ax = pf_axes(fig, [0.10 0.56 0.74 0.41]);
set(ax, 'XScale', 'log');
yl = [-70 30];
patch(ax, [50 100 100 50], yl([1 1 2 2]), St.grid, 'EdgeColor', 'none');
plot(ax, [1 1000], [0 0], '-', 'Color', St.mid, 'LineWidth', 0.6);
plot(ax, fl, 20 * log10(abs(Lr.L)), '-', 'Color', St.mid, 'LineWidth', 0.9);
plot(ax, fl, 20 * log10(abs(Lf.L)), '-', 'Color', St.accent, 'LineWidth', St.lw);
plot(ax, m.fc_hz, 0, 'o', 'Color', St.ink, 'MarkerFaceColor', St.ink, 'MarkerSize', 4);
xlim(ax, [1 1000]); ylim(ax, yl); ax.YGrid = 'on';
xticks(ax, [1 10 100 1000]); xticklabels(ax, {'1', '10', '100', '1000'});
ylabel(ax, 'roll loop gain (dB)');
pf_label(ax, m.fc_hz, 0, sprintf('crossover %.1f Hz', m.fc_hz), St.ink, 'left', 'bottom', 4, 3);
text(ax, 71, yl(2), '50 to 100 Hz', 'Color', St.dark, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
[~, i1] = min(abs(fl - 117.8));
pf_label(ax, 117.8, 20 * log10(abs(Lf.L(i1))), '118 Hz', St.accent, 'center', 'bottom', 0, 3);
pf_endlabels(ax, 1000 * [1 1], [-34 -50], {'with frame modes', 'rigid body'}, {St.accent, St.mid}, 10);
ax2 = pf_axes(fig, [0.10 0.11 0.74 0.36]);
set(ax2, 'XScale', 'log');
kp = fl <= 170;
yl2 = [-420 -60];
patch(ax2, [50 100 100 50], yl2([1 1 2 2]), St.grid, 'EdgeColor', 'none');
plot(ax2, [1 1000], [-180 -180], '-', 'Color', St.mid, 'LineWidth', 0.6);
pr = rad2deg(unwrap(angle(Lr.L(kp))));
pr = pr - 360 * round((pr(1) + 100) / 360);
plot(ax2, fl(kp), pr, '-', 'Color', St.accent, 'LineWidth', St.lw);
pc = interp1(fl(kp), pr, m.fc_hz);
plot(ax2, m.fc_hz, pc, 'o', 'Color', St.ink, 'MarkerFaceColor', St.ink, 'MarkerSize', 4);
pf_label(ax2, m.fc_hz, pc, sprintf('phase margin %.0f deg', pc + 180), St.ink, 'left', 'bottom', 5, 2);
xlim(ax2, [1 1000]); ylim(ax2, yl2); ax2.YGrid = 'on';
xticks(ax2, [1 10 100 1000]); xticklabels(ax2, {'1', '10', '100', '1000'});
xlabel(ax2, 'frequency (Hz)'); ylabel(ax2, 'phase (deg)');
rec_export(fig, 'dyn_tb_rate_loop');
end

function bands(ax, P, yl, St)
c = [0.955 0.955 0.955];
patch(ax, [50 100 100 50], yl([1 1 2 2]), St.grid, 'EdgeColor', 'none');
patch(ax, P.f1_hz([1 3 3 1]), yl([1 1 2 2]), c, 'EdgeColor', 'none');
patch(ax, P.f2_hz([1 3 3 1]), yl([1 1 2 2]), c, 'EdgeColor', 'none');
plot(ax, P.f1_hz(2) * [1 1], yl, ':', 'Color', St.mid, 'LineWidth', 0.6);
plot(ax, P.f2_hz(2) * [1 1], yl, ':', 'Color', St.mid, 'LineWidth', 0.6);
end
