% LT_Q4  docs/record/fig/lt_q4.{pdf,png}: UART links with 1 kOhm in series, in LTspice
%
%   python3 sim/electrical/ltspice/run_lt.py, then lt_all.m (or this script)
%
% Top: 10 to 90 % edge time behind the 1 kOhm against the capacitance at the receiving pin, with 10 % of
% the bit time at 115200 and 460800 baud.
% Bottom: current into an unpowered board through its input clamp against the load on its rail, with and
% without the series resistor. Lines: LTspice on the netlist of KiCad sheet 4. Circles: ngspice.

P = lt_setup();
S = pf_style();

E  = lt_read(P, 'lt_q4_edges');      % c_pf, tf_ns, tr_ns, dfall_vil_ns, drise_vih_ns, pct_bit_115200, pct_bit_460800
F  = lt_read(P, 'lt_q4_fine');       % c_pf, tf_ns, tr_ns, ... at a 0.02 ns step
B  = lt_read(P, 'lt_q4_backfeed');   % rload_ohm, i_1k_ma, vrail_1k_v, vpin_1k_v, i_none_ma, vrail_none_v
NE = lt_ng(P, 'q4_edges');           % ngspice: c_pf, tf, tr, ...
NB = lt_ng(P, 'q4_backfeed');        % ngspice: rload, i_1k, vrail_1k, vpin_1k, i_none, vrail_none

bit115 = 1e9 / 115200; bit460 = 1e9 / 460800;      % ns
c0 = 7;                              % working point: 2 pF pin (ESP32-S3) plus 5 pF stray (assumed)

f = pf_figure(6.4, 6.0);
mk = {'o', 'MarkerSize', 4, 'MarkerFaceColor', 'w', 'LineWidth', 0.9, 'LineStyle', 'none'};

% ----------------------------------------------------------------- edge ----
ax = pf_axes(f, [0.10 0.60 0.56 0.38]);
ax.XScale = 'log'; ax.YScale = 'log';
xl = [2 500]; yl = [10 2000];
xlim(ax, xl); ylim(ax, yl);
el_limit(ax, 0.1 * bit115, sprintf('%.0f ns = 10 %% of a bit at 115200 baud', 0.1 * bit115), 0.02, 'above');
el_limit(ax, 0.1 * bit460, sprintf('%.0f ns = 10 %% of a bit at 460800 baud', 0.1 * bit460), 0.02, 'above');
plot(ax, E.c_pf, E.tr_ns, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, NE(:, 1), NE(:, 3), mk{:}, 'MarkerEdgeColor', S.accent);
t0 = interp1(F.c_pf, F.tr_ns, c0);
plot(ax, c0, t0, 'o', 'MarkerSize', 6.5, 'MarkerFaceColor', S.ink, 'MarkerEdgeColor', S.ink);
pf_label(ax, c0, t0, sprintf('%g pF: %.1f ns', c0, t0), S.ink, 'left', 'top', 6, -3);
ax.XTick = [2 5 10 20 50 100 200 500]; ax.XTickLabel = {'2', '5', '10', '20', '50', '100', '200', '500'};
ax.YTick = [10 20 50 100 200 500 1000 2000];
ax.YTickLabel = {'10', '20', '50', '100', '200', '500', '1000', '2000'};
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
xlabel(ax, 'capacitance at the receiving pin (pF)');
ylabel(ax, 'edge time, 10 to 90 % (ns)');
cx = @(lim) exp(interp1(log(E.tr_ns), log(E.c_pf), log(lim)));
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [E.tr_ns(end) 0.1 * bit115 0.1 * bit460], ...
    {'1 kOhm in series', sprintf('reached at %.0f pF', cx(0.1 * bit115)), ...
     sprintf('reached at %.0f pF', cx(0.1 * bit460))}, {S.accent, S.dark, S.dark}, 12);

% ------------------------------------------------------------- back-feed ----
ax = pf_axes(f, [0.10 0.165 0.56 0.33]);
ax.XScale = 'log'; ax.YScale = 'log';
xl = [10 1e5]; yl = [0.02 100];
xlim(ax, xl); ylim(ax, yl);
el_limit(ax, 5, '5 mA criterion', 0.70, 'above');
plot(ax, B.rload_ohm, B.i_none_ma, '-', 'Color', S.ink,    'LineWidth', 1.0);
plot(ax, B.rload_ohm, B.i_1k_ma,   '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, NB(:, 1), NB(:, 5), mk{:}, 'MarkerEdgeColor', S.ink);
plot(ax, NB(:, 1), NB(:, 2), mk{:}, 'MarkerEdgeColor', S.accent);
ax.XTick = [10 100 1e3 1e4 1e5]; ax.XTickLabel = {'10', '100', '1 k', '10 k', '100 k'};
ax.YTick = [0.1 1 10 100]; ax.YTickLabel = {'0.1', '1', '10', '100'};
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
xlabel(ax, 'load on the unpowered board''s 3.3 V rail (Ohm)');
ylabel(ax, 'current into the pin (mA)');
pf_label(ax, B.rload_ohm(1), B.i_1k_ma(1), sprintf('1 kOhm in series: %.2f mA at most', B.i_1k_ma(1)), ...
         S.accent, 'left', 'top', 4, -20);
pf_label(ax, B.rload_ohm(1), B.i_none_ma(1), sprintf('no resistor: %.0f mA', B.i_none_ma(1)), S.ink, 'left', 'bottom', 26, 0);

fprintf('lt_q4: edge %.2f ns at %g pF (0.02 ns step), %.2f ns (2 ns step); 10 %% of a bit at %.0f / %.0f pF\n', ...
        t0, c0, interp1(E.c_pf, E.tr_ns, c0), cx(0.1 * bit115), cx(0.1 * bit460));
fprintf('lt_q4: back-feed %.3f mA with 1 kOhm, %.2f mA without (rail load %g Ohm)\n', B.i_1k_ma(1), B.i_none_ma(1), B.rload_ohm(1));
[dn, nn] = lt_maxdiff(P, "q4", "ns");
[dm, nm] = lt_maxdiff(P, "q4", "mA");
G  = lt_read(P, 'ng_q4_fine');       % ngspice at the same 0.02 ns step
v  = {'tf_ns', 'tr_ns', 'dfall_vil_ns', 'drise_vih_ns'};
df = max(cellfun(@(c) max(abs(F.(c) - G.(c))), v));

el_note(f, sprintf(['Lines: LTspice, netlist from KiCad sheet 4. Circles: ngspice; %d currents agree within %s mA.\n' ...
    '%d times agree within %.2f ns at the 2 ns step of both runs, within %.3f ns at 0.02 ns. Dot: working point.'], ...
    nm, num2str(max(dm, 0.001), '%.3f'), nn, dn, df));

lt_export(f, P, 'lt_q4');
