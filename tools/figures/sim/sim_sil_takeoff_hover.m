% SIM_SIL_TAKEOFF_HOVER  docs/record/fig/sim_sil_takeoff_hover.{pdf,png}
%
%   sim/deploy_sil/run_all.sh                 (writes the CSVs)
%   matlab -batch "run('tools/figures/sim/sim_sil_takeoff_hover.m')"
%
% Scenario 1: floor take-off by the open-loop ramp, hand-over to the altitude hold, ALT_HOLD at 0.5 m
% (bring-up gate 4). Top: height. Bottom: the companion's throttle. Both thrust curves, hover_seed from
% gate 3.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s01_takeoff_hover_vendor_gate3');
A = ss_read('s01_takeoff_hover_squared_gate3');

f = pf_figure(6.4, 5.2);
xl = [2 45];
tho = B.t(find(B.mode == 1, 1));               % hand-over, curve b

% ---------------------------------------------------------------- height --
ax = pf_axes(f, [0.095 0.535 0.56 0.435]);
yl = [0 1.12];
ss_band(ax, xl, 0.4, 0.6);
plot(ax, xl, [1 1], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, A.t, A.z, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, B.t, B.z, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'height (m)');
ss_vmark(ax, tho, 'hand-over', 'bottom');
text(ax, 44.6, 1.0, 'ceiling 1.0 m', 'Color', S.mid, 'HorizontalAlignment', 'right', ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
text(ax, 44.6, 0.4, 'gate 4: 0.5 m \pm 0.1 m', 'Color', S.mid, 'HorizontalAlignment', 'right', ...
     'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2)], [0.56 0.44], ...
    {'curve b, seed from gate 3', 'curve a, seed from gate 3'}, ...
    {S.accent, S.dark}, 11);

% -------------------------------------------------------------- throttle --
ax = pf_axes(f, [0.095 0.095 0.56 0.39]);
yl = [0 0.9];
plot(ax, A.t, A.thr_fw, '-', 'Color', S.dark, 'LineWidth', 0.5);
plot(ax, B.t, B.thr_fw, '-', 'Color', S.accent, 'LineWidth', 0.5);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time since power-up (s)');
ylabel(ax, 'companion throttle (0 to 1)');
ss_vmark(ax, tho, '', 'top');
kB = B.t > 30; kA = A.t > 30;
pf_endlabels(ax, [xl(2) xl(2)], [mean(B.thr_fw(kB)) mean(A.thr_fw(kA))], ...
    {sprintf('curve b, hover %.2f', mean(B.thr_fw(kB))), sprintf('curve a, hover %.2f', mean(A.thr_fw(kA)))}, ...
    {S.accent, S.dark}, 11);
text(ax, tho + 0.6, 0.04, 'ramp 0.5 per s, then the height hold', 'Color', S.mid, 'VerticalAlignment', 'bottom', ...
     'FontSize', S.fs - 0.5);

ss_note(f, 'curve a: thrust as output squared; curve b: through the vendor points');
ss_export(f, 'sim_sil_takeoff_hover');
