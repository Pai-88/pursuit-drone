% EL_LED_SUPPLY  docs/record/fig/sim_el_led_supply.{pdf,png} from sim/electrical/out/q1_*.csv
%
%   sim/electrical/run_all.sh          (netlist q1_led_supply.cir, then this script)
%
% Strip supply VDD (5 V pad less one 1N4001) against strip current, over the pad and junction
% range, with the limits it is judged against: the 3.7 V minimum supply and the VDD at which
% 0.7 x VDD reaches the DATA high level. Design calculation, nothing built.

P = el_setup();
S = pf_style();

A = el_read(P, 'q1_vdd_pad475');     % columns: current (A), VDD datasheet-fit diode, VDD library diode
B = el_read(P, 'q1_vdd_pad500');     % three blocks per file: junction 0, 25, 50 C
C = el_read(P, 'q1_vdd_pad520');
D = el_read(P, 'q1_din');            % rows: rail -2 %, nominal, +2 %; columns: rail, DATA high, 0.8 x rail

n   = size(A, 1) / 3;
i   = A(1:n, 1) * 1e3;               % mA
lo  = min(A(1:n, 2:3), [], 2);       % pad 4.75 V, 0 C, the lower of the two diode models
nom = B(n+1:2*n, 2);                 % pad 5.00 V, 25 C, datasheet-fit diode
hi  = max(C(2*n+1:3*n, 2:3), [], 2); % pad 5.20 V, 50 C, the higher of the two diode models

v_min   = 3.70;                      % WS2812-2020 minimum supply
v_spec  = D(2, 3) / 0.7;             % VDD at which 0.7 VDD = guaranteed VOH (0.8 x 3.3 V)
v_raill = D(1, 2) / 0.7;             % VDD at which 0.7 VDD = DATA high, rail at -2 %
v_railn = D(2, 2) / 0.7;             % same, rail nominal

f  = pf_figure(6.4, 4.4);
ax = pf_axes(f, [0.10 0.19 0.58 0.78]);
ax.XScale = 'log';
xl = [5 400]; yl = [3.6 4.8];
xlim(ax, xl); ylim(ax, yl);

fill(ax, [i; flipud(i)], [lo; flipud(hi)], [0.945 0.945 0.945], 'EdgeColor', 'none');
el_limit(ax, v_min,   sprintf('%.2f V  supply minimum, WS2812-2020', v_min), 0.02, 'below');
el_limit(ax, v_spec,  sprintf('%.2f V  VIH ceiling on the guaranteed output high, %.2f V', v_spec, D(2, 3)), 0.02, 'above');
el_limit(ax, v_raill, sprintf('%.2f V  VIH ceiling, DATA high at the rail, rail at -2 %%', v_raill), 0.02, 'above');
el_limit(ax, v_railn, sprintf('%.2f V  VIH ceiling, DATA high at the rail, rail 3.30 V', v_railn), 0.02, 'above');

plot(ax, i, hi,  '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, i, lo,  '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, i, nom, '-', 'Color', S.accent, 'LineWidth', S.lw);

at = @(y, x) interp1(i, y, x);
mk = {'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'LineWidth', 1.0};
plot(ax, 5,   at(hi, 5),    mk{:}, 'MarkerEdgeColor', S.ink);
plot(ax, 30,  at(nom, 30),  mk{:}, 'MarkerEdgeColor', S.accent);
plot(ax, 60,  at(lo, 60),   mk{:}, 'MarkerEdgeColor', S.ink);
plot(ax, 360, at(lo, 360),  mk{:}, 'MarkerEdgeColor', S.ink);

ax.XTick = [5 10 20 50 100 200 400];
ax.XTickLabel = {'5', '10', '20', '50', '100', '200', '400'};
ax.XMinorTick = 'off';
ax.YGrid = 'off';
xlabel(ax, 'strip current (mA)');
ylabel(ax, 'strip supply VDD (V)');

pf_endlabels(ax, [xl(2) xl(2) xl(2)], [hi(end) nom(end) lo(end)], ...
    {sprintf('pad 5.20 V, 50 C\n  %.2f V at 5 mA', at(hi, 5)), ...
     sprintf('pad 5.00 V, 25 C\n  %.2f V at 30 mA', at(nom, 30)), ...
     sprintf('pad 4.75 V, 0 C\n  %.2f V at 60 mA\n  %.2f V at 0.36 A', at(lo, 60), at(lo, 360))}, ...
    {S.ink, S.accent, S.ink}, 30);

fprintf('q1: VDD %.3f V (5.20 V, 50 C, 5 mA), %.3f V (nominal), %.3f / %.3f V (4.75 V, 0 C, 60 mA / 0.36 A)\n', ...
        at(hi, 5), at(nom, 30), at(lo, 60), at(lo, 360));
fprintf('q1: limits %.3f, %.3f, %.3f, %.3f V\n', v_min, v_spec, v_raill, v_railn);

el_note(f, sprintf(['VIH ceiling: the VDD at which 0.7 x VDD equals the DATA high level; the band must stay under it.\n' ...
    'Band: 5 V pad 4.75 to 5.20 V, junction 0 to 50 C, two 1N400x models.']));

el_export(f, P, 'led_supply');
