% CHART_CFD_VALIDATION  docs/record/fig/chart_cfd_validation.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_cfd_validation.m')"
%
% Open-rotor actuator-disk simulation against momentum theory for the same blade loading, on three meshes
% (docs/deploy/AERO_STUDY_2026-11-18.md section 4.3). A simulation checked against theory, not against a
% measurement; the ducted runs of the same study are not validated.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_cfd_validation');
S = pf_style();

[cells, P] = pf_get(T, 'cfd', 'face_flux');              % cells, W
[~, ratio] = pf_get(T, 'ratio', 'face_flux');            % simulation / momentum theory
pMom   = pf_meta(T, 'p_mom_w');
thrust = pf_meta(T, 'thrust_n');
x = cells / 1000;

f = pf_figure(5.2, 3.2);
ax = pf_axes(f, [0.115 0.165 0.60 0.79]);
xl = [0 100];
yl = [1.74 1.92];
plot(ax, xl, [pMom pMom], '--', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, x, P, '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 4.5, 'MarkerFaceColor', S.accent);
xlim(ax, xl); ylim(ax, yl);
yticks(ax, 1.74:0.04:1.90);
yticklabels(ax, compose('%.2f', 1.74:0.04:1.90));
ax.YGrid = 'on';
xlabel(ax, 'mesh size (thousand cells)');
ylabel(ax, 'induced power, simulation (W)');

pf_label(ax, x(1), P(1), sprintf('+%.1f %% over theory', (ratio(1) - 1) * 100), S.accent, 'left', 'bottom', -14, 5);
for i = 2:numel(x)
    pf_label(ax, x(i), P(i), sprintf('+%.1f %%', (ratio(i) - 1) * 100), S.accent, 'center', 'bottom', 0, 5);
end
pf_label(ax, xl(2), P(end), {'actuator-disk', 'simulation'}, S.accent, 'left', 'middle', 6, 0);
pf_label(ax, xl(2), pMom, {'momentum theory,', sprintf('%.3f W', pMom)}, S.mid, 'left', 'middle', 6, 0);
pf_label(ax, xl(1), yl(2), sprintf('open rotor, %.3f N of thrust on the disk', thrust), S.dark, 'left', 'top', 6, -3);

rec_export(f, 'chart_cfd_validation');
