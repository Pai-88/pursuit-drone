% LT_Q9  docs/record/fig/lt_q9.{pdf,png}: I2C at 400 kHz, XIAO to the VL53L5CX
%
%   sim/electrical/run_onboard.sh (both simulators), then lt_onboard_all.m (or this script)
%
% Top: SCL at the front module after the XIAO releases it, for the pull-up cases, against the VL53L5CX's switching
% levels and the XIAO's VIH. Middle: SCL rise time, 30 to 70 % of 3.3 V, per pull-up case, against the VL53L5CX's
% 120 ns and the VL53L1X's 300 ns. Bottom: the falling edge at the module for the XIAO's drive strengths, against
% the VL53L5CX's -0.5 V absolute minimum.
% Lines and bars: LTspice. Circles: ngspice. Both run net/i2c_bus.inc unchanged.

P = lt_on_setup();
S = pf_style();
E = lt_raw(fullfile(P.lt, 'q9_edges.raw')); TE = lt_steps(fullfile(P.lt, 'q9_edges.log'));
D = lt_raw(fullfile(P.lt, 'q9_drive.raw')); TD = lt_steps(fullfile(P.lt, 'q9_drive.log'));
lab7 = {'10k module', '4.7k module', '2.2k module', '45k internal only', '10k + 2.2k at XIAO', ...
        '10k + rear 10k', '10k + rear 10k + 2.2k'};

% rise and fall from the raw data of both programs
cross = @(t, v, lev, t0, dir) t(find(t > t0 & (dir * (v - lev)) >= 0 & [0; dir * diff(v)] > 0, 1));
tr = zeros(7, 2); tf = tr; vmin = tr;
for k = 1:7
    for p = 1:2
        if p == 1
            r = find([TE.k] == k, 1); t = lt_col(E, r, 'x'); v = lt_col(E, r, 'V(sclf)');
        else
            N = lt_raw(fullfile(P.ng, sprintf('q9_edges_k%d.raw', k))); t = lt_col(N, 1, 'x'); v = lt_col(N, 1, 'v(sclf)');
        end
        tr(k, p) = cross(t, v, 2.31, 5.0e-6, 1) - cross(t, v, 0.99, 5.0e-6, 1);
        tf(k, p) = cross(t, v, 0.99, 3.69e-6, -1) - cross(t, v, 2.31, 3.69e-6, -1);
        vmin(k, p) = min(v(t > 3.6e-6 & t < 4.4e-6));
    end
end
lt_cmp('q9', 'SCL rise 30 to 70 % (7 pull-up cases)', 's', tr(:, 1), tr(:, 2));
lt_cmp('q9', 'SCL lowest after the fall (7 cases)', 'V', vmin(:, 1), vmin(:, 2));

% wiring revision C: R8 and R9 at the XIAO and drive strength 0 or 1, 16 cases (q9_revc.net, q9_i2c_bus.cir)
RC = lt_raw(fullfile(P.lt, 'q9_revc.raw')); TC = lt_steps(fullfile(P.lt, 'q9_revc.log'));
trc = zeros(16, 2); vrc = trc;
for k = 1:16
    for p = 1:2
        if p == 1
            r = find([TC.k] == k, 1); t = lt_col(RC, r, 'x'); v = lt_col(RC, r, 'V(sclf)');
        else
            N = lt_raw(fullfile(P.ng, sprintf('q9_revc_f%d.raw', k))); t = lt_col(N, 1, 'x'); v = lt_col(N, 1, 'v(sclf)');
        end
        trc(k, p) = cross(t, v, 2.31, 5.0e-6, 1) - cross(t, v, 0.99, 5.0e-6, 1);
        vrc(k, p) = min(v(t > 3.6e-6 & t < 4.4e-6));
    end
end
lt_cmp('q9', 'revision C: SCL rise (16 cases)', 's', trc(:, 1), trc(:, 2));
lt_cmp('q9', 'revision C: SCL lowest at the module (16 cases)', 'V', vrc(:, 1), vrc(:, 2));

f = pf_figure(6.4, 8.4);

% ---------------------------------------------------------- rising edges ----
ax = pf_axes(f, [0.10 0.70 0.56 0.27]);
t0 = 5.0e-6; xl = [-0.05 0.75]; yl = [-0.1 3.5];
xlim(ax, xl); ylim(ax, yl);
plot(ax, xl, [1.13 1.13], '--', 'Color', S.accent, 'LineWidth', 0.7);
plot(ax, xl, [0.99 0.99], '--', 'Color', S.accent, 'LineWidth', 0.7);
plot(ax, xl, [2.475 2.475], '--', 'Color', S.dark, 'LineWidth', 0.7);
sh = {1, S.ink, S.lw; 2, S.dark, S.lw; 3, S.accent, S.lw; 4, S.mid, S.lw};
ye = zeros(1, 4);
for j = 1:4
    k = sh{j, 1}; r = find([TE.k] == k, 1);
    t = lt_col(E, r, 'x'); v = lt_col(E, r, 'V(sclf)');
    s = t >= t0 + xl(1) * 1e-6 & t <= t0 + xl(2) * 1e-6;
    plot(ax, (t(s) - t0) * 1e6, v(s), '-', 'Color', sh{j, 2}, 'LineWidth', sh{j, 3});
    N = lt_raw(fullfile(P.ng, sprintf('q9_edges_k%d.raw', k)));
    tn = lt_col(N, 1, 'x'); vn = lt_col(N, 1, 'v(sclf)');
    q = t0 + (0.05:0.1:0.7) * 1e-6;
    plot(ax, (q - t0) * 1e6, interp1(tn, vn, q), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', ...
        'MarkerEdgeColor', sh{j, 2});
    ye(j) = interp1(t, v, t0 + xl(2) * 1e-6);
