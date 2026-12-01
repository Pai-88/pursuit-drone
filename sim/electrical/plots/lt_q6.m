% LT_Q6  docs/record/fig/lt_q6.{pdf,png}: the battery path with the 30 A fuse, onboard build
%
%   sim/electrical/run_onboard.sh (both simulators), then lt_onboard_all.m (or this script)
%
% Top: voltage at the battery pads against load current at three open-circuit voltages, fuse fitted (solid) and
% not (dashed), with the hover at the 3.30 V point and the 24 A burst marked. Middle: a 0.5 s burst of 24 A from
% the 3.30 V hover point. Bottom: current in the cell lead after a short at the pads, and the moment its integral
% of i^2 reaches the fuse's melting I2t of 1130 A2s.
% Lines: LTspice. Circles: ngspice. Both run net/battery_path.inc and net/q6_loads.inc unchanged.

P = lt_on_setup();
S = pf_style();
cap = 3.30; land = 3.15;

% ------------------------------------------------------------------ read ----
L = lt_raw(fullfile(P.lt, 'q6_load.raw'));      TL = lt_steps(fullfile(P.lt, 'q6_load.log'));
H = lt_raw(fullfile(P.lt, 'q6_hover.raw'));     TH = lt_steps(fullfile(P.lt, 'q6_hover.log'));
B = lt_raw(fullfile(P.lt, 'q6_burst.raw'));     TB = lt_steps(fullfile(P.lt, 'q6_burst.log'));
X = lt_raw(fullfile(P.lt, 'q6_short.raw'));     TX = lt_steps(fullfile(P.lt, 'q6_short.log'));
rfs = {'1u', '2.5m'}; rfv = [1e-6 2.5e-3];
ocs = {'4.1', '3.7', '3.4', '3.5843'}; ocv = [4.1 3.7 3.4 3.5843];
pick = @(T, varargin) find(arrayfun(@(t) all(cellfun(@(f, v) abs(t.(f) - v) <= 1e-9 * max(1, abs(v)), ...
    varargin(1:2:end), varargin(2:2:end))), T), 1);

f = pf_figure(6.4, 8.6);
col = {S.ink, S.accent, S.mid};
mk = {'o', 'MarkerSize', 4, 'MarkerFaceColor', 'w', 'LineWidth', 0.9, 'LineStyle', 'none'};

