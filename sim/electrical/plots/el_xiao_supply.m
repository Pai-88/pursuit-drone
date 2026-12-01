% EL_XIAO_SUPPLY  docs/record/fig/sim_el_xiao_supply.{pdf,png} from sim/electrical/out/q3_*.csv
%
%   sim/electrical/run_all.sh          (netlist q3_xiao_supply.cir, then this script)
%
% Top: voltage at the XIAO 5V pin and at its regulator input against load, 5 V pad at 4.75 V,
% junction 0 C, with the minimum regulator input for 3.3 V out.
% Bottom: the same nodes through a 350 mA burst on a 100 mA base.
% Design calculation, nothing built.

P = el_setup();
S = pf_style();

L  = el_read(P, 'q3_load_pad475');   % load (A), then pin and regulator input for branches A, B, C
T0 = el_read(P, 'q3_burst_r0');      % time, pinB, vinB, pinC, vinC, load
T3 = el_read(P, 'q3_burst_r03');     % the same with 0.3 Ohm of source resistance

n = size(L, 1) / 3;                  % three junction blocks: 0, 25, 50 C; the first is used
i = L(1:n, 1) * 1e3;                 % mA
k = 1:n;
vmin = 3.3 + i / 1e3 * 0.360;        % minimum regulator input for 3.3 V out

f = pf_figure(6.4, 6.0);

% ----------------------------------------------------------------- load ----
ax = pf_axes(f, [0.10 0.60 0.58 0.38]);
xl = [100 350]; yl = [3.2 4.6];
xlim(ax, xl); ylim(ax, yl);
plot(ax, i, vmin, '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, i, L(k, 6), '-', 'Color', S.mid,    'LineWidth', 1.0);     % pin, B5819W maximum
plot(ax, i, L(k, 4), '-', 'Color', S.mid,    'LineWidth', 1.0);     % pin, 1N5817 maximum
plot(ax, i, L(k, 7), '-', 'Color', S.ink,    'LineWidth', S.lw);    % regulator input, B5819W maximum
plot(ax, i, L(k, 5), '-', 'Color', S.accent, 'LineWidth', S.lw);    % regulator input, 1N5817 maximum
ax.YGrid = 'on';
xlabel(ax, 'load on the XIAO 5V pin (mA)');
ylabel(ax, 'voltage (V)');
pf_label(ax, 105, vmin(1), 'minimum regulator input (VIN) for 3.3 V out', S.dark, 'left', 'top', 0, -3);
pf_endlabels(ax, xl(2) * ones(1, 5), [L(n, 4) L(n, 6) L(n, 5) L(n, 7) vmin(end)], ...
    {'5V pin, 1N5817', '5V pin, B5819W', ...
     sprintf('VIN, 1N5817: margin %.2f V', L(n, 5) - vmin(end)), ...
     sprintf('VIN, B5819W: margin %.2f V', L(n, 7) - vmin(end)), ...
     sprintf('VIN minimum, %.2f V', vmin(end))}, ...
    {S.mid, S.mid, S.accent, S.ink, S.dark}, 12);

% ---------------------------------------------------------------- burst ----
ax = pf_axes(f, [0.10 0.155 0.58 0.33]);
xl = [0 6]; yl = [3.2 4.6];
xlim(ax, xl); ylim(ax, yl);
lim = 3.3 + 0.35 * 0.360;
plot(ax, xl, [lim lim], '--', 'Color', S.dark, 'LineWidth', 0.8);
t = T0(:, 1) * 1e3;
plot(ax, t, T0(:, 4), '-', 'Color', S.mid,    'LineWidth', 1.0);    % pin, B5819W maximum
plot(ax, T3(:, 1) * 1e3, T3(:, 5), '-', 'Color', S.ink, 'LineWidth', 0.8);   % regulator input, 0.3 Ohm source
plot(ax, t, T0(:, 5), '-', 'Color', S.accent, 'LineWidth', S.lw);   % regulator input, ideal pad
ax.YGrid = 'on';
xlabel(ax, 'time (ms)');
ylabel(ax, 'voltage (V)');
pf_label(ax, 2.0, yl(2), '350 mA burst on a 100 mA base', S.mid, 'center', 'top', 0, -2);
pf_label(ax, 0.1, lim, sprintf('VIN minimum at 350 mA, %.2f V', lim), S.dark, 'left', 'top', 0, -3);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [T0(end, 4) T0(end, 5) T3(end, 5)], ...
    {'5V pin, B5819W', ...
     sprintf('VIN, lowest %.2f V', min(T0(:, 5))), ...
     sprintf('VIN with 0.3 Ohm at the pad,\n  lowest %.2f V', min(T3(:, 5)))}, ...
    {S.mid, S.accent, S.ink}, 24);

fprintf('q3: at 350 mA, pad 4.75 V, 0 C: regulator input %.3f V (1N5817 max), %.3f V (B5819W max), minimum %.3f V\n', ...
        L(n, 5), L(n, 7), vmin(end));

el_note(f, sprintf(['5 V pad at 4.75 V, junction 0 C, each diode at its datasheet maximum forward voltage. VIN: input of the\n' ...
    'SGM6029, behind the XIAO''s own series Schottky.']));

el_export(f, P, 'xiao_supply');
