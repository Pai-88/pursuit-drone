% SIM_SIL_SURFACE_STEP  docs/record/fig/sim_sil_surface_step.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_surface_step.m')"
%
% Scenario 10: a surface 0.3 m high (a table edge) comes under the aircraft in a 0.5 m hover. Top: height
% above the floor, the surface, and the companion's height estimate referred to the floor. Bottom: throttle.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s10_surface_step_vendor_gate3');
t0 = 30.0;
xl = [-0.5 2.5];
t = B.t - t0;
k = t >= xl(1) - 0.1 & t <= xl(2) + 0.1;

f = pf_figure(6.4, 5.0);

ax = pf_axes(f, [0.095 0.52 0.62 0.45]);
yl = [0 1.0];
patch(ax, [0 xl(2) xl(2) 0], [0 0 0.3 0.3], S.grid, 'EdgeColor', 'none');
plot(ax, t(k), B.h_est(k) + B.surf(k), '-', 'Color', S.dark, 'LineWidth', 0.9);
plot(ax, t(k), B.z(k), '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'height above the floor (m)');
text(ax, 1.25, 0.15, 'surface, 0.3 m', 'Color', S.mid, 'HorizontalAlignment', 'center', 'FontSize', S.fs - 0.5);
tr = t(find(t > 0 & B.h_est < 0.35, 1));
ss_vmark(ax, tr, sprintf('re-seat, %.2f s', tr), 'top');
ie = find(t >= xl(2), 1);
pf_endlabels(ax, [xl(2) xl(2)], [B.z(ie) + 0.06, B.z(ie) - 0.06], {'height', 'estimate + surface'}, ...
    {S.accent, S.dark}, 11);

ax = pf_axes(f, [0.095 0.095 0.62 0.375]);
yl = [0 1.0];
plot(ax, xl, [0.85 0.85], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, xl, [0.15 0.15], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, t(k), B.thr_fw(k), '-', 'Color', S.accent, 'LineWidth', 1.0);
xlim(ax, xl); ylim(ax, yl);
xlabel(ax, 'time since the surface arrived (s)');
ylabel(ax, 'companion throttle (0 to 1)');
ss_vmark(ax, tr, '', 'top');
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [0.85 B.thr_fw(ie) 0.15], {'max\_throttle 0.85', 'curve b', 'in-air floor 0.15'}, ...
    {S.mid, S.accent, S.mid}, 11);

ss_note(f, 'curve b; the surface is stepped under a hovering aircraft');
ss_export(f, 'sim_sil_surface_step');
