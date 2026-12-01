% SIM_SIL_FOLLOW_STANDOFF  docs/record/fig/sim_sil_follow_standoff.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_follow_standoff.m')"
%
% Scenario 11: the ground station's follow controller in the loop. The person stands, walks away at 1.2 m/s,
% stops, turns 90 deg and walks, stops. Top: standoff against the MIS-01 band, with the re-verification
% schedule as built and with it switched off. Bottom: the pitch command the laptop sent (as built).

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s11_follow_asbuilt_vendor_gate3');
N = ss_read('s11_follow_noreverify_vendor_gate3');
xl = [8 72];
ph = [15 35 43 53];

f = pf_figure(6.4, 5.4);

% -------------------------------------------------------------- standoff --
ax = pf_axes(f, [0.095 0.47 0.62 0.49]);
yl = [1.5 4.6];
ss_band(ax, xl, 2.5, 3.5);
plot(ax, xl, [3 3], '-', 'Color', S.light, 'LineWidth', 0.6);
k = B.t >= xl(1);
stairs(ax, B.t(k), B.standoff_sp(k), ':', 'Color', S.accent, 'LineWidth', 0.9);
plot(ax, N.t, N.range_true, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, B.t, B.range_true, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'standoff, aircraft to person (m)');
for x = ph, plot(ax, [x x], yl, ':', 'Color', S.mid, 'LineWidth', 0.8); end
lab = {'stands', 'walks away, 1.2 m/s', 'stops', 'turns, walks', 'stands'};
xc = [11.5 25 39 48 62.5];
for i = 1:5
    text(ax, xc(i), yl(2), lab{i}, 'Color', S.mid, 'HorizontalAlignment', 'center', ...
         'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
end
text(ax, 71.6, 2.5, 'MIS-01: 3.0 m \pm 0.5 m', 'Color', S.mid, 'HorizontalAlignment', 'right', ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
i1 = find(B.reverifying == 1 & B.t > 20, 1);
pf_label(ax, B.t(i1) + 4, 1.87, 're-verify setpoint 1.87 m', S.accent, 'center', 'top', 0, -3);
pf_endlabels(ax, [xl(2) xl(2)], [3.25 2.75], {'as built (re-verification)', 're-verification off'}, ...
    {S.accent, S.dark}, 11);

% ---------------------------------------------------------- pitch command --
ax = pf_axes(f, [0.095 0.095 0.62 0.325]);
yl = [-14 14];
plot(ax, xl, [12 12], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, xl, [-12 -12], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, B.t, B.cmd_pitch, '-', 'Color', S.accent, 'LineWidth', 0.5);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on'; ax.YTick = -12:6:12;
xlabel(ax, 'time since power-up (s)');
ylabel(ax, 'pitch command (deg, + forward)');
for x = ph, plot(ax, [x x], yl, ':', 'Color', S.mid, 'LineWidth', 0.8); end
pf_endlabels(ax, [xl(2) xl(2)], [12 0], {'follow limit 12 deg', 'as built'}, {S.mid, S.accent}, 11);

ss_note(f, 'curve b; drag 0.08 N per m/s; detection latency 100 ms; box noise 3 px; lens taken as calibrated');
ss_export(f, 'sim_sil_follow_standoff');
