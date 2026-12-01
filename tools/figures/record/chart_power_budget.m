% CHART_POWER_BUDGET  docs/record/fig/chart_power_budget.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_power_budget.m')"
%
% Hover power budget of the v1 aircraft, from the model of docs/deploy/DEPLOY_CORE.md section 3: rotor power before
% the lip-duct saving, the saving, rotor power after it, avionics, and the total from the cell. An estimate: nothing
% is built or measured.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_power_budget');
S = pf_style();

B = T(T.panel == "bar", :);                              % each bar runs from x (W) to y (W)
n = height(B);
row = (n:-1:1)';                                         % first bar at the top
x0 = B.x; x1 = B.y;
mass   = pf_meta(T, 'mass_g');
volt   = pf_meta(T, 'cell_v');
iMotor = pf_meta(T, 'i_motor_a');
iCell  = pf_meta(T, 'i_cell_a');

f = pf_figure(5.2, 3.2);
ax = pf_axes(f, [0.285 0.235 0.645 0.72]);
xl = [0 30];
hb = 0.58;                                               % bar height, rows
xlim(ax, xl); ylim(ax, [0.45 n + 0.55]);
ax.XGrid = 'on';
for i = 1:n
    step = x1(i) - x0(i);
    if B.series(i) == "total"
        col = S.accent;
    elseif x0(i) == 0
        col = S.mid;
    elseif step < 0
        col = S.light;                                   % power taken off
    else
        col = S.dark;                                    % power added
    end
    rec_hbar(ax, row(i), min(x0(i), x1(i)), max(x0(i), x1(i)), hb, col);
    if i < n                                             % carry this bar's end level down to the next bar
        plot(ax, [x1(i) x1(i)], [row(i) - hb / 2, row(i + 1) + hb / 2], '-', 'Color', S.mid, 'LineWidth', 0.5);
    end
    if x0(i) == 0
        str = sprintf('%.1f W', x1(i));
    else
        str = sprintf('%+.1f W', step);
    end
    pf_label(ax, max(x0(i), x1(i)), row(i), str, S.ink, 'left', 'middle', 4, 0);
end
rec_rowlabels(ax, row, cellstr(B.label), repmat({S.ink}, n, 1));
xlabel(ax, {sprintf('electrical power in hover at %g g, estimate (W)', mass), ...
            sprintf('at %.1f V: %.2f A per motor, %.1f A from the cell', volt, iMotor, iCell)});

rec_export(f, 'chart_power_budget');