end
ye(1:3) = [3.05 3.2 3.35];
pf_endlabels(ax, xl(2) * ones(1, 4), ye, lab7(1:4), sh(:, 2)', 10);
xlabel(ax, 'time after the XIAO releases SCL (us)');
ylabel(ax, 'SCL at the VL53L5CX (V)');
pf_label(ax, 0.45, 1.13, 'VIH 1.13 V, VL53L5CX', S.accent, 'left', 'bottom', 0, 1);
pf_label(ax, 0.45, 0.99, 'VIL 0.99 V (0.3 x 3.3 V)', S.accent, 'left', 'top', 0, -1);
pf_label(ax, 0.45, 2.475, 'VIH 2.475 V, XIAO', S.dark, 'left', 'top', 0, -1);

% ------------------------------------------------------------ rise times ----
ax = pf_axes(f, [0.30 0.40 0.36 0.22]);
y = 7:-1:1;
barh(ax, y, tr(:, 1) * 1e9, 0.55, 'FaceColor', S.accent, 'EdgeColor', 'none');
plot(ax, tr(:, 2) * 1e9, y, 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.ink);
xlim(ax, [0 650]); ylim(ax, [0.4 7.6]);
plot(ax, [120 120], [0.4 7.6], '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, [300 300], [0.4 7.6], ':', 'Color', S.dark, 'LineWidth', 0.8);
yticks(ax, 1:7); yticklabels(ax, fliplr(lab7));
ax.XGrid = 'on';
xlabel(ax, 'SCL rise, 30 to 70 % (ns)');
for k = 1:7
    pf_label(ax, tr(k, 1) * 1e9, y(k), sprintf('%.0f', tr(k, 1) * 1e9), S.ink, 'left', 'middle', 3, 0);
end
pf_label(ax, 120, 5, '120 ns, VL53L5CX', S.dark, 'left', 'middle', 3, 0);
pf_label(ax, 300, 6, '300 ns, VL53L1X and I2C', S.dark, 'left', 'middle', 3, 0);

% --------------------------------------------------------- falling edges ----
ax = pf_axes(f, [0.10 0.115 0.56 0.215]);
t0 = 3.7e-6; xl = [-2 28]; yl = [-1.7 3.6];
xlim(ax, xl); ylim(ax, yl);
plot(ax, xl, [-0.5 -0.5], '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [0 0], '-', 'Color', S.light, 'LineWidth', 0.6);
sh = {0, S.mid, 0.9, 'strength 0'; 1, S.dark, 0.9, 'strength 1'; 2, S.accent, S.lw, 'strength 2 (default)'; ...
      3, S.ink, S.lw, 'strength 3'; 4, S.accent, 0.8, 'strength 2, 5 ns turn-on'};
ye = zeros(1, 5); dmin = zeros(5, 2);
for j = 1:5
    k = sh{j, 1}; r = find([TD.k] == k, 1);
    t = lt_col(D, r, 'x'); v = lt_col(D, r, 'V(sclf)');
    s = t >= t0 + xl(1) * 1e-9 & t <= t0 + xl(2) * 1e-9;
    ls = '-'; if j == 5, ls = '--'; end
    plot(ax, (t(s) - t0) * 1e9, v(s), ls, 'Color', sh{j, 2}, 'LineWidth', sh{j, 3});
    N = lt_raw(fullfile(P.ng, sprintf('q9_drive_d%d.raw', k)));
    tn = lt_col(N, 1, 'x'); vn = lt_col(N, 1, 'v(sclf)');
    dmin(j, :) = [min(v(t > 3.6e-6 & t < 4.4e-6)) min(vn(tn > 3.6e-6 & tn < 4.4e-6))];
    ye(j) = interp1(t, v, t0 + xl(2) * 1e-9);
    if k == 2
        q = t0 + (0:1:14) * 1e-9;
        plot(ax, (q - t0) * 1e9, interp1(tn, vn, q), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', ...
            'MarkerEdgeColor', S.accent);
    end
end
lt_cmp('q9', 'SCL lowest at the module, drive cases 0 to 4', 'V', dmin(:, 1), dmin(:, 2));
pf_endlabels(ax, xl(2) * ones(1, 5), ye + [0.5 0.3 0.1 -0.1 -0.3], sh(:, 4)', sh(:, 2)', 10);
xlabel(ax, 'time after the XIAO starts to pull SCL low (ns)');
ylabel(ax, 'SCL at the VL53L5CX (V)');
pf_label(ax, xl(2), -0.5, '-0.5 V absolute minimum, VL53L5CX', S.dark, 'right', 'top', -2, -1);
pf_label(ax, xl(2), yl(2), '2.2 kOhm on the module; 100 mm of 28 AWG (est)', S.mid, 'right', 'top', -2, -1);

el_note(f, ['Lines and bars: LTspice. Circles: ngspice (bottom panel: strength 2). 400 kHz, SCL low 1.3 us; leads, ' ...
    'module capacitance and the XIAO''s driver strengths other than 3 are estimates.'], 0.004);
lt_export(f, P, 'lt_q9');
