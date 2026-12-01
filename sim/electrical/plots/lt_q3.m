% LT_Q3  docs/record/fig/lt_q3.{pdf,png}: XIAO supply through the series Schottky, in LTspice
%
%   python3 sim/electrical/ltspice/run_lt.py, then lt_all.m (or this script)
%
% Top: regulator input (VIN) for the three diode options and the 5V pin for the worst one against load,
% 5 V pad at 4.75 V, junction 0 C, with the minimum VIN for 3.3 V out.
% Bottom: the B5819W option through a 350 mA burst on a 100 mA base, ideal pad and 0.3 Ohm at the pad.
% Lines: LTspice on the netlist of KiCad sheet 3. Circles: ngspice.

P = lt_setup();
S = pf_style();

L  = lt_read(P, 'lt_q3_load');       % vpad_v, tj_c, i_a, pin_a_v, vin_a_v, pin_b_v, vin_b_v, pin_c_v, vin_c_v
B  = lt_read(P, 'lt_q3_burst');      % rs_ohm, t_ms, pin_b_v, vin_b_v, pin_c_v, vin_c_v, load_a
N  = lt_ng(P, 'q3_load_pad475');     % ngspice: load, pinA, vinA, pinB, vinB, pinC, vinC; blocks 0, 25, 50 C
N0 = lt_ng(P, 'q3_burst_r0');        % ngspice: time, pinB, vinB, pinC, vinC, load
N3 = lt_ng(P, 'q3_burst_r03');

x = L(abs(L.vpad_v - 4.75) < 1e-6 & abs(L.tj_c) < 1e-6, :);
i = x.i_a * 1e3;                     % mA
vmin = 3.3 + x.i_a * 0.360;          % minimum regulator input for 3.3 V out
n  = size(N, 1) / 3;
n0 = N(1:n, :);                      % ngspice, 0 C block

f = pf_figure(6.4, 6.0);

% ----------------------------------------------------------------- load ----
ax = pf_axes(f, [0.10 0.60 0.54 0.38]);
xl = [100 350]; yl = [3.2 4.6];
xlim(ax, xl); ylim(ax, yl);
plot(ax, i, vmin, '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, i, x.pin_c_v, '-', 'Color', S.mid,    'LineWidth', 1.0);
plot(ax, i, x.vin_a_v, '-', 'Color', S.dark,   'LineWidth', 1.0);
plot(ax, i, x.vin_c_v, '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, i, x.vin_b_v, '-', 'Color', S.accent, 'LineWidth', S.lw);
mk = {'o', 'MarkerSize', 4, 'MarkerFaceColor', 'w', 'LineWidth', 0.9, 'LineStyle', 'none'};
pts = [1, n];                        % 100 mA and 350 mA
plot(ax, n0(pts, 1) * 1e3, n0(pts, 6), mk{:}, 'MarkerEdgeColor', S.mid);
plot(ax, n0(pts, 1) * 1e3, n0(pts, 3), mk{:}, 'MarkerEdgeColor', S.dark);
plot(ax, n0(pts, 1) * 1e3, n0(pts, 7), mk{:}, 'MarkerEdgeColor', S.ink);
plot(ax, n0(pts, 1) * 1e3, n0(pts, 5), mk{:}, 'MarkerEdgeColor', S.accent);
ax.YGrid = 'on';
xlabel(ax, 'load on the XIAO 5V pin (mA)');
ylabel(ax, 'voltage (V)');
pf_label(ax, 105, vmin(1), 'minimum regulator input (VIN) for 3.3 V out', S.dark, 'left', 'top', 0, -3);
m = @(v) v(end) - vmin(end);
pf_endlabels(ax, xl(2) * ones(1, 5), [x.pin_c_v(end) x.vin_a_v(end) x.vin_b_v(end) x.vin_c_v(end) vmin(end)], ...
    {'5V pin, B5819W maximum', ...
     sprintf('VIN, 1N5817 library: %.2f V margin', m(x.vin_a_v)), ...
     sprintf('VIN, 1N5817 maximum: %.2f V', m(x.vin_b_v)), ...
     sprintf('VIN, B5819W maximum: %.2f V', m(x.vin_c_v)), ...
     sprintf('VIN minimum, %.2f V', vmin(end))}, ...
    {S.mid, S.dark, S.accent, S.ink, S.dark}, 12);

% ---------------------------------------------------------------- burst ----
ax = pf_axes(f, [0.10 0.155 0.54 0.33]);
xl = [0 6]; yl = [3.2 4.6];
xlim(ax, xl); ylim(ax, yl);
lim = 3.3 + 0.35 * 0.360;
plot(ax, xl, [lim lim], '--', 'Color', S.dark, 'LineWidth', 0.8);
r0 = B(B.rs_ohm < 1e-3, :);
r3 = B(B.rs_ohm > 1e-3, :);
plot(ax, r0.t_ms, r0.pin_c_v, '-', 'Color', S.mid,    'LineWidth', 1.0);
plot(ax, r3.t_ms, r3.vin_c_v, '-', 'Color', S.ink,    'LineWidth', 0.8);
plot(ax, r0.t_ms, r0.vin_c_v, '-', 'Color', S.accent, 'LineWidth', S.lw);
tq = [0.5 2 4.5];                    % before, during and after the burst, ms
ngb = @(M, c) interp1(M(:, 1) * 1e3, M(:, c), tq);
plot(ax, tq, ngb(N0, 4), mk{:}, 'MarkerEdgeColor', S.mid);
plot(ax, tq, ngb(N3, 5), mk{:}, 'MarkerEdgeColor', S.ink);
plot(ax, tq, ngb(N0, 5), mk{:}, 'MarkerEdgeColor', S.accent);
ax.YGrid = 'on';
xlabel(ax, 'time (ms)');
ylabel(ax, 'voltage (V)');
pf_label(ax, 2.0, yl(2), '350 mA burst on a 100 mA base, B5819W', S.mid, 'center', 'top', 0, -2);
pf_label(ax, 0.1, lim, sprintf('VIN minimum at 350 mA, %.2f V', lim), S.dark, 'left', 'top', 0, -3);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [r0.pin_c_v(end) r0.vin_c_v(end) r3.vin_c_v(end)], ...
    {'5V pin', ...
     sprintf('VIN, lowest %.2f V', min(r0.vin_c_v)), ...
     sprintf('VIN with 0.3 Ohm at the pad,\n  lowest %.2f V', min(r3.vin_c_v))}, ...
    {S.mid, S.accent, S.ink}, 24);

fprintf('lt_q3: pad 4.75 V, 350 mA, 0 C: VIN %.4f / %.4f / %.4f V (A / B / C), minimum %.3f V\n', ...
        x.vin_a_v(end), x.vin_b_v(end), x.vin_c_v(end), vmin(end));
fprintf('lt_q3: burst lowest VIN %.4f V, %.4f V with 0.3 Ohm\n', min(r0.vin_c_v), min(r3.vin_c_v));
[dmax, ncmp] = lt_maxdiff(P, "q3", "V");

el_note(f, sprintf(['Lines: LTspice, netlist from KiCad sheet 3. Circles: ngspice; %d voltages agree within %.2f mV.\n' ...
    '5 V pad at 4.75 V, junction 0 C. VIN: input of the SGM6029, behind the XIAO''s own Schottky.'], ...
    ncmp, dmax * 1e3));

lt_export(f, P, 'lt_q3');
