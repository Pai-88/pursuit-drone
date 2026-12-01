% LT_Q1  docs/record/fig/lt_q1.{pdf,png}: status light option, strip supply, in LTspice
%
%   python3 sim/electrical/ltspice/run_lt.py, then lt_all.m (or this script)
%
% Strip supply VDD (5 V pad less one 1N4001) against strip current over the pad and junction range, from
% the LTspice runs of the netlist exported from KiCad sheet 1, with the limits it is judged against: the
% 3.7 V minimum supply and the VDD at which 0.7 x VDD reaches the DATA high level. Circles: ngspice.

P = lt_setup();
S = pf_style();

T  = lt_read(P, 'lt_q1_vdd');        % vpad_v, tj_c, i_a, vdd_ds_v (1N4001 fit), vdd_lib_v (library 1N400x)
D  = lt_read(P, 'lt_q1_din');        % v3v3_v, din_high_v
NA = lt_ng(P, 'q1_vdd_pad475');      % ngspice sweeps: current, VDD fit, VDD library; blocks 0, 25, 50 C
NC = lt_ng(P, 'q1_vdd_pad520');
NB = lt_ng(P, 'q1_vdd_pad500');

pick = @(p, t) T(abs(T.vpad_v - p) < 1e-6 & abs(T.tj_c - t) < 1e-6, :);
A = pick(4.75, 0); B = pick(5.00, 25); C = pick(5.20, 50);
i   = A.i_a * 1e3;                   % mA
lo  = min(A.vdd_ds_v, A.vdd_lib_v);  % pad 4.75 V, 0 C, the lower of the two diode models
nom = B.vdd_ds_v;                    % pad 5.00 V, 25 C, datasheet-fit diode
hi  = max(C.vdd_ds_v, C.vdd_lib_v);  % pad 5.20 V, 50 C, the higher of the two

n   = size(NA, 1) / 3;
blk = @(M, b) M((b - 1) * n + (1:n), :);
at  = @(M, c, x) interp1(M(:, 1), M(:, c), x);
a0 = blk(NA, 1); b25 = blk(NB, 2); c50 = blk(NC, 3);
ngp = [5,   max(at(c50, 2, 0.005), at(c50, 3, 0.005));
       30,  at(b25, 2, 0.030);
       60,  min(at(a0, 2, 0.060), at(a0, 3, 0.060));
       360, min(at(a0, 2, 0.360), at(a0, 3, 0.360))];

din     = @(r) interp1(D.v3v3_v, D.din_high_v, r);
v_min   = 3.70;                      % WS2812-2020 minimum supply
v_spec  = 0.8 * 3.3 / 0.7;           % VDD at which 0.7 VDD = guaranteed output high, 0.8 x 3.3 V
v_raill = din(3.234) / 0.7;          % VDD at which 0.7 VDD = DATA high, rail at -2 %
v_railn = din(3.300) / 0.7;          % same, rail nominal

f  = pf_figure(6.4, 4.4);
ax = pf_axes(f, [0.10 0.19 0.58 0.78]);
ax.XScale = 'log';
xl = [5 400]; yl = [3.6 4.8];
xlim(ax, xl); ylim(ax, yl);

fill(ax, [i; flipud(i)], [lo; flipud(hi)], [0.945 0.945 0.945], 'EdgeColor', 'none');
el_limit(ax, v_min,   sprintf('%.2f V  supply minimum, WS2812-2020', v_min), 0.02, 'below');
el_limit(ax, v_spec,  sprintf('%.2f V  VIH ceiling on the guaranteed output high, 2.64 V', v_spec), 0.02, 'above');
el_limit(ax, v_raill, sprintf('%.2f V  VIH ceiling, DATA high at the rail, rail at -2 %%', v_raill), 0.02, 'above');
el_limit(ax, v_railn, sprintf('%.2f V  VIH ceiling, DATA high at the rail, rail 3.30 V', v_railn), 0.02, 'above');

plot(ax, i, hi,  '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, i, lo,  '-', 'Color', S.ink,    'LineWidth', S.lw);
plot(ax, i, nom, '-', 'Color', S.accent, 'LineWidth', S.lw);

mk  = {'o', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', 'LineWidth', 1.0};
col = {S.ink, S.accent, S.ink, S.ink};
for k = 1:4
    plot(ax, ngp(k, 1), ngp(k, 2), mk{:}, 'MarkerEdgeColor', col{k});
end

ax.XTick = [5 10 20 50 100 200 400];
ax.XTickLabel = {'5', '10', '20', '50', '100', '200', '400'};
ax.XMinorTick = 'off';
xlabel(ax, 'strip current (mA)');
ylabel(ax, 'strip supply VDD (V)');

lt = @(y, x) interp1(i, y, x);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], [hi(end) nom(end) lo(end)], ...
    {sprintf('pad 5.20 V, 50 C\n  %.3f V at 5 mA', lt(hi, 5)), ...
     sprintf('pad 5.00 V, 25 C\n  %.3f V at 30 mA', lt(nom, 30)), ...
     sprintf('pad 4.75 V, 0 C\n  %.3f V at 60 mA\n  %.3f V at 0.36 A', lt(lo, 60), lt(lo, 360))}, ...
    {S.ink, S.accent, S.ink}, 30);

[dmax, ncmp] = lt_maxdiff(P, "q1", "V");
fprintf('lt_q1: VDD %.4f V (5.20 V, 50 C, 5 mA), %.4f V (nominal), %.4f / %.4f V (4.75 V, 0 C, 60 mA / 0.36 A)\n', ...
        lt(hi, 5), lt(nom, 30), lt(lo, 60), lt(lo, 360));
fprintf('lt_q1: largest difference from ngspice %.3f mV over %d voltages\n', dmax * 1e3, ncmp);

el_note(f, sprintf(['Lines: LTspice, netlist from KiCad sheet 1. Circles: ngspice; %d voltages agree within %.2f mV.\n' ...
    'Band: 5 V pad 4.75 to 5.20 V, junction 0 to 50 C, two 1N400x models.'], ncmp, dmax * 1e3));

lt_export(f, P, 'lt_q1');
