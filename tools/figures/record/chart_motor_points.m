% CHART_MOTOR_POINTS  docs/record/fig/chart_motor_points.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_motor_points.m')"
%
% Thrust against power for one motor and prop. Two different quantities, so two series that are not joined: the
% vendor table points as electrical power, and the nominal blade-element model points as shaft power. The line is
% the hover thrust per motor of the aircraft. Vendor data and model results: nothing is built or measured.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_motor_points');
S = pf_style();

[pv, tv] = pf_get(T, 'vendor', 'electrical');            % W, g
[pb, tb] = pf_get(T, 'bemt', 'shaft');
V = T(T.panel == "vendor", :);
hov  = pf_meta(T, 'hover_thrust_g');
m1   = pf_meta(T, 'aircraft_mass_g');
tb0  = pf_meta(T, 'bemt_hover_thrust_g');

f = pf_figure(5.2, 3.2);
ax = pf_axes(f, [0.105 0.165 0.615 0.79]);
xl = [0 45];
yl = [0 120];
plot(ax, xl, [hov hov], '--', 'Color', S.accent, 'LineWidth', 0.9);
plot(ax, pb, tb, 's', 'Color', S.dark, 'MarkerFaceColor', 'w', 'MarkerSize', 5.5, 'LineWidth', 1.1);
plot(ax, pv, tv, 'o', 'Color', S.ink, 'MarkerFaceColor', S.ink, 'MarkerSize', 5);
xlim(ax, xl); ylim(ax, yl);
xticks(ax, 0:10:40); yticks(ax, 0:20:120);
ax.XGrid = 'on'; ax.YGrid = 'on';
xlabel(ax, 'power per motor (W)');
ylabel(ax, 'thrust per motor (g)');

[~, iv] = max(tv);                                       % each series is named at its highest point
[~, ib] = max(tb);
pf_label(ax, pv(iv), tv(iv), {'vendor table,', 'electrical power'}, S.ink, 'left', 'middle', 34, 0);
pf_label(ax, pb(ib), tb(ib), {'blade-element model,', 'shaft power'}, S.dark, 'right', 'middle', -8, 0);
for i = 1:height(V)
    if i == iv
        pf_label(ax, pv(i), tv(i), V.label(i), S.ink, 'right', 'top', 2, -7);
    else
        pf_label(ax, pv(i), tv(i), V.label(i), S.ink, 'left', 'middle', 7, 0);
    end
end
[~, i0] = min(tb);
pf_label(ax, pb(i0), tb(i0), sprintf('blade-element model, %.2f g per rotor', tb0), ...
         S.dark, 'left', 'top', 7, -2);
pf_label(ax, xl(2), hov, {sprintf('hover at %g g:', m1), sprintf('%.1f g per motor', hov)}, ...
         S.accent, 'left', 'middle', 6, 0);

rec_export(f, 'chart_motor_points');
