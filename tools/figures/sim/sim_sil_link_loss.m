% SIM_SIL_LINK_LOSS  docs/record/fig/sim_sil_link_loss.{pdf,png}
%
%   sim/deploy_sil/run_all.sh
%   matlab -batch "run('tools/figures/sim/sim_sil_link_loss.m')"
%
% Scenario 4: the laptop goes quiet in a 1.0 m hover. Top: height against time since the last command, with
% the schedule the documents give (0.4 s timeout, 2.0 s hold, 0.6 m/s descent). Bottom: companion throttle.

addpath(fileparts(mfilename('fullpath')));
ss_paths(); S = pf_style();
B = ss_read('s04_link_loss_100cm_vendor_gate3');
A = ss_read('s04_link_loss_100cm_squared_gate3');
t0B = B.t(find(B.new_cmd == 1 & B.t < 30.2, 1, 'last'));
t0A = A.t(find(A.new_cmd == 1 & A.t < 30.2, 1, 'last'));
tb = B.t - t0B; ta = A.t - t0A;
tdB = tb(find(B.on_ground == 1 & tb > 1, 1)); tdA = ta(find(A.on_ground == 1 & ta > 1, 1));
tH = tb(find(B.mode == 2 & tb > 0, 1));        % HOLD
tD = tb(find(B.mode == 3 & tb > 0, 1));        % DESCEND
tG = tb(find(B.mode == 4 & tb > 0, 1));        % GROUNDED
xl = [-1 7];

f = pf_figure(6.4, 5.0);

% ---------------------------------------------------------------- height --
ax = pf_axes(f, [0.095 0.52 0.62 0.45]);
yl = [0 1.2];
plot(ax, [xl(1) 2.4 2.4 + 1.0 / 0.6], [1 1 0], '--', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, ta, A.z, '-', 'Color', S.dark, 'LineWidth', 1.0);
plot(ax, tb, B.z, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, tdB, 0, 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.accent, 'LineWidth', 1.0, ...
     'Clipping', 'off');
xlim(ax, xl); ylim(ax, yl);
ax.XTickLabel = [];
ylabel(ax, 'height (m)');
ss_vmark(ax, 0, 'last command', 'bottom');
ss_vmark(ax, tH, 'HOLD', 'top');
ss_vmark(ax, tD, 'DESCEND', 'top');
pf_label(ax, 2.4 + 0.75 / 0.6, 0.25, 'first estimate: 0.6 m/s, about 4 s', S.mid, 'right', 'middle', -5, 0);
pf_label(ax, tdB, 0, sprintf('touchdown %.1f s', tdB), S.accent, 'left', 'bottom', 5, 3);
pf_endlabels(ax, [xl(2) xl(2)], [0.62 0.50], {'curve b', 'curve a'}, {S.accent, S.dark}, 11);

% -------------------------------------------------------------- throttle --
ax = pf_axes(f, [0.095 0.095 0.62 0.375]);
yl = [0 0.9];
plot(ax, ta, A.thr_fw, '-', 'Color', S.dark, 'LineWidth', 0.6);
plot(ax, tb, B.thr_fw, '-', 'Color', S.accent, 'LineWidth', 0.6);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xlabel(ax, 'time since the last command (s)');
ylabel(ax, 'companion throttle (0 to 1)');
ss_vmark(ax, 0, '', 'top'); ss_vmark(ax, tH, '', 'top'); ss_vmark(ax, tD, '', 'top');
ss_vmark(ax, tG, 'GROUNDED', 'top');
k = tb < 0 & tb > -1; j = ta < 0 & ta > -1;
pf_label(ax, -0.9, min(B.thr_fw(k)), 'curve b', S.accent, 'left', 'top', 0, -3);
pf_label(ax, -0.9, max(A.thr_fw(j)), 'curve a', S.dark, 'left', 'bottom', 0, 3);

ss_note(f, 'hover at the 1.0 m ceiling, cell full');
ss_export(f, 'sim_sil_link_loss');
