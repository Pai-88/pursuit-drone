% SIM_SIL_RANGE_LOSS_SEED  docs/record/fig/sim_sil_range_loss_seed.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_range_loss_seed.m')"
%
% Scenario 8, early case: the range is lost 4 s after the hand-over, while the companion's hover estimate is
% still hover_seed, with the seed off by -0.10 to +0.10. Top: touchdown speed. Bottom: highest point reached
% after the loss. Setpoint 1.0 m (solid) and 0.5 m (dashed).

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s08_range_loss_early_vendor');
A = ss_read('s08_range_loss_early_squared');
xl = [-0.11 0.11];
vdrop = sqrt(2 * 9.80665 * 1.0);

f = pf_figure(6.4, 5.0);

ax = pf_axes(f, [0.095 0.545 0.62 0.425]);
yl = [0 5];
plot(ax, xl, [vdrop vdrop], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, xl, [1 1], ':', 'Color', S.dark, 'LineWidth', 0.9);   % flat landing stays elastic to about 1 m/s (docs/record/notes/fe.md)
k = A.alt == 0.5; plot(ax, A.seed_error(k), A.touchdown_speed(k), '--s', 'Color', S.dark, 'LineWidth', 0.8, 'MarkerSize', 3, 'MarkerFaceColor', 'w');
k = B.alt == 0.5; plot(ax, B.seed_error(k), B.touchdown_speed(k), '--o', 'Color', S.accent, 'LineWidth', 0.8, 'MarkerSize', 3, 'MarkerFaceColor', 'w');
k = A.alt == 1.0; plot(ax, A.seed_error(k), A.touchdown_speed(k), '-s', 'Color', S.dark, 'LineWidth', 1.0, 'MarkerSize', 3.2, 'MarkerFaceColor', S.dark);
xa = A.seed_error(k); ya = A.touchdown_speed(k);
k = B.alt == 1.0; plot(ax, B.seed_error(k), B.touchdown_speed(k), '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 3.2, 'MarkerFaceColor', S.accent);
xb = B.seed_error(k); yb = B.touchdown_speed(k);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'touchdown speed (m/s)');
ss_vmark(ax, 0, '', 'top');
text(ax, -0.108, vdrop, '1 m drop (STR-03), 4.4 m/s', 'Color', S.mid, 'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
text(ax, -0.108, 1.0, 'flat landing stays elastic to about 1 m/s (FE)', 'Color', S.dark, 'VerticalAlignment', 'top', ...
     'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2)], [yb(end) ya(end)], {'curve b', 'curve a'}, {S.accent, S.dark}, 11);

ax = pf_axes(f, [0.095 0.095 0.62 0.40]);
yl = [0 1.5];
plot(ax, xl, [1 1], '--', 'Color', S.mid, 'LineWidth', 0.7);
k = A.alt == 0.5; plot(ax, A.seed_error(k), A.z_peak_after(k), '--s', 'Color', S.dark, 'LineWidth', 0.8, 'MarkerSize', 3, 'MarkerFaceColor', 'w');
k = B.alt == 0.5; plot(ax, B.seed_error(k), B.z_peak_after(k), '--o', 'Color', S.accent, 'LineWidth', 0.8, 'MarkerSize', 3, 'MarkerFaceColor', 'w');
k = A.alt == 1.0; plot(ax, A.seed_error(k), A.z_peak_after(k), '-s', 'Color', S.dark, 'LineWidth', 1.0, 'MarkerSize', 3.2, 'MarkerFaceColor', S.dark);
za = A.z_peak_after(k);
k = B.alt == 1.0; plot(ax, B.seed_error(k), B.z_peak_after(k), '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 3.2, 'MarkerFaceColor', S.accent);
zb = B.z_peak_after(k);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'hover\_seed minus true hover throttle');
ylabel(ax, 'highest point after the loss (m)');
ss_vmark(ax, 0, 'seed exact', 'bottom');
text(ax, 0.108, 1.0, 'ceiling 1.0 m', 'Color', S.mid, 'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', ...
     'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2)], [zb(end) za(end)], ...
    {'curve b, setpoint 1.0 m', 'curve a, setpoint 1.0 m'}, {S.accent, S.dark}, 11);
pf_label(ax, 0.108, 0.12, 'dashed: setpoint 0.5 m', S.mid, 'right', 'bottom', 0, 0);

ss_note(f, 'range lost 4 s after the hand-over, before the hover estimate has moved from hover_seed');
ss_export(f, 'sim_sil_range_loss_seed');
