% SIM_SIL_FOLLOW_LATENCY  docs/record/fig/sim_sil_follow_latency.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_follow_latency.m')"
%
% Scenario 11, latency sweep. Top: standoff oscillation left 15 to 25 s after the person stops, against the
% detection latency (exposure to command). Bottom: share of the follow the companion spent in HOLD.
% "delay only": 30 commands per second, each late. "vision loop as built": one frame at a time, so the command
% rate falls as the latency rises and the pump substitutes HOLD for a command older than 150 ms.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
T = ss_read('s11_latency_sweep');
ser = strcmp(T.mode, 'serial'); pip = strcmp(T.mode, 'pipelined');
x = 1000 * T.det_latency;
xl = [0 1250];

f = pf_figure(6.4, 5.0);

% ------------------------------------------------------------ oscillation --
ax = pf_axes(f, [0.095 0.545 0.60 0.425]);
yl = [0 3.0];
patch(ax, [60 150 150 60], [yl(1) yl(1) yl(2) yl(2)], S.grid, 'EdgeColor', 'none');
k = ser & T.frac_hold < 0.01;
plot(ax, x(pip), T.stop_pp_50_60(pip), '-s', 'Color', S.dark, 'LineWidth', 1.0, 'MarkerSize', 3.2, 'MarkerFaceColor', S.dark);
plot(ax, x(k), T.stop_pp_50_60(k), '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 3.2, 'MarkerFaceColor', S.accent);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'standoff oscillation, peak to peak (m)');
text(ax, 158, yl(2), 'expected 60 to 150 ms', 'Color', S.mid, 'HorizontalAlignment', 'left', ...
     'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
xp = x(pip); yp = T.stop_pp_50_60(pip);
pf_label(ax, xp(end), yp(end), 'delay only, 30 Hz', S.dark, 'left', 'middle', 6, 0);
i = find(k, 1, 'last');
pf_label(ax, x(i), T.stop_pp_50_60(i), 'vision loop as built', S.accent, 'left', 'bottom', 4, 8);

% ----------------------------------------------------------- time in HOLD --
ax = pf_axes(f, [0.095 0.095 0.60 0.40]);
yl = [0 80];
patch(ax, [60 150 150 60], [yl(1) yl(1) yl(2) yl(2)], S.grid, 'EdgeColor', 'none');
plot(ax, x(pip), 100 * T.frac_hold(pip), '-s', 'Color', S.dark, 'LineWidth', 1.0, 'MarkerSize', 3.2, 'MarkerFaceColor', S.dark);
plot(ax, x(ser), 100 * T.frac_hold(ser), '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 3.2, 'MarkerFaceColor', S.accent);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'detection latency, exposure to command (ms)');
ylabel(ax, 'share of the follow in HOLD (%)');
xs = x(ser); ys = 100 * T.frac_hold(ser);
pf_label(ax, xs(end), ys(end), 'vision loop as built', S.accent, 'left', 'middle', 6, 0);
pf_label(ax, xp(end), 100 * T.frac_hold(find(pip, 1, 'last')), 'delay only, 30 Hz', S.dark, 'left', 'bottom', 6, 4);
pf_label(ax, 185, 46, {'frame time over 150 ms:', 'the sender substitutes HOLD', '(no take-off from 185 ms)'}, S.mid, 'left', 'middle', 70, 0);

ss_note(f, 'curve b; drag 0.08 N per m/s; latency applied once the follow is established');
ss_export(f, 'sim_sil_follow_latency');
