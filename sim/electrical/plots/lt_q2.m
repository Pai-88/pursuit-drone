% LT_Q2  docs/record/fig/lt_q2.{pdf,png}: status light option, DATA edge, in LTspice
%
%   python3 sim/electrical/ltspice/run_lt.py, then lt_all.m (or this script)
%
% Top: a 0 code and a 1 code at the DATA input of LED 1 with the input thresholds (LTspice).
% Bottom: skew (delay to VIH on a rising edge less delay to VIL on a falling edge) against the capacitance
% at DATA, with the skew at which T0H reaches its 220 ns minimum. Lines: LTspice. Circles: ngspice.

P = lt_setup();
S = pf_style();

W = lt_read(P, 'lt_q2_wave');        % c_pf, t_ns, din_v, src_v (rail 3.300 V, bit pattern)
E = lt_read(P, 'lt_q2_edges');       % c_pf, rail_v, tr_ns, tf_ns, dr_nom_ns, df_nom_ns, skew_nom_ns, ..., skew_cor_ns
N = lt_ng(P, 'q2_edges');            % ngspice, same columns

vdd_n = 4.271; vdd_c = 4.596;        % from sheet 1: nominal and highest strip supply
t0h = 300; t0h_min = 220;            % firmware T0H and the datasheet minimum, ns
lim = t0h - t0h_min;                 % allowed skew, ns

f = pf_figure(6.4, 6.0);

% ------------------------------------------------------------- waveform ----
ax = pf_axes(f, [0.10 0.615 0.58 0.365]);
xl = [-100 2400]; yl = [0 3.8];
xlim(ax, xl); ylim(ax, yl);
lv = [0.7 * vdd_c, 0.7 * vdd_n, 0.3 * vdd_n];
for k = 1:3
    plot(ax, xl, [lv(k) lv(k)], '--', 'Color', S.dark, 'LineWidth', 0.8);
end
w150 = W(W.c_pf == 150, :);
w15  = W(W.c_pf == 15, :);
plot(ax, w150.t_ns - 100, w150.din_v, '-', 'Color', S.ink,    'LineWidth', 1.0);
plot(ax, w15.t_ns - 100,  w15.din_v,  '-', 'Color', S.accent, 'LineWidth', S.lw);
xlabel(ax, 'time from the first driver edge (ns)');
ylabel(ax, 'DATA at LED 1 (V)');
pf_label(ax, 150,  0.30, '0 code', S.mid, 'center', 'middle');
pf_label(ax, 1550, 0.30, '1 code', S.mid, 'center', 'middle');
pf_label(ax, 1290, 2.35, '150 pF at DATA', S.ink, 'left', 'middle');
pf_label(ax, 1290, 1.95, '15 pF at DATA', S.accent, 'left', 'middle');
pf_endlabels(ax, [xl(2) xl(2) xl(2)], lv, ...
    {sprintf('VIH %.2f V at VDD %.2f V', lv(1), vdd_c), ...
     sprintf('VIH %.2f V at VDD %.2f V', lv(2), vdd_n), ...
     sprintf('VIL %.2f V at VDD %.2f V', lv(3), vdd_n)}, {S.dark, S.dark, S.dark}, 12);

% ----------------------------------------------------------------- skew ----
ax = pf_axes(f, [0.10 0.155 0.58 0.37]);
ax.XScale = 'log'; ax.YScale = 'log';
xl = [5 200]; yl = [3 600];
xlim(ax, xl); ylim(ax, yl);
a  = E(abs(E.rail_v - 3.300) < 1e-6, :);
b  = E(abs(E.rail_v - 3.234) < 1e-6, :);
na = N(abs(N(:, 2) - 3.300) < 1e-6, :);
nb = N(abs(N(:, 2) - 3.234) < 1e-6, :);
plot(ax, [15 15], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
el_limit(ax, lim, sprintf('limit, %d ns', lim), 0.02, 'above');
plot(ax, b.c_pf, b.skew_cor_ns, '-', 'Color', S.mid,    'LineWidth', S.lw);
plot(ax, a.c_pf, a.skew_cor_ns, '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, a.c_pf, a.skew_nom_ns, '-', 'Color', S.accent, 'LineWidth', S.lw);
mk = {'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', 'LineWidth', 0.8};
plot(ax, nb(:, 1), nb(:, 10), mk{:}, 'MarkerEdgeColor', S.mid, 'LineStyle', 'none');
plot(ax, na(:, 1), na(:, 10), mk{:}, 'MarkerEdgeColor', S.ink, 'LineStyle', 'none');
plot(ax, na(:, 1), na(:, 7),  mk{:}, 'MarkerEdgeColor', S.accent, 'LineStyle', 'none');
cx = @(c, y) exp(interp1(log(y), log(c), log(lim)));     % capacitance at which the skew reaches the limit
c1 = cx(a.c_pf, a.skew_nom_ns); c2 = cx(a.c_pf, a.skew_cor_ns); c3 = cx(b.c_pf, b.skew_cor_ns);
ax.XTick = [5 10 20 50 100 200]; ax.XTickLabel = {'5', '10', '20', '50', '100', '200'};
ax.YTick = [5 10 20 50 100 200 500]; ax.YTickLabel = {'5', '10', '20', '50', '100', '200', '500'};
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
xlabel(ax, 'capacitance at DATA beyond the wire (pF)');
ylabel(ax, 'skew: rise delay less fall delay (ns)');
text(ax, 15, yl(1) * 1.25, '  15 pF, one input', 'Color', S.mid, ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [a.skew_nom_ns(end) a.skew_cor_ns(end) b.skew_cor_ns(end)], ...
    {sprintf('VDD %.2f V: limit at %.0f pF', vdd_n, c1), ...
     sprintf('VDD %.2f V: %.0f pF', vdd_c, c2), ...
     sprintf('VDD %.2f V, 3.3 V rail\n  at -2 %%: %.0f pF', vdd_c, c3)}, ...
    {S.accent, S.ink, S.mid}, 14);

k15 = a.c_pf == 15;
fprintf('lt_q2: 15 pF: rise %.2f ns, fall %.2f ns, skew %.2f ns (nominal), %.2f ns (VDD %.2f V, rail -2 %%)\n', ...
        a.tr_ns(k15), a.tf_ns(k15), a.skew_nom_ns(k15), b.skew_cor_ns(b.c_pf == 15), vdd_c);
fprintf('lt_q2: skew limit %d ns reached at %.0f, %.0f and %.0f pF\n', lim, c1, c2, c3);
[dmax, ncmp] = lt_maxdiff(P, "q2", "ns");

el_note(f, sprintf(['Lines: LTspice, netlist from KiCad sheet 2. Circles: ngspice; %d times agree within %.3f ns.\n' ...
    '%d ns of skew takes T0H from %d ns to its %d ns minimum. 15 pF: datasheet maximum, one input.'], ...
    ncmp, dmax, lim, t0h, t0h_min));

lt_export(f, P, 'lt_q2');
