% EL_BATTERY  docs/record/fig/sim_el_battery.{pdf,png} from sim/electrical/out/q5_*.csv
%
%   sim/electrical/run_all.sh          (netlist q5_battery_path.cir, then this script)
%
% Top: voltage at the board's battery pads against load current for three open-circuit voltages,
% with the throttle-cap (3.30 V) and landing (3.15 V) thresholds.
% Bottom: the same node through a step from 7 A to 24 A lasting 0.5 s.
% Design calculation, nothing built.

P = el_setup();
S = pf_style();

L41 = el_read(P, 'q5_load_oc41');    % load (A), board (V), cell terminal (V)
L37 = el_read(P, 'q5_load_oc37');
L34 = el_read(P, 'q5_load_oc34');
T41 = el_read(P, 'q5_step_oc41');    % time (s), board (V), step (A)
T37 = el_read(P, 'q5_step_oc37');
T34 = el_read(P, 'q5_step_oc34');
TH  = el_read(P, 'q5_thresholds');   % load (A), open-circuit V where the board reads 3.30 V, 3.15 V

cap = 3.30; land = 3.15;

f = pf_figure(6.4, 6.0);
mk = {'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'LineWidth', 1.0};
at = @(M, x) interp1(M(:, 1), M(:, 2), x);

% ----------------------------------------------------------------- load ----
ax = pf_axes(f, [0.10 0.60 0.60 0.38]);
xl = [0 30]; yl = [2.4 4.3];
xlim(ax, xl); ylim(ax, yl);
for x = [7 24]
    plot(ax, [x x], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
end
plot(ax, xl, [cap cap],   '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [land land], '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, L41(:, 1), L41(:, 2), '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, L34(:, 1), L34(:, 2), '-', 'Color', S.mid,    'LineWidth', S.lw);
plot(ax, L37(:, 1), L37(:, 2), '-', 'Color', S.accent, 'LineWidth', S.lw);
for x = [7 24]
    plot(ax, x, at(L41, x), mk{:}, 'MarkerEdgeColor', S.ink);
    plot(ax, x, at(L34, x), mk{:}, 'MarkerEdgeColor', S.mid);
    plot(ax, x, at(L37, x), mk{:}, 'MarkerEdgeColor', S.accent);
end
xlabel(ax, 'load current (A)');
ylabel(ax, 'voltage at the board (V)');
pf_label(ax, 7,  yl(1), '7 A hover', S.mid, 'left', 'bottom', 3, 2);
pf_label(ax, 24, yl(1), '24 A, 70 % output limit', S.mid, 'right', 'bottom', -3, 2);
pf_label(ax, 10, at(L41, 10),   '4.1 V open circuit', S.ink,    'left', 'bottom', 0, 4);
pf_label(ax, 10, at(L37, 10),   '3.7 V open circuit', S.accent, 'left', 'bottom', 0, 4);
pf_label(ax, 10, at(L34, 18.5), '3.4 V open circuit', S.mid,    'left', 'top',    0, -3);
pf_endlabels(ax, [xl(2) xl(2)], [cap land], ...
    {sprintf('%.2f V throttle cap', cap), sprintf('%.2f V landing', land)}, {S.dark, S.dark}, 12);

% ----------------------------------------------------------------- step ----
ax = pf_axes(f, [0.10 0.165 0.60 0.33]);
xl = [0 1]; yl = [2.4 4.2];
xlim(ax, xl); ylim(ax, yl);
plot(ax, xl, [cap cap],   '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [land land], '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, T41(:, 1), T41(:, 2), '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, T34(:, 1), T34(:, 2), '-', 'Color', S.mid,    'LineWidth', S.lw);
plot(ax, T37(:, 1), T37(:, 2), '-', 'Color', S.accent, 'LineWidth', S.lw);
xlabel(ax, 'time (s)');
ylabel(ax, 'voltage at the board (V)');
pf_label(ax, 0.35, yl(2), '24 A for 0.5 s from a 7 A hover', S.mid, 'center', 'top', 0, -2);
D = {T41, T37, T34}; col = {S.ink, S.accent, S.mid};
for j = 1:3
    [v, q] = min(D{j}(:, 2));
    plot(ax, D{j}(q, 1), v, mk{:}, 'MarkerEdgeColor', col{j});
    if j == 1
        pf_label(ax, D{j}(q, 1), v, sprintf('%.2f V', v), col{j}, 'right', 'bottom', -5, 4);
    else
        pf_label(ax, D{j}(q, 1), v, sprintf('%.2f V', v), col{j}, 'right', 'top', -5, -3);
    end
end
pf_label(ax, 0.64, T41(end, 2), '4.1 V open circuit', S.ink,    'left', 'bottom', 0, 3);
pf_label(ax, 0.64, T37(end, 2), '3.7 V open circuit', S.accent, 'left', 'bottom', 0, 3);
pf_label(ax, 0.64, 3.03, '3.4 V open circuit', S.mid, 'left', 'top', 0, 0);
pf_endlabels(ax, [xl(2) xl(2)], [cap land], ...
    {sprintf('%.2f V throttle cap', cap), sprintf('%.2f V landing', land)}, {S.dark, S.dark}, 12);

fprintf('q5: board at 7 / 8.4 / 24 A: %.3f %.3f %.3f V (3.7 V open circuit)\n', at(L37, 7), at(L37, 8.4), at(L37, 24));
fprintf('q5: 7 A hover reads %.2f V at %.3f V open circuit and %.2f V at %.3f V\n', cap, TH(1, 2), land, TH(1, 3));

el_note(f, sprintf(['Path 27.0 mOhm: cell 17 (8 at once, 9 with a 0.2 s time constant, assumed), tabs, leads, XT30 and pigtail 10.0.\n' ...
    'A 7 A hover reads %.2f V at %.2f V open circuit and %.2f V at %.2f V.'], ...
    cap, TH(1, 2), land, TH(1, 3)));

el_export(f, P, 'battery');
