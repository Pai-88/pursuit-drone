% SIM_SIL_RANGE_LOSS  docs/record/fig/sim_sil_range_loss.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_range_loss.m')"
%
% Scenario 8: the 3901-L0X stops giving a distance in a settled hover. Top: height from 1.0 m and from 0.5 m.
% Bottom: the companion's throttle: hover - 0.06 for 1.5 s, then the 0.8 s ramp.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B1 = ss_read('s08_range_loss_100cm_vendor_gate3');
B5 = ss_read('s08_range_loss_050cm_vendor_gate3');
A1 = ss_read('s08_range_loss_100cm_squared_gate3');
A5 = ss_read('s08_range_loss_050cm_squared_gate3');
t0 = 30.0;
xl = [-0.5 3.2];
td = @(T) T.t(find(T.on_ground == 1 & T.t > t0, 1)) - t0;
vt = @(T) -min(T.vz(T.t > t0 & T.t < t0 + 3));

f = pf_figure(6.4, 5.0);

% ---------------------------------------------------------------- height --
ax = pf_axes(f, [0.095 0.52 0.62 0.45]);
yl = [0 1.2];
plot(ax, A1.t - t0, A1.z, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, A5.t - t0, A5.z, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, B1.t - t0, B1.z, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, B5.t - t0, B5.z, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'height (m)');
ss_vmark(ax, 0, 'range lost', 'top');
plot(ax, [td(B1) td(B5)], [0 0], 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.accent, ...
     'LineWidth', 1.0, 'Clipping', 'off');
pf_label(ax, td(B1), 0, sprintf('%.1f m/s', vt(B1)), S.accent, 'left', 'bottom', 5, 4);
pf_label(ax, td(B5), 0, sprintf('%.1f m/s', vt(B5)), S.accent, 'right', 'bottom', -6, 4);
pf_label(ax, -0.45, 1.0, 'from 1.0 m', S.mid, 'left', 'bottom', 0, 5);
pf_label(ax, -0.45, 0.5, 'from 0.5 m', S.mid, 'left', 'bottom', 0, 5);
pf_endlabels(ax, [xl(2) xl(2)], [0.62 0.50], ...
    {sprintf('curve b, touchdown %.1f and %.1f m/s', vt(B5), vt(B1)), ...
     sprintf('curve a, touchdown %.1f and %.1f m/s', vt(A5), vt(A1))}, {S.accent, S.dark}, 11);

% -------------------------------------------------------------- throttle --
ax = pf_axes(f, [0.095 0.095 0.62 0.375]);
yl = [0 0.8];
plot(ax, A1.t - t0, A1.thr_fw, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, B1.t - t0, B1.thr_fw, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time since the range was lost (s)');
ylabel(ax, 'companion throttle (0 to 1)');
ss_vmark(ax, 0, '', 'top');
ss_vmark(ax, 1.5, 'ramp, 0.8 s', 'top');
kB = B1.t - t0 > 0.2 & B1.t - t0 < 1.4; kA = A1.t - t0 > 0.2 & A1.t - t0 < 1.4;
pf_label(ax, 0.75, mean(B1.thr_fw(kB)), 'hover - 0.06 for 1.5 s', S.accent, 'center', 'top', 0, -4);
pf_label(ax, 0.75, mean(A1.thr_fw(kA)), 'hover - 0.06 for 1.5 s', S.dark, 'center', 'bottom', 0, 4);
pf_endlabels(ax, [xl(2) xl(2)], [0.42 0.30], {'curve b', 'curve a'}, {S.accent, S.dark}, 11);

ss_note(f, 'range lost 26 s after the hand-over; throttle traces from 1.0 m');
ss_export(f, 'sim_sil_range_loss');
