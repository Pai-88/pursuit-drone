% LAG_STABILITY  docs/media/lag_stability.png from docs/media/lag_stability.csv
%
%   python sim/flight/lag_sweep.py        (writes the CSV)
%   matlab -batch "run('tools/figures/lag_stability.m')"
%
% Top: residual pitch oscillation against transport delay in the vision loop,
% with and without attitude compensation. Bottom: the tracking-error step
% response at one delay, both arms.

T = pf_read('lag_stability');
S = pf_style();

[d0, r0] = pf_get(T, 'sweep', 'no_comp');
[d1, r1] = pf_get(T, 'sweep', 'with_comp');
[t0, e0] = pf_get(T, 'trace', 'no_comp');
[t1, e1] = pf_get(T, 'trace', 'with_comp');
dly   = pf_meta(T, 'trace_delay_ms');
hunt  = pf_meta(T, 'hunting_deg');
meas  = pf_meta(T, 'measured_delay_ms');
stepT = pf_meta(T, 'step_at_s');
stepD = pf_meta(T, 'target_step_deg');

f = pf_figure(6.4, 5.6);

% ------------------------------------------------------------- delay sweep --
ax = pf_axes(f, [0.10 0.585 0.60 0.385]);
xl = [0 ceil(max(d0) / 25) * 25];
yl = [-1.5 36];
plot(ax, xl, [hunt hunt], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, [meas meas], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, d0, r0, '-o', 'Color', S.dark, 'LineWidth', S.lw, ...
     'MarkerSize', 3.5, 'MarkerFaceColor', S.dark);
plot(ax, d1, r1, '-s', 'Color', S.accent, 'LineWidth', S.lw, ...
     'MarkerSize', 3.8, 'MarkerFaceColor', S.accent);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'transport delay (ms)');
ylabel(ax, 'residual oscillation, peak to peak (deg)');
text(ax, meas, yl(2), sprintf('  measured round trip, %g ms', meas), ...
     'Color', S.mid, 'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
pf_endlabels(ax, [d0(end) d1(end) xl(2)], [r0(end) r1(end) hunt], ...
    {'no attitude compensation', 'with compensation', ...
     sprintf('%g deg, visible hunting', hunt)}, ...
    {S.dark, S.accent, S.mid}, 10);

% ----------------------------------------------------------- step response --
ax = pf_axes(f, [0.10 0.085 0.60 0.385]);
yl = [-6 14.5];
plot(ax, [0 max(t0)], [0 0], '-', 'Color', S.light, 'LineWidth', 0.6);
plot(ax, [stepT stepT], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, t0, e0, '-', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, t1, e1, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(t0)]); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time (s)');
ylabel(ax, 'tracking error (deg)');
text(ax, stepT, yl(2), sprintf('  %g deg target step', stepD), ...
     'Color', S.mid, 'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
tail = t0 >= max(t0) - 1;                  % centre of the sustained swing
pf_endlabels(ax, [t0(end) t1(end)], [mean(e0(tail)) e1(end)], ...
    {sprintf('no compensation, %g ms', dly), ...
     sprintf('with compensation, %g ms', dly)}, ...
    {S.dark, S.accent}, 10);

pf_export(f, 'lag_stability');
