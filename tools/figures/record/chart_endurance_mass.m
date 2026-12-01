% CHART_ENDURANCE_MASS  docs/record/fig/chart_endurance_mass.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_endurance_mass.m')"
%
% Estimated hover endurance against all-up mass, from the model of docs/deploy/DEPLOY_CORE.md section 3: the band
% between the low and the high usable share of the cell energy, the aircraft, and the two cases with the onboard
% vision option, which carry more power. An estimate: nothing is built or measured.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_endurance_mass');
S = pf_style();

[m, lo] = pf_get(T, 'band', 'usable_lo');
[~, hi] = pf_get(T, 'band', 'usable_hi');
target = pf_meta(T, 'target_min');
uLo    = pf_meta(T, 'usable_lo_pct');
uHi    = pf_meta(T, 'usable_hi_pct');
wh     = pf_meta(T, 'cell_wh');
extra  = pf_meta(T, 'vision_extra_w');
[m1, t1] = pf_get(T, 'mark', 'aircraft');                % two rows each: low and high usable share
[m2, t2] = pf_get(T, 'mark', sprintf('vision_%g', pf_meta(T, 'vision_light_g')));
[m3, t3] = pf_get(T, 'mark', sprintf('vision_%g', pf_meta(T, 'vision_heavy_g')));

f = pf_figure(5.2, 3.2);
ax = pf_axes(f, [0.105 0.165 0.655 0.79]);
xl = [m(1) m(end)];
yl = [14 28];
fill(ax, [m; flipud(m)], [lo; flipud(hi)], S.light, 'EdgeColor', 'none', 'FaceAlpha', 0.45);
plot(ax, xl, [target target], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, m, lo, '-', 'Color', S.dark, 'LineWidth', 0.9);
plot(ax, m, hi, '-', 'Color', S.dark, 'LineWidth', 0.9);

% range between the two usable shares at one mass, with the marker at its middle
cap = 0.4;                                               % half width of the end caps, g
marks = {m2, t2, S.ink, 'w'; m3, t3, S.ink, 'w'; m1, t1, S.accent, S.accent};
for i = 1:size(marks, 1)
    [mm, tt, col, face] = marks{i, :};
    plot(ax, mm, tt, '-', 'Color', col, 'LineWidth', 1.4);
    plot(ax, mm(1) + cap * [-1 1], tt([1 1]), '-', 'Color', col, 'LineWidth', 1.4);
    plot(ax, mm(1) + cap * [-1 1], tt([2 2]), '-', 'Color', col, 'LineWidth', 1.4);
    plot(ax, mm(1), mean(tt), 'o', 'Color', col, 'MarkerFaceColor', face, 'MarkerSize', 4.5, 'LineWidth', 1.0);
end

xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'all-up mass (g)');
ylabel(ax, 'estimated hover endurance (min)');

pf_label(ax, m1(1), max(t1), sprintf('aircraft, %g g: %.1f to %.1f min', m1(1), min(t1), max(t1)), ...
         S.accent, 'left', 'bottom', 5, 3);
pf_label(ax, m2(1), min(t2), {sprintf('with the onboard vision option, %g g:', m2(1)), ...
         sprintf('%.1f to %.1f min', min(t2), max(t2))}, S.ink, 'right', 'middle', -6, 0);
pf_label(ax, m3(1), min(t3), {sprintf('with the onboard vision option, %g g:', m3(1)), ...
         sprintf('%.1f to %.1f min', min(t3), max(t3))}, S.ink, 'right', 'top', -6, -3);
pf_label(ax, xl(1), yl(1), sprintf('onboard vision option: %.1f W more', extra), ...
         S.dark, 'left', 'bottom', 6, 4);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [hi(end) lo(end) target], ...
    {sprintf('%g %% of %.1f Wh', uHi, wh), sprintf('%g %% of %.1f Wh', uLo, wh), ...
     sprintf('%g min target', target)}, {S.dark, S.dark, S.mid}, 11);

rec_export(f, 'chart_endurance_mass');
