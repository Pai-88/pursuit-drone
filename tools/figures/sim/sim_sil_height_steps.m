% SIM_SIL_HEIGHT_STEPS  docs/record/fig/sim_sil_height_steps.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_height_steps.m')"
%
% Scenario 2: height setpoint steps 0.5 to 0.8 to 0.5 m, then 1.5 m commanded against the 1.0 m ceiling.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s02_height_steps_vendor_gate3');
A = ss_read('s02_height_steps_squared_gate3');

f = pf_figure(6.4, 3.3);
ax = pf_axes(f, [0.095 0.165 0.60 0.80]);
xl = [14 68]; yl = [0.3 1.62];
k = B.t >= xl(1);
plot(ax, xl, [1 1], '--', 'Color', S.mid, 'LineWidth', 0.7);
stairs(ax, B.t(k), B.cmd_alt(k), ':', 'Color', S.mid, 'LineWidth', 1.0);
plot(ax, A.t, A.z, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, B.t, B.z, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time since power-up (s)');
ylabel(ax, 'height (m)');
text(ax, 49, 1.5, 'commanded 1.5 m', 'Color', S.mid, 'HorizontalAlignment', 'center', ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
text(ax, 67.6, 1.0, 'ceiling 1.0 m', 'Color', S.mid, 'HorizontalAlignment', 'right', ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
text(ax, 24, 0.9, 'commanded height', 'Color', S.mid, 'HorizontalAlignment', 'center', ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2)], [0.56 0.44], {'curve b', 'curve a'}, {S.accent, S.dark}, 11);

ss_note(f, 'curve a: thrust as output squared; curve b: through the vendor points');
ss_export(f, 'sim_sil_height_steps');
