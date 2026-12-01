% SIM_SIL_SEED_SWEEP  docs/record/fig/sim_sil_seed_sweep.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_seed_sweep.m')"
%
% Scenario 3: take-off with hover_seed as compiled (0.45) on plants whose true hover throttle runs from
% 0.30 to 0.75. Top: peak height on a 0.5 m setpoint. Bottom: time from the start of the ramp to the hand-over.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s03_seed_sweep_vendor');
A = ss_read('s03_seed_sweep_squared');
okB = ~strcmp(B.outcome, 'abort'); okA = ~strcmp(A.outcome, 'abort');
seed = B.hover_seed(1);
xab = min(B.hover_true(~okB));                  % first hover throttle at which the take-off aborts
xl = [0.29 0.76];

f = pf_figure(6.4, 5.0);

% ----------------------------------------------------------- peak height --
ax = pf_axes(f, [0.095 0.545 0.62 0.425]);
yl = [0 1.2];
patch(ax, [xab - 0.006 xl(2) xl(2) xab - 0.006], [yl(1) yl(1) yl(2) yl(2)], S.grid, 'EdgeColor', 'none');
plot(ax, xl, [1 1], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, xl, [0.5 0.5], '-', 'Color', S.light, 'LineWidth', 0.6);
plot(ax, A.hover_true(okA), A.peak_z(okA), '-s', 'Color', S.dark, 'LineWidth', 1.0, ...
     'MarkerSize', 3.2, 'MarkerFaceColor', S.dark);
plot(ax, B.hover_true(okB), B.peak_z(okB), '-o', 'Color', S.accent, 'LineWidth', S.lw, ...
     'MarkerSize', 3.2, 'MarkerFaceColor', S.accent);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'peak height (m)');
ss_vmark(ax, seed, 'hover\_seed 0.45', 'bottom');
text(ax, 0.295, 1.0, 'ceiling 1.0 m', 'Color', S.mid, 'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
text(ax, 0.295, 0.5, 'setpoint 0.5 m', 'Color', S.mid, 'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
text(ax, 0.5 * (xab + xl(2)), 0.62, {'take-off aborts:', 'hover above the', 'ramp cap, 0.60'}, 'Color', S.dark, ...
     'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', 'FontSize', S.fs - 0.5);
iB = find(okB, 1, 'last'); iA = find(okA, 1, 'last');
pf_label(ax, B.hover_true(8), B.peak_z(8), 'curve b', S.accent, 'left', 'bottom', 2, 5);
pf_label(ax, A.hover_true(6), A.peak_z(6), 'curve a', S.dark, 'left', 'top', 2, -14);

% --------------------------------------------------- time to the hand-over --
ax = pf_axes(f, [0.095 0.095 0.62 0.40]);
yl = [0 3.3];
patch(ax, [xab - 0.006 xl(2) xl(2) xab - 0.006], [yl(1) yl(1) yl(2) yl(2)], S.grid, 'EdgeColor', 'none');
plot(ax, xl, [3 3], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, A.hover_true(okA), A.time_to_handover(okA), '-s', 'Color', S.dark, 'LineWidth', 1.0, ...
     'MarkerSize', 3.2, 'MarkerFaceColor', S.dark);
plot(ax, B.hover_true(okB), B.time_to_handover(okB), '-o', 'Color', S.accent, 'LineWidth', S.lw, ...
     'MarkerSize', 3.2, 'MarkerFaceColor', S.accent);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'true hover throttle (0 to 1)');
ylabel(ax, 'ramp start to hand-over (s)');
ss_vmark(ax, seed, '', 'top');
text(ax, 0.295, 3.0, 'take-off abandoned at 3 s', 'Color', S.mid, 'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
pf_label(ax, B.hover_true(iB), B.time_to_handover(iB), 'curve b', S.accent, 'right', 'bottom', -4, 3);
pf_label(ax, A.hover_true(iA - 2), A.time_to_handover(iA - 2), 'curve a', S.dark, 'left', 'top', 3, -3);

ss_note(f, 'curve a: thrust as output squared; curve b: through the vendor points');
ss_export(f, 'sim_sil_seed_sweep');