% ------------------------------------------------- pads against current ----
ax = pf_axes(f, [0.10 0.715 0.60 0.27]);
xl = [0 30]; yl = [2.4 4.2];
xlim(ax, xl); ylim(ax, yl);
ih330 = 9.7576;                                      % hover current at the 3.30 V point (q6 result)
plot(ax, [ih330 ih330], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, [24 24], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, xl, [cap cap], '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [land land], '--', 'Color', S.dark, 'LineWidth', 0.8);
dmax = 0; nc = 0; ylab = zeros(1, 3);
for j = [1 3 2]
    for i = 1:2
        r = pick(TL, 'rfuse', rfv(i), 'voc', ocv(j));
        x = lt_col(L, r, 'x'); v = lt_col(L, r, 'V(pad)');
        if i == 2
            plot(ax, x, v, '-', 'Color', col{j}, 'LineWidth', S.lw);
            ylab(j) = interp1(x, v, xl(2));
        else
            plot(ax, x, v, '--', 'Color', col{j}, 'LineWidth', 0.7);
        end
        N = lt_raw(fullfile(P.ng, sprintf('q6_load_rf%s_oc%s.raw', rfs{i}, ocs{j})));
        xn = lt_col(N, 1, 'x'); vn = lt_col(N, 1, 'v(pad)');
        if i == 2
            q = 0:3:30;
            plot(ax, q, interp1(xn, vn, q), mk{:}, 'MarkerEdgeColor', col{j});
        end
        dmax = max(dmax, max(abs(interp1(x, v, 0:0.5:30) - interp1(xn, vn, 0:0.5:30))));
        nc = nc + 61;
    end
end
xlabel(ax, 'load current at the pads (A)');
ylabel(ax, 'voltage at the pads (V)');
pf_label(ax, ih330, yl(2), 'hover at 3.30 V, 9.76 A', S.mid, 'left', 'top', 3, -1);
pf_label(ax, 24, yl(2), '24 A burst', S.mid, 'left', 'top', 3, -1);
pf_endlabels(ax, [xl(2) xl(2) xl(2)], ylab, {'4.1 V open circuit', '3.7 V', '3.4 V'}, col, 10);
pf_label(ax, 10.5, 2.60, 'solid: fuse fitted, 2.5 mOhm', S.mid, 'left', 'bottom', 0, 0);
pf_label(ax, 10.5, 2.60, 'dashed: no fuse', S.mid, 'left', 'top', 0, -1);
fprintf('lt_q6: pads against current, %d points, largest |LTspice - ngspice| %.3g mV\n', nc, dmax * 1e3);

% thresholds of the hover from both programs
for i = 1:2
    r = pick(TH, 'rfuse', rfv(i));
    x = lt_col(H, r, 'x'); v = lt_col(H, r, 'V(pad)');
    N = lt_raw(fullfile(P.ng, sprintf('q6_hover_rf%s.raw', rfs{i})));
    xn = lt_col(N, 1, 'x'); vn = lt_col(N, 1, 'v(pad)');
    thl = [interp1(v, x, cap) interp1(v, x, land)];
    thn = [interp1(vn, xn, cap) interp1(vn, xn, land)];
    lt_cmp('q6', sprintf('open circuit at 3.30 and 3.15 V, rfuse %s', rfs{i}), 'V', thl, thn);
    if i == 2, th = thl; else, th0 = thl; end
end

% ---------------------------------------------------------------- burst ----
ax = pf_axes(f, [0.10 0.415 0.60 0.23]);
xl = [0 1]; yl = [2.7 3.45];
xlim(ax, xl); ylim(ax, yl);
plot(ax, xl, [cap cap], '--', 'Color', S.dark, 'LineWidth', 0.8);
plot(ax, xl, [land land], '--', 'Color', S.dark, 'LineWidth', 0.8);
tq = [0.05 0.09 0.103 0.3 0.599 0.8];
lo = zeros(1, 2);
for i = 1:2
    r = pick(TB, 'rfuse', rfv(i));
    t = lt_col(B, r, 'x'); v = lt_col(B, r, 'V(pad)');
    N = lt_raw(fullfile(P.ng, sprintf('q6_burst_rf%s.raw', rfs{i})));
    tn = lt_col(N, 1, 'x'); vn = lt_col(N, 1, 'v(pad)');
    if i == 2
        plot(ax, t, v, '-', 'Color', S.accent, 'LineWidth', S.lw);
        plot(ax, tq, interp1(tn, vn, tq), mk{:}, 'MarkerEdgeColor', S.accent);
    else
        plot(ax, t, v, '--', 'Color', S.dark, 'LineWidth', 0.8);
    end
    lo(i) = min(v(t > 0.1 & t < 0.6));
    lt_cmp('q6', sprintf('burst pads at %s s, rfuse %s', strjoin(compose('%g', tq), ' '), rfs{i}), 'V', ...
        interp1(t, v, tq), interp1(tn, vn, tq));
end
xlabel(ax, 'time (s)');
ylabel(ax, 'voltage at the pads (V)');
pf_label(ax, 0.35, yl(2), '24 A for 0.5 s in place of the hover', S.mid, 'center', 'top', 0, -2);
pf_label(ax, 0.6, lo(2), sprintf('%.3f V with the fuse', lo(2)), S.accent, 'right', 'top', -4, -3);
pf_label(ax, 0.59, lo(1), sprintf('%.3f V without', lo(1)), S.dark, 'right', 'bottom', 0, 14);
pf_endlabels(ax, [xl(2) xl(2)], [cap land], {'3.30 V throttle cap', '3.15 V landing'}, {S.dark, S.dark}, 12);

% ---------------------------------------------------------------- short ----
ax = pf_axes(f, [0.10 0.115 0.60 0.22]);
xl = [0 0.2]; yl = [0 210];
xlim(ax, xl); ylim(ax, yl);
tsh = 1e-3;                                          % the short closes 1 ms into the run
cases = {4.1, 1e-3, '4.1', '1m', S.ink, '-'; 4.1, 20e-3, '4.1', '20m', S.ink, '--'; ...
         3.4, 1e-3, '3.4', '1m', S.accent, '-'; 3.4, 20e-3, '3.4', '20m', S.accent, '--'};
tm = zeros(1, 4); tmn = zeros(1, 4); ye = zeros(1, 4); lab = cell(1, 4); cl = cell(1, 4);
for c = 1:4
    r = pick(TX, 'voc', cases{c, 1}, 'rsh', cases{c, 2});
    t = lt_col(X, r, 'x'); i2 = lt_col(X, r, 'V(i2t)'); ii = lt_col(X, r, 'I(Vilead)');
    N = lt_raw(fullfile(P.ng, sprintf('q6_short_oc%s_r%s.raw', cases{c, 3}, cases{c, 4})));
    tn = lt_col(N, 1, 'x'); i2n = lt_col(N, 1, 'v(i2t)');
    tm(c) = interp1(i2(t > tsh), t(t > tsh), 1130) - tsh;       % time after the short closes
    tmn(c) = interp1(i2n(tn > tsh), tn(tn > tsh), 1130) - tsh;
    plot(ax, t - tsh, ii, cases{c, 6}, 'Color', cases{c, 5}, 'LineWidth', S.lw * (c == 1 || c == 3) + 0.8 * (c == 2 || c == 4));
    plot(ax, tm(c), interp1(t - tsh, ii, tm(c)), 'o', 'MarkerSize', 5, 'MarkerFaceColor', cases{c, 5}, ...
        'MarkerEdgeColor', cases{c, 5});
    ye(c) = interp1(t - tsh, ii, xl(2));
    lab{c} = sprintf('%s mOhm, %s V: %.0f ms', erase(cases{c, 4}, 'm'), cases{c, 3}, tm(c) * 1e3);
    cl{c} = cases{c, 5};
end
lt_cmp('q6', 'short: time after it to 1130 A2s (4 cases)', 's', tm, tmn);
pf_endlabels(ax, xl(2) * ones(1, 4), ye, lab, cl, 10);
xlabel(ax, 'time after the short (s)');
ylabel(ax, 'current in the cell lead (A)');
pf_label(ax, xl(2), yl(1), 'dots: integral of i^2 reaches the fuse''s 1130 A2s (melting, spec)', S.mid, ...
    'right', 'bottom', -2, 3);
xlim(ax, [0 0.2]);

el_note(f, sprintf(['Lines: LTspice. Circles: ngspice. A 32.2 W hover reads 3.30 V at the pads from %.4f V ' ...
    'open circuit with the fuse and from %.4f V without it, 3.15 V from %.4f V.'], th(1), th0(1), th(2)), 0.004);
lt_export(f, P, 'lt_q6');
