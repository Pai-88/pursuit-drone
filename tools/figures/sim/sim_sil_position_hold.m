% SIM_SIL_POSITION_HOLD  docs/record/fig/sim_sil_position_hold.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_position_hold.m')"
%
% Scenario 12: HOLD on optical flow. Top: ground speed. Bottom: distance travelled since HOLD began.
% Entry at 0.3 m/s, entry at 1.2 m/s (the 8 deg limit), and a 0.3 m/s air current that starts 1 s into the hold.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
E = ss_read('s12_position_hold_entry_vendor_gate3');
F = ss_read('s12_position_hold_fast_vendor_gate3');
D = ss_read('s12_position_hold_draft_vendor_gate3');
t0 = E.t(find(E.mode == 2 & E.t > 29, 1));
xl = [-1 10];
x0 = @(T) T.x(find(T.t >= t0, 1));
air = @(T) T.t - t0 <= 9.9;

f = pf_figure(6.4, 4.8);

ax = pf_axes(f, [0.095 0.535 0.62 0.435]);
yl = [-0.1 1.3];
plot(ax, xl, [0 0], '-', 'Color', S.light, 'LineWidth', 0.6);
k = air(F); plot(ax, F.t(k) - t0, F.vxw(k), '-', 'Color', S.mid, 'LineWidth', 1.0);
k = air(D); plot(ax, D.t(k) - t0, D.vxw(k), '-', 'Color', S.dark, 'LineWidth', 1.0);
k = air(E); plot(ax, E.t(k) - t0, E.vxw(k), '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'ground speed (m/s)');
ss_vmark(ax, 0, 'HOLD', 'bottom');
ss_vmark(ax, 1, '', 'top');
pf_label(ax, 0.45, 1.15, 'entry 1.2 m/s', S.mid, 'left', 'middle', 0, 0);
pf_label(ax, 0.1, 0.33, 'entry 0.3 m/s', S.accent, 'left', 'bottom', 0, 3);
kd = D.t - t0 > 6 & air(D);
pf_endlabels(ax, xl(2), mean(D.vxw(kd)), {sprintf('air current 0.3 m/s from 1 s: %.2f m/s left', mean(D.vxw(kd)))}, {S.dark}, 11);

ax = pf_axes(f, [0.095 0.10 0.62 0.385]);
yl = [0 1.0];
k = air(F); plot(ax, F.t(k) - t0, F.x(k) - x0(F), '-', 'Color', S.mid, 'LineWidth', 1.0);
k = air(D); plot(ax, D.t(k) - t0, D.x(k) - x0(D), '-', 'Color', S.dark, 'LineWidth', 1.0);
k = air(E); plot(ax, E.t(k) - t0, E.x(k) - x0(E), '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time since HOLD began (s)');
ylabel(ax, 'distance travelled (m)');
ss_vmark(ax, 0, '', 'top');
ie = find(E.t - t0 >= 9.8, 1); iff = find(F.t - t0 >= 9.8, 1); id = find(D.t - t0 >= 9.8, 1);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [D.x(id) - x0(D), F.x(iff) - x0(F), E.x(ie) - x0(E)], ...
    {sprintf('air current, %.2f m', D.x(id) - x0(D)), sprintf('entry 1.2 m/s, %.2f m', F.x(iff) - x0(F)), ...
     sprintf('entry 0.3 m/s, %.2f m', E.x(ie) - x0(E))}, {S.dark, S.mid, S.accent}, 11);

ss_note(f, 'curve b; hover at 0.5 m; flow scale calibrated; lean 10 deg per m/s, limit 8 deg');
ss_export(f, 'sim_sil_position_hold');
