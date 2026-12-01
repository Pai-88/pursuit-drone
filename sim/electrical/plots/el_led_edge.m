% EL_LED_EDGE  docs/record/fig/sim_el_led_edge.{pdf,png} from sim/electrical/out/q2_*.csv
%
%   sim/electrical/run_all.sh          (netlist q2_led_data_edge.cir, then this script)
%
% Top: a 0 code and a 1 code at the DATA input of LED 1 with the input thresholds.
% Bottom: skew (delay to VIH on a rising edge less delay to VIL on a falling edge) against the
% capacitance at DATA, with the skew at which T0H reaches its 220 ns minimum.
% Design calculation, nothing built.

P = el_setup();
S = pf_style();

W1 = el_read(P, 'q2_wave_c015');     % time (s), DATA at the LED (V), driver (V)
W3 = el_read(P, 'q2_wave_c150');
E  = el_read(P, 'q2_edges');         % c_pf, rail, tr, tf, dr_nom, df_nom, skew_nom, dr_cor, df_cor, skew_cor

vdd_n = 4.271; vdd_c = 4.596;        % from q1: nominal and highest strip supply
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
plot(ax, W3(:, 1) * 1e9 - 100, W3(:, 2), '-', 'Color', S.ink,    'LineWidth', 1.0);
plot(ax, W1(:, 1) * 1e9 - 100, W1(:, 2), '-', 'Color', S.accent, 'LineWidth', S.lw);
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
a = E(E(:, 2) > 3.29, :);            % rail 3.300 V
b = E(E(:, 2) < 3.29, :);            % rail 3.234 V
plot(ax, [15 15], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
el_limit(ax, lim, sprintf('limit, %d ns', lim), 0.02, 'above');
plot(ax, b(:, 1), b(:, 10), '-', 'Color', S.mid,    'LineWidth', S.lw);
plot(ax, a(:, 1), a(:, 10), '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, a(:, 1), a(:, 7),  '-', 'Color', S.accent, 'LineWidth', S.lw);
cx = @(c, y) exp(interp1(log(y), log(c), log(lim)));     % capacitance at which the skew reaches the limit
c1 = cx(a(:, 1), a(:, 7)); c2 = cx(a(:, 1), a(:, 10)); c3 = cx(b(:, 1), b(:, 10));
mk = {'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'LineWidth', 1.0};
plot(ax, c1, lim, mk{:}, 'MarkerEdgeColor', S.accent);
plot(ax, c2, lim, mk{:}, 'MarkerEdgeColor', S.ink);
plot(ax, c3, lim, mk{:}, 'MarkerEdgeColor', S.mid);
ax.XTick = [5 10 20 50 100 200]; ax.XTickLabel = {'5', '10', '20', '50', '100', '200'};
ax.YTick = [5 10 20 50 100 200 500]; ax.YTickLabel = {'5', '10', '20', '50', '100', '200', '500'};
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
xlabel(ax, 'capacitance at DATA beyond the wire (pF)');
ylabel(ax, 'skew: rise delay less fall delay (ns)');
text(ax, 15, yl(1) * 1.25, '  15 pF, one input', 'Color', S.mid, ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [a(end, 7) a(end, 10) b(end, 10)], ...
    {sprintf('VDD %.2f V: limit at %.0f pF', vdd_n, c1), ...
     sprintf('VDD %.2f V: %.0f pF', vdd_c, c2), ...
     sprintf('VDD %.2f V, 3.3 V rail\n  at -2 %%: %.0f pF', vdd_c, c3)}, ...
    {S.accent, S.ink, S.mid}, 14);

fprintf('q2: skew limit %d ns reached at %.0f pF (nominal), %.0f pF (VDD %.2f V), %.0f pF (and rail -2 %%)\n', ...
        lim, c1, c2, vdd_c, c3);

el_note(f, sprintf(['15 pF is the datasheet maximum for one input. %d ns of skew takes T0H from %d ns to its %d ns minimum.\n' ...
    '330 Ohm, 100 mm of 28 AWG, 3.3 V driver.'], lim, t0h, t0h_min));

el_export(f, P, 'led_edge');
