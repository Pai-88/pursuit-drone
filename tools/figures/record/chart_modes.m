% CHART_MODES  docs/record/fig/chart_modes.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_modes.m')"
%
% The first five elastic modes of the frame (cad/frame_b/out/fe_v33_summary.json) with the rotor rotation frequency
% at hover and the blade-pass frequency (sim/duct_cfd/aero_study_results.json), on a log frequency axis. Model
% results: nothing is built or measured. Frame modes above the fifth are not in the summary.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_modes');
S = pf_style();

F = T(T.panel == "frame", :);
Q = T(T.panel == "rotor", :);
nf = height(F); nq = height(Q);
rowF = (nq + nf:-1:nq + 1)' + 1.0;                       % frame modes on top, a gap, then the rotor rows
rowQ = (nq:-1:1)';
ratio  = pf_meta(T, 'ratio_rotation_to_top_mode');
thrust = pf_meta(T, 'hover_thrust_g');
[fTop, iTop] = max(F.y);
fRot = Q.y(Q.series == "rotation");
rRot = rowQ(Q.series == "rotation");

f = pf_figure(5.2, 3.2);
ax = pf_axes(f, [0.305 0.235 0.62 0.725]);
set(ax, 'XScale', 'log');
xl = [50 1500];
yl = [0.4 max(rowF) + 0.6];
xlim(ax, xl); ylim(ax, yl);
xticks(ax, [50 100 200 500 1000]);
xticklabels(ax, compose('%d', [50 100 200 500 1000]));
ax.XGrid = 'on'; ax.XMinorGrid = 'off'; ax.XMinorTick = 'off';
ax.YAxis.Visible = 'off';

% how far the rotation frequency sits above the highest listed frame mode
yd = rRot + 0.62;
plot(ax, [fTop fTop], [rowF(iTop) yd], '-', 'Color', S.mid, 'LineWidth', 0.6);
plot(ax, [fRot fRot], [rRot yd], '-', 'Color', S.mid, 'LineWidth', 0.6);
plot(ax, [fTop fRot], [yd yd], '-', 'Color', S.mid, 'LineWidth', 0.6);
pf_label(ax, sqrt(fTop * fRot), yd, sprintf('%.1f times mode %d', ratio, F.x(iTop)), S.dark, 'center', 'bottom', 0, 2);

plot(ax, F.y, rowF, 'o', 'Color', S.dark, 'MarkerFaceColor', S.dark, 'MarkerSize', 5);
plot(ax, Q.y, rowQ, 'o', 'Color', S.accent, 'MarkerFaceColor', S.accent, 'MarkerSize', 5);
for i = 1:nf
    pf_label(ax, F.y(i), rowF(i), sprintf('%.1f Hz', F.y(i)), S.ink, 'left', 'middle', 7, 0);
end
for i = 1:nq
    pf_label(ax, Q.y(i), rowQ(i), sprintf('%.0f Hz', Q.y(i)), S.accent, 'left', 'middle', 7, 0);
end
rec_rowlabels(ax, [rowF; rowQ], cellstr([F.label; Q.label]), ...
              [repmat({S.ink}, nf, 1); repmat({S.accent}, nq, 1)]);
pf_label(ax, xl(2), yl(2), {'hover speed from the', 'blade-element model,', sprintf('%.2f g per rotor', thrust)}, ...
         S.dark, 'right', 'top', -4, -6);
xlabel(ax, {'frequency (Hz)', 'model results; frame modes above the fifth are not listed'});

rec_export(f, 'chart_modes');
