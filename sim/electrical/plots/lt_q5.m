% LT_Q5  docs/record/fig/lt_q5.{pdf,png}: battery path, cell to the battery pads, in LTspice
%
%   python3 sim/electrical/ltspice/run_lt.py, then lt_all.m (or this script)
%
% Top: voltage at the board's battery pads against load current for three open-circuit voltages, with the
% throttle-cap (3.30 V) and landing (3.15 V) thresholds.
% Bottom: the same node through a step from 7 A to 24 A lasting 0.5 s.
% Lines: LTspice on the netlist of KiCad sheet 5. Circles: ngspice.

P = lt_setup();
S = pf_style();

L  = lt_read(P, 'lt_q5_load');       % voc_v, i_a, vboard_v, vcell_v
TH = lt_read(P, 'lt_q5_thresholds'); % i_a, voc_at_3v30_v, voc_at_3v15_v
ST = lt_read(P, 'lt_q5_step');       % voc_v, t_s, vboard_v, istp_a
NT = lt_ng(P, 'q5_table');           % ngspice: voc, i, vboard, drop, losses
N41 = lt_ng(P, 'q5_step_oc41');      % ngspice: time, board, step
N37 = lt_ng(P, 'q5_step_oc37');
N34 = lt_ng(P, 'q5_step_oc34');

cap = 3.30; land = 3.15;
voc = [4.1 3.7 3.4];
col = {S.ink, S.accent, S.mid};
f = pf_figure(6.4, 6.0);
mk = {'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'LineWidth', 1.0, 'LineStyle', 'none'};

% ----------------------------------------------------------------- load ----
ax = pf_axes(f, [0.10 0.60 0.60 0.38]);
xl = [0 30]; yl = [2.4 4.3];
xlim(ax, xl); ylim(ax, yl);
for x = [7 24]
    plot(ax, [x x], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
end
plot(ax, xl, [cap cap],   '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [land land], '--', 'Color', S.dark, 'LineWidth', 0.8);
for k = [1 3 2]
    r = L(abs(L.voc_v - voc(k)) < 1e-6, :);
    plot(ax, r.i_a, r.vboard_v, '-', 'Color', col{k}, 'LineWidth', S.lw);
    g = NT(abs(NT(:, 1) - voc(k)) < 1e-6, :);
    plot(ax, g(:, 2), g(:, 3), mk{:}, 'MarkerEdgeColor', col{k});
end
xlabel(ax, 'load current (A)');
ylabel(ax, 'voltage at the board (V)');
lt = @(k, x) interp1(L.i_a(abs(L.voc_v - voc(k)) < 1e-6), L.vboard_v(abs(L.voc_v - voc(k)) < 1e-6), x);
pf_label(ax, 7,  yl(1), '7 A hover', S.mid, 'left', 'bottom', 3, 2);
pf_label(ax, 24, yl(1), '24 A, 70 % output limit', S.mid, 'right', 'bottom', -3, 2);
pf_label(ax, 10, lt(1, 10),   '4.1 V open circuit', S.ink,    'left', 'bottom', 0, 4);
pf_label(ax, 10, lt(2, 10),   '3.7 V open circuit', S.accent, 'left', 'bottom', 0, 4);
pf_label(ax, 10, lt(3, 18.5), '3.4 V open circuit', S.mid,    'left', 'top',    0, -3);
pf_endlabels(ax, [xl(2) xl(2)], [cap land], ...
    {sprintf('%.2f V throttle cap', cap), sprintf('%.2f V landing', land)}, {S.dark, S.dark}, 12);

% ----------------------------------------------------------------- step ----
ax = pf_axes(f, [0.10 0.165 0.60 0.33]);
xl = [0 1]; yl = [2.4 4.2];
xlim(ax, xl); ylim(ax, yl);
plot(ax, xl, [cap cap],   '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [land land], '--', 'Color', S.dark, 'LineWidth', 0.8);
NG = {N41, N37, N34};
tq = [0.09 0.102 0.599 0.9];         % before, just after the step, at its end, after
low = zeros(1, 3);
for k = [1 3 2]
    r = ST(abs(ST.voc_v - voc(k)) < 1e-6, :);
    plot(ax, r.t_s, r.vboard_v, '-', 'Color', col{k}, 'LineWidth', S.lw);
    plot(ax, tq, interp1(NG{k}(:, 1), NG{k}(:, 2), tq), mk{:}, 'MarkerEdgeColor', col{k});
    low(k) = min(r.vboard_v);
end
xlabel(ax, 'time (s)');
ylabel(ax, 'voltage at the board (V)');
pf_label(ax, 0.35, yl(2), '24 A for 0.5 s from a 7 A hover', S.mid, 'center', 'top', 0, -2);
for k = 1:3
    if k == 1
        pf_label(ax, 0.6, low(k), sprintf('%.2f V', low(k)), col{k}, 'right', 'bottom', -5, 4);
    else
        pf_label(ax, 0.6, low(k), sprintf('%.2f V', low(k)), col{k}, 'right', 'top', -5, -3);
    end
end
r41 = ST(abs(ST.voc_v - 4.1) < 1e-6, :);
r37 = ST(abs(ST.voc_v - 3.7) < 1e-6, :);
pf_label(ax, 0.64, r41.vboard_v(end), '4.1 V open circuit', S.ink,    'left', 'bottom', 0, 3);
pf_label(ax, 0.64, r37.vboard_v(end), '3.7 V open circuit', S.accent, 'left', 'bottom', 0, 3);
pf_label(ax, 0.64, 3.03, '3.4 V open circuit', S.mid, 'left', 'top', 0, 0);
pf_endlabels(ax, [xl(2) xl(2)], [cap land], ...
    {sprintf('%.2f V throttle cap', cap), sprintf('%.2f V landing', land)}, {S.dark, S.dark}, 12);

k7 = abs(TH.i_a - 7) < 1e-6;
fprintf('lt_q5: board at 7 / 8.4 / 24 A: %.4f %.4f %.4f V (3.7 V open circuit)\n', lt(2, 7), lt(2, 8.4), lt(2, 24));
fprintf('lt_q5: a 7 A hover reads %.2f V at %.4f V open circuit and %.2f V at %.4f V\n', ...
        cap, TH.voc_at_3v30_v(k7), land, TH.voc_at_3v15_v(k7));
[dmax, ncmp] = lt_maxdiff(P, "q5", "V");

el_note(f, sprintf(['Lines: LTspice, netlist from KiCad sheet 5. Circles: ngspice; %d voltages agree within %.3f mV.\n' ...
    'A 7 A hover reads %.2f V at %.3f V open circuit and %.2f V at %.3f V.'], ...
    ncmp, dmax * 1e3, cap, TH.voc_at_3v30_v(k7), land, TH.voc_at_3v15_v(k7)));

lt_export(f, P, 'lt_q5');
