% SIM_SIL_BATTERY_LANDING  docs/record/fig/sim_sil_battery_landing.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_battery_landing.m')"
%
% Scenario 7: a 0.5 m hover while the cell discharges through 3.30 V (throttle cap) and 3.15 V (committed
% landing). Top: cell voltage, as loaded and as Betaflight reports it. Middle: companion throttle on both
% thrust curves. Bottom: height.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s07_low_battery_vendor_gate3');
A = ss_read('s07_low_battery_squared_gate3');
tcap = B.t(find(B.batt_cap == 1, 1));
tland = B.t(find(B.mode == 3 & B.t > 20, 1));
xl = [20 292];

f = pf_figure(6.4, 6.3);

% --------------------------------------------------------------- voltage --
ax = pf_axes(f, [0.095 0.695 0.62 0.275]);
yl = [3.05 3.40];
k = B.t >= xl(1) & B.v_rep > 0.5;
plot(ax, xl, [3.30 3.30], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, xl, [3.15 3.15], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, B.t(k), B.v_cell(k), '-', 'Color', S.light, 'LineWidth', 0.5);
stairs(ax, B.t(k), B.v_rep(k), '-', 'Color', S.accent, 'LineWidth', 1.0);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'cell voltage (V)');
text(ax, 160, 3.30, 'throttle cap below 3.30 V', 'Color', S.mid, 'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
text(ax, 24, 3.15, 'landing below 3.15 V', 'Color', S.mid, 'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
ss_vmark(ax, tcap, 'cap', 'top');
ss_vmark(ax, tland, 'landing', 'top');
pf_endlabels(ax, [xl(2) xl(2)], [3.20 3.11], {'as reported (0.01 V, 2 Hz)', 'at the cell'}, {S.accent, S.mid}, 11);

% -------------------------------------------------------------- throttle --
ax = pf_axes(f, [0.095 0.395 0.62 0.26]);
yl = [0.3 0.95];
plot(ax, xl, [0.85 0.85], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, A.t, A.thr_fw, '-', 'Color', S.dark, 'LineWidth', 0.4);
plot(ax, B.t, B.thr_fw, '-', 'Color', S.accent, 'LineWidth', 0.4);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'companion throttle');
ss_vmark(ax, tcap, '', 'top'); ss_vmark(ax, tland, '', 'top');
text(ax, 24, 0.86, 'max\_throttle 0.85', 'Color', S.mid, 'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5, ...
     'BackgroundColor', 'w', 'Margin', 0.5);
kB = B.t > 200 & B.t < tland; kA = A.t > 200 & A.t < tland;
pf_endlabels(ax, [xl(2) xl(2)], [mean(B.thr_fw(kB)) mean(A.thr_fw(kA))], {'curve b', 'curve a'}, ...
    {S.accent, S.dark}, 11);

% ---------------------------------------------------------------- height --
ax = pf_axes(f, [0.095 0.085 0.62 0.27]);
yl = [0 0.9];
ss_band(ax, xl, 0.4, 0.6);
plot(ax, A.t, A.z, '-', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, B.t, B.z, '-', 'Color', S.accent, 'LineWidth', 0.9);
xlim(ax, xl); ylim(ax, yl);
xlabel(ax, 'time since power-up (s)');
ylabel(ax, 'height (m)');
ss_vmark(ax, tcap, '', 'top'); ss_vmark(ax, tland, '', 'top');
text(ax, 24, 0.4, '0.5 m \pm 0.1 m', 'Color', S.mid, 'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2)], [0.56 0.44], {'curve b', 'curve a'}, {S.accent, S.dark}, 11);

ss_note(f, 'cell starts at 3.34 V loaded; curve a: thrust as output squared; curve b: vendor points');
ss_export(f, 'sim_sil_battery_landing');
