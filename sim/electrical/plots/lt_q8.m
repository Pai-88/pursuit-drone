% LT_Q8  docs/record/fig/lt_q8.{pdf,png}: the 5 V rail at a 3.30 V cell, onboard build
%
%   sim/electrical/run_onboard.sh (both simulators), then lt_onboard_all.m (or this script)
%
% Top: the 5 V pad, the MaixCAM input and the XIAO's VIN against the voltage at the battery pads, flight loads
% typical, for a 5.00 V set point with library diodes and a 4.75 V set point with both 1N5817 at their maximum
% drop; the regulator's input current on the right. Bottom: the same three nodes through a Wi-Fi burst on the XIAO
% (1 to 3 ms) and a MaixCAM step from 1.2 to 2.0 W (6 to 11 ms) at a 3.30 V pad, 0 C, diodes at their maximum.
% Lines: LTspice. Circles: ngspice. Both run net/rail_5v.inc and net/models.inc unchanged.
% Also writes sim/electrical/out/q8_corners.csv (both programs).

P = lt_on_setup();
S = pf_style();
crit_mx = 4.40;                           % MaixCAM input criterion (est, USB 2.0 device-side minimum)
vmin = @(i33) 3.3 + i33 * 0.36;           % XIAO VIN needed for 3.3 V out (q3)

% --------------------------------------------------------------- corners ----
C = lt_raw(fullfile(P.lt, 'q8_dc.raw'));  TC = lt_steps(fullfile(P.lt, 'q8_dc.log'));
NC = lt_raw(fullfile(P.ng, 'q8_dc.raw')); % 54 transients: vref outer, dsel, temp, load case inner
vrs = [4.75 5.00 5.25]; dss = [0 1]; tss = [0 25 50]; i33 = [0.195 0.25 0.49]; pm = [1.6 2.0 2.0];
cvv = @(vr, ds) find(abs(vrs - vr) < 1e-9) * 2 - 1 + ds;     % LTspice's cv index for (vref, dsel)
fid = fopen(fullfile(P.log, 'q8_corners.csv'), 'w');
fprintf(fid, ['vref_v,dsel,temp_c,load_case,i33_a,maixcam_w,program,v5_v,maixcam_in_v,maixcam_margin_v,' ...
    'xiao_vin_v,xiao_margin_v,flow_v,tof_supply_v,regulator_in_a\n']);
k = 0; A1 = zeros(54, 7); A2 = A1;
for a = 1:3
    for b = 1:2
        for c = 1:3
            for d = 1:3
                k = k + 1;
                r = find(arrayfun(@(t) t.lc == d && abs(t.temp - tss(c)) < 1e-9 && t.cv == cvv(vrs(a), dss(b)), TC), 1);
                g1 = @(nm) lt_col(C, r, nm);
                g2 = @(nm) NC(k).data(end, strcmpi(NC(k).names, nm));    % ngspice: end of a 3 ms settle
                x1 = g1('x');
                v1 = [g1('V(v5)') g1('V(mx)') g1('V(xvin)') g1('V(fl)') g1('V(tof)') -g1('I(Vpad)')];
                v1 = v1(abs(x1 - 3.30) < 1e-6, :);
                v2 = [g2('v(v5)') g2('v(mx)') g2('v(xvin)') g2('v(fl)') g2('v(tof)') -g2('i(vpad)')];
                A1(k, :) = [v1(1:2) v1(2) - crit_mx v1(3) v1(3) - vmin(i33(d)) v1(4:5)];
                A2(k, :) = [v2(1:2) v2(2) - crit_mx v2(3) v2(3) - vmin(i33(d)) v2(4:5)];
                fprintf(fid, '%.2f,%d,%d,%d,%.3f,%.1f,LTspice,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n', ...
                    vrs(a), dss(b), tss(c), d, i33(d), pm(d), A1(k, :), v1(6));
                fprintf(fid, '%.2f,%d,%d,%d,%.3f,%.1f,ngspice,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n', ...
                    vrs(a), dss(b), tss(c), d, i33(d), pm(d), A2(k, :), v2(6));
            end
        end
    end
end
fclose(fid);
lt_cmp('q8', 'corners: 5 V, MaixCAM, XIAO VIN, flow, VL53L5CX (54)', 'V', A1(:, [1 2 4 6 7]), A2(:, [1 2 4 6 7]));
[w1, i1] = min(A1(:, 3)); [w2, i2] = min(A1(:, 5));
fprintf('lt_q8: least MaixCAM margin %.3f V (corner %d); least XIAO margin %.3f V (corner %d)\n', w1, i1, w2, i2);

