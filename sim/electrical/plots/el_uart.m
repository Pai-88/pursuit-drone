% EL_UART  docs/record/fig/sim_el_uart.{pdf,png} from sim/electrical/out/q4_*.csv
%
%   sim/electrical/run_all.sh          (netlist q4_uart_links.cir, then this script)
%
% Top: 10 to 90 % edge time behind the 1 kOhm series resistor against the capacitance at the
% receiving pin, with 10 % of the bit time at 115200 and 460800 baud.
% Bottom: current into an unpowered board through its input clamp against the load on its rail,
% with and without the series resistor.
% Design calculation, nothing built.

P = el_setup();
S = pf_style();

E = el_read(P, 'q4_edges');          % c_pf, tf, tr, d_fall, d_rise, % of bit at 115200, at 460800
B = el_read(P, 'q4_backfeed');       % rail load (Ohm), mA with 1 kOhm, rail V, pin V, mA without, rail V

bit115 = 1e9 / 115200; bit460 = 1e9 / 460800;      % ns
c0 = 7;                              % working point: 2 pF pin (ESP32-S3) plus 5 pF stray (assumed)

f = pf_figure(6.4, 6.0);

% ----------------------------------------------------------------- edge ----
ax = pf_axes(f, [0.10 0.60 0.56 0.38]);
ax.XScale = 'log'; ax.YScale = 'log';
xl = [2 500]; yl = [10 2000];
xlim(ax, xl); ylim(ax, yl);
el_limit(ax, 0.1 * bit115, sprintf('%.0f ns = 10 %% of a bit at 115200 baud', 0.1 * bit115), 0.02, 'above');
el_limit(ax, 0.1 * bit460, sprintf('%.0f ns = 10 %% of a bit at 460800 baud', 0.1 * bit460), 0.02, 'above');
plot(ax, E(:, 1), E(:, 3), '-o', 'Color', S.accent, 'LineWidth', S.lw, ...
     'MarkerSize', 3.5, 'MarkerFaceColor', S.accent);
t0 = interp1(E(:, 1), E(:, 3), c0);
plot(ax, c0, t0, 'o', 'MarkerSize', 6.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.ink, 'LineWidth', 1.0);
pf_label(ax, c0, t0, sprintf('%g pF: %.0f ns', c0, t0), S.ink, 'left', 'top', 6, -3);
ax.XTick = [2 5 10 20 50 100 200 500]; ax.XTickLabel = {'2', '5', '10', '20', '50', '100', '200', '500'};
ax.YTick = [10 20 50 100 200 500 1000 2000];
ax.YTickLabel = {'10', '20', '50', '100', '200', '500', '1000', '2000'};
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
xlabel(ax, 'capacitance at the receiving pin (pF)');
ylabel(ax, 'edge time, 10 to 90 % (ns)');
cx = @(lim) exp(interp1(log(E(:, 3)), log(E(:, 1)), log(lim)));
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [E(end, 3) 0.1 * bit115 0.1 * bit460], ...
    {'1 kOhm in series', sprintf('reached at %.0f pF', cx(0.1 * bit115)), ...
     sprintf('reached at %.0f pF', cx(0.1 * bit460))}, {S.accent, S.dark, S.dark}, 12);

% ------------------------------------------------------------- backfeed ----
ax = pf_axes(f, [0.10 0.165 0.56 0.33]);
ax.XScale = 'log'; ax.YScale = 'log';
xl = [10 1e5]; yl = [0.02 100];
xlim(ax, xl); ylim(ax, yl);
el_limit(ax, 5, '5 mA criterion', 0.70, 'above');
plot(ax, B(:, 1), B(:, 5), '-', 'Color', S.ink,    'LineWidth', 1.0);
plot(ax, B(:, 1), B(:, 2), '-', 'Color', S.accent, 'LineWidth', S.lw);
ax.XTick = [10 100 1e3 1e4 1e5]; ax.XTickLabel = {'10', '100', '1 k', '10 k', '100 k'};
ax.YTick = [0.1 1 10 100]; ax.YTickLabel = {'0.1', '1', '10', '100'};
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
xlabel(ax, 'load on the unpowered board''s 3.3 V rail (Ohm)');
ylabel(ax, 'current into the pin (mA)');
pf_label(ax, B(1, 1), B(1, 2), sprintf('1 kOhm in series: %.1f mA at most', B(1, 2)), S.accent, 'left', 'top', 4, -20);
pf_label(ax, B(1, 1), B(1, 5), sprintf('no resistor: %.0f mA', B(1, 5)), S.ink, 'left', 'bottom', 26, 0);

fprintf('q4: edge %.1f ns at %g pF; 10 %% of a bit reached at %.0f pF (115200) and %.0f pF (460800)\n', ...
        t0, c0, cx(0.1 * bit115), cx(0.1 * bit460));
fprintf('q4: back-feed %.2f mA with 1 kOhm, %.1f mA without (rail load %g Ohm)\n', B(1, 2), B(1, 5), B(1, 1));

el_note(f, sprintf(['3.3 V driver, 100 mm of 28 AWG. Clamp: a junction diode from the pin to the unpowered rail (assumed).\n' ...
    '5 mA: the STM32G4 injected-current limit, taken as the criterion.']));

el_export(f, P, 'uart');