% ----------------------------------------------------------------- sweep ----
f = pf_figure(6.4, 8.2);
W = lt_raw(fullfile(P.lt, 'q8_sweep.raw')); TW = lt_steps(fullfile(P.lt, 'q8_sweep.log'));
nodes = {'V(v5)', S.ink; 'V(mx)', S.accent; 'V(xvin)', S.dark};
xl = [2.4 4.35];
ax = pf_axes(f, [0.10 0.66 0.58 0.315]);
yl = [3.3 5.2];
xlim(ax, xl); ylim(ax, yl);
for xv = [2.5 2.85 3.30]
    plot(ax, [xv xv], [3.95 yl(2)], ':', 'Color', S.mid, 'LineWidth', 0.8);    % clear of the legend below
end
plot(ax, xl, [crit_mx crit_mx], '--', 'Color', S.accent, 'LineWidth', 0.7);
plot(ax, xl, [vmin(0.195) vmin(0.195)], '--', 'Color', S.dark, 'LineWidth', 0.7);
ax2 = pf_axes(f, [0.10 0.525 0.58 0.085]);
xlim(ax2, xl); ylim(ax2, [0 2]);
for xv = [2.5 2.85 3.30]
    plot(ax2, [xv xv], [0 2], ':', 'Color', S.mid, 'LineWidth', 0.8);
end
lsty = {'-', '--'}; lw = [S.lw 0.8];
iin = zeros(2, 2);
for kk = 1:2
    r = find([TW.k] == kk, 1);
    x = lt_col(W, r, 'x'); N = lt_raw(fullfile(P.ng, sprintf('q8_sweep_k%d.raw', kk)));
    xn = lt_col(N, 1, 'x');
    for j = 1:3
        v = lt_col(W, r, nodes{j, 1});
        plot(ax, x, v, lsty{kk}, 'Color', nodes{j, 2}, 'LineWidth', lw(kk));
        q = 2.6:0.25:4.35;
        plot(ax, q, interp1(xn, lt_col(N, 1, lower(nodes{j, 1})), q), 'o', 'MarkerSize', 3.5, ...
            'MarkerFaceColor', 'w', 'MarkerEdgeColor', nodes{j, 2});
    end
    ii = -lt_col(W, r, 'I(Vpad)');
    plot(ax2, x, ii, lsty{kk}, 'Color', S.mid, 'LineWidth', lw(kk));
    plot(ax2, q, interp1(xn, -lt_col(N, 1, 'i(vpad)'), q), 'o', 'MarkerSize', 3.2, 'MarkerFaceColor', 'w', ...
        'MarkerEdgeColor', S.mid);
    iin(kk, :) = interp1(x, ii, [3.30 2.85]);
    lt_cmp('q8', sprintf('sweep k%d at 3.30, 2.85 V: 5 V, MaixCAM, XIAO VIN', kk), 'V', ...
        [interp1(x, lt_col(W, r, 'V(v5)'), [3.30 2.85]) interp1(x, lt_col(W, r, 'V(mx)'), [3.30 2.85]) ...
         interp1(x, lt_col(W, r, 'V(xvin)'), [3.30 2.85])], ...
        [interp1(xn, lt_col(N, 1, 'v(v5)'), [3.30 2.85]) interp1(xn, lt_col(N, 1, 'v(mx)'), [3.30 2.85]) ...
         interp1(xn, lt_col(N, 1, 'v(xvin)'), [3.30 2.85])]);
    lt_cmp('q8', sprintf('sweep k%d at 3.30, 2.85 V: regulator input current', kk), 'A', ...
        iin(kk, :), interp1(xn, -lt_col(N, 1, 'i(vpad)'), [3.30 2.85]));
end
ylabel(ax, 'voltage (V)');
set(ax, 'XTickLabel', []);
pf_label(ax, 2.5, yl(2), '2.5 V', S.mid, 'left', 'top', 2, -1);
pf_label(ax, 2.85, yl(2), '2.85 V', S.mid, 'left', 'top', 2, -1);
pf_label(ax, 3.30, yl(2), '3.30 V', S.mid, 'left', 'top', 2, -1);
pf_label(ax, 4.35, crit_mx, sprintf('MaixCAM needs %.2f V (est)', crit_mx), S.accent, 'right', 'bottom', -2, 1);
pf_label(ax, 4.35, vmin(0.195), sprintf('XIAO VIN needs %.2f V', vmin(0.195)), S.dark, 'right', 'bottom', -2, 1);
pf_label(ax, 2.55, 3.62, 'solid: set point 5.00 V, library diodes', S.mid, 'left', 'bottom', 0, 0);
pf_label(ax, 2.55, 3.62, 'dashed: set point 4.75 V, diodes at maximum', S.mid, 'left', 'top', 0, -1);
r1 = find([TW.k] == 1, 1);
ye = arrayfun(@(j) interp1(lt_col(W, r1, 'x'), lt_col(W, r1, nodes{j, 1}), xl(2)), 1:3);
pf_endlabels(ax, xl(2) * ones(1, 3), ye, {'5 V pad', 'MaixCAM input', 'XIAO VIN'}, nodes(:, 2)', 10);
xlabel(ax2, 'voltage at the battery pads (V)');
ylabel(ax2, 'input (A)');
pf_endlabels(ax2, xl(2), iin(1, 1) * 0 + interp1(lt_col(W, r1, 'x'), -lt_col(W, r1, 'I(Vpad)'), xl(2)), ...
    {'regulator input current'}, {S.mid}, 10);

% ------------------------------------------------------------- transient ----
Q = lt_raw(fullfile(P.lt, 'q8_tran.raw')); TQ = lt_steps(fullfile(P.lt, 'q8_tran.log'));
ax = pf_axes(f, [0.10 0.14 0.58 0.295]);
xl = [0 14]; yl = [3.35 5.15];
xlim(ax, xl); ylim(ax, yl);
plot(ax, xl, [crit_mx crit_mx], '--', 'Color', S.accent, 'LineWidth', 0.7);
plot(ax, [0 1 1 3 3 14], [vmin(0.25) vmin(0.25) vmin(0.49) vmin(0.49) vmin(0.25) vmin(0.25)], '--', ...
    'Color', S.dark, 'LineWidth', 0.7);
cases = {1, '-', S.lw; 5, '--', 0.8};
for j = 1:2
    kk = cases{j, 1};
    r = find([TQ.k] == kk, 1);
    t = lt_col(Q, r, 'x') * 1e3;
    N = lt_raw(fullfile(P.ng, sprintf('q8_tran_k%d.raw', kk)));
    tn = lt_col(N, 1, 'x') * 1e3;
    for nd = 1:3
        v = lt_col(Q, r, nodes{nd, 1});
        plot(ax, t, v, cases{j, 2}, 'Color', nodes{nd, 2}, 'LineWidth', cases{j, 3});
        q = 0.5:1:13.5;
        plot(ax, q, interp1(tn, lt_col(N, 1, lower(nodes{nd, 1})), q), 'o', 'MarkerSize', 3.2, ...
            'MarkerFaceColor', 'w', 'MarkerEdgeColor', nodes{nd, 2});
    end
end
for kk = 1:6
    r = find([TQ.k] == kk, 1); N = lt_raw(fullfile(P.ng, sprintf('q8_tran_k%d.raw', kk)));
    lt_cmp('q8', sprintf('step case %d: lowest 5 V, MaixCAM, XIAO VIN', kk), 'V', ...
        [min(lt_col(Q, r, 'V(v5)')) min(lt_col(Q, r, 'V(mx)')) min(lt_col(Q, r, 'V(xvin)'))], ...
        [min(lt_col(N, 1, 'v(v5)')) min(lt_col(N, 1, 'v(mx)')) min(lt_col(N, 1, 'v(xvin)'))]);
end
xlabel(ax, 'time (ms)');
ylabel(ax, 'voltage (V)');
pf_label(ax, 2, yl(2), 'Wi-Fi burst', S.mid, 'center', 'top', 0, -1);
pf_label(ax, 8.5, yl(2), 'MaixCAM 1.2 to 2.0 W', S.mid, 'center', 'top', 0, -1);
pf_label(ax, 4.2, 3.66, 'solid: set point 4.75 V, crossover 10 kHz', S.mid, 'left', 'bottom', 0, 0);
pf_label(ax, 4.2, 3.66, 'dashed: 5.00 V, 20 kHz; 0 C, diodes at maximum', S.mid, 'left', 'top', 0, -1);
pf_label(ax, 14, vmin(0.25), 'XIAO VIN needs', S.dark, 'right', 'bottom', -2, 1);
r1 = find([TQ.k] == 1, 1);
ye = arrayfun(@(j) lt_col(Q, r1, nodes{j, 1}), 1:3, 'UniformOutput', false);
ye = cellfun(@(v) v(end), ye);
pf_endlabels(ax, xl(2) * ones(1, 3), ye, {'5 V pad', 'MaixCAM input', 'XIAO VIN'}, nodes(:, 2)', 10);
fprintf('lt_q8: regulator input current %.3f A at 3.30 V and %.3f A at 2.85 V (5.00 V set point, typical loads)\n', ...
    iin(1, 1), iin(1, 2));

el_note(f, sprintf(['Lines: LTspice. Circles: ngspice. Regulator modelled (set point, loop, efficiency est). ' ...
    'Dotted: 2.5 V cut-off (est), 2.85 V (BetaFPV figure for the 3IN1 HD), 3.30 V throttle cap. ' ...
    'Least margins over the 54 corners: MaixCAM %+.3f V, XIAO VIN %+.3f V.'], w1, w2), 0.004);
lt_export(f, P, 'lt_q8');
