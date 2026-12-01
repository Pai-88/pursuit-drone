% LT_Q7  docs/record/fig/lt_q7.{pdf,png}: the 470 uF bulk capacitor against the cell-lead inductance
%
%   sim/electrical/run_onboard.sh (both simulators), then lt_onboard_all.m (or this script)
%
% (a) impedance at the battery pads against frequency, 160 nH of loop and 20 uF on the board, without and with the
%     470 uF; the 45 nH case is the pigtail and XT30 alone. (b) the pads over three PWM periods of the hover.
% (c) the pads through the throttle step with the four PWM clocks drifting, without and with the 470 uF (envelope
%     of 25 us bins). (d) ripple current in the 470 uF against its rating.
% Lines: LTspice. Circles: ngspice. Both run net/battery_path.inc, esc_pwm.inc, rail_5v.inc and models.inc
% unchanged. Also writes sim/electrical/out/q7_ac_peaks.csv and q7_cases.csv (both programs).

P = lt_on_setup();
S = pf_style();

% ------------------------------------------------------------- impedance ----
A = lt_raw(fullfile(P.lt, 'q7_ac.raw'));   TA = lt_steps(fullfile(P.lt, 'q7_ac.log'));
NA = lt_raw(fullfile(P.ng, 'q7_ac.raw'));  % 64 plots: lld outer, rbk, cbrd inner (q7_bulk_cap.cir)
lv = [1e-12 55e-9 115e-9 205e-9]; rv = [1e6 0.05 0.094 0.35]; cv = [10e-6 20e-6 47e-6 100e-6];
findrun = @(l, r, c) find(arrayfun(@(t) abs(t.lld - l) <= 1e-15 + 1e-6 * l && abs(t.rbk - r) <= 1e-9 * r ...
    && abs(t.cbrd - c) <= 1e-6 * c, TA), 1);
fid = fopen(fullfile(P.log, 'q7_ac_peaks.csv'), 'w');
fprintf(fid, 'loop_nh,rbk_ohm,cboard_uf,program,f_peak_hz,z_peak_ohm,z_24k_ohm,z_48k_ohm,z_96k_ohm\n');
fq = [24e3 48e3 96e3];
zl = zeros(64, 5); zn = zl; k = 0;
for il = 1:4
    for ir = 1:4
        for ic = 1:4
            k = k + 1;
            r = findrun(lv(il), rv(ir), cv(ic));
            f1 = real(lt_col(A, r, 'x')); z1 = abs(lt_col(A, r, 'V(pad)'));
            f2 = real(NA(k).data(:, 1)); z2 = abs(NA(k).data(:, strcmpi(NA(k).names, 'v(pad)')));
            sel = f1 > 1e3;
            [zp, ip] = max(z1 .* sel); zl(k, :) = [f1(ip) zp interp1(f1, z1, fq)];
            [zp, ip] = max(z2 .* (f2 > 1e3)); zn(k, :) = [f2(ip) zp interp1(f2, z2, fq)];
            lln = round((lv(il) + 45e-9) * 1e9);
            fprintf(fid, '%d,%g,%g,LTspice,%.0f,%.5f,%.5f,%.5f,%.5f\n', lln, rv(ir), cv(ic) * 1e6, zl(k, :));
            fprintf(fid, '%d,%g,%g,ngspice,%.0f,%.5f,%.5f,%.5f,%.5f\n', lln, rv(ir), cv(ic) * 1e6, zn(k, :));
        end
    end
end
fclose(fid);
lt_cmp('q7', 'impedance at 24, 48, 96 kHz (64 cases)', 'Ohm', zl(:, 3:5), zn(:, 3:5));
lt_cmp('q7', 'peak impedance (64 cases)', 'Ohm', zl(:, 2), zn(:, 2));

f = pf_figure(6.4, 10.0);
ax = pf_axes(f, [0.10 0.785 0.58 0.195]);
set(ax, 'XScale', 'log', 'YScale', 'log');
xl = [1e2 1e7]; yl = [3e-3 2];
xlim(ax, xl); ylim(ax, yl);
for q = fq
    plot(ax, [q q], yl, ':', 'Color', S.mid, 'LineWidth', 0.8);
end
show = {115e-9, 1e6, S.dark, '-', S.lw; 115e-9, 0.094, S.accent, '-', S.lw; 115e-9, 0.05, S.accent, '-', 0.6; ...
        115e-9, 0.35, S.accent, '--', 0.8; 1e-12, 1e6, S.mid, '-', 0.8};
labs = {'160 nH, no 470 uF', '470 uF, 0.094 Ohm', '0.05 Ohm', '0.35 Ohm (cold)', '45 nH, no 470 uF'};
ye = zeros(1, 5); cl = cell(1, 5);
for j = 1:5
    r = findrun(show{j, 1}, show{j, 2}, 20e-6);
    fr = real(lt_col(A, r, 'x')); z = abs(lt_col(A, r, 'V(pad)'));
    plot(ax, fr, z, show{j, 4}, 'Color', show{j, 3}, 'LineWidth', show{j, 5});
    il = find(abs(lv - show{j, 1}) <= 1e-15 + 1e-6 * show{j, 1}); ir = find(rv == show{j, 2});
    kk = (il - 1) * 16 + (ir - 1) * 4 + 2;
    fn = real(NA(kk).data(:, 1)); zn2 = abs(NA(kk).data(:, 2));
    q = logspace(3, 6.7, 9);
    plot(ax, q, interp1(fn, zn2, q), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', show{j, 3});
    ye(j) = interp1(fr, z, xl(2)); cl{j} = show{j, 3};
end
pf_endlabels(ax, xl(2) * ones(1, 5), ye, labs, cl, 9);
xlabel(ax, 'frequency (Hz)');
ylabel(ax, 'impedance at the pads (Ohm)');
pf_label(ax, 24e3, yl(2), '24', S.mid, 'center', 'top', 0, -1);
pf_label(ax, 48e3, yl(2), '48', S.mid, 'center', 'top', 0, -1);
pf_label(ax, 96e3, yl(2), '96 kHz PWM', S.mid, 'left', 'top', 2, -1);
pf_label(ax, 1.2e2, yl(1), '(a) board 20 uF', S.mid, 'left', 'bottom', 0, 2);

% ------------------------------------------------------------ transients ----
decks = {'q7_tran', 'q7_freq', 'q7_board', 'q7_drift', 'q7_polymer', 'q7_polydrift'};
NK = 21;                                       % 1 to 14 the 470 uF cases, 15 to 21 the polymer bank
LT = cell(1, NK); RUN = zeros(1, NK);
for d = 1:numel(decks)
    R = lt_raw(fullfile(P.lt, [decks{d} '.raw']));
    T = lt_steps(fullfile(P.lt, [decks{d} '.log']));
    for j = 1:numel(T)
        LT{T(j).k} = R; RUN(T(j).k) = j;
    end
end
win = @(k) any(k == [10 13 14 17 19 21]);
fid = fopen(fullfile(P.log, 'q7_cases.csv'), 'w');
fprintf(fid, ['case,program,pad_pp_hover_v,pad_pp_burst_v,pad_min_v,pad_max_v,cap_rms_hover_a,cap_rms_burst_a,' ...
    'lead_rms_hover_a,v5_min_v,v5_pp_burst_v,maixcam_min_v,xiao_vin_min_v\n']);
M = zeros(NK, 11, 2);
for k = 1:NK
    if win(k), w = [1e-3 8e-3 12e-3 16e-3 16e-3]; else, w = [1e-3 2e-3 10e-3 12e-3 12e-3]; end
    N = lt_raw(fullfile(P.ng, sprintf('q7_tran_k%d.raw', k)));
    for p = 1:2
        if p == 1
            R = LT{k}; r = RUN(k);
            g = @(nm) lt_col(R, r, nm);
            t = g('x'); vp = g('V(pad)'); ic = g('I(Vibk)'); il = g('I(Vilead)'); v5 = g('V(v5)');
            mx = g('V(mx)'); xv = g('V(xvin)');
        else
            g = @(nm) lt_col(N, 1, nm);
            t = g('x'); vp = g('v(pad)'); ic = g('i(vibk)'); il = g('i(vilead)'); v5 = g('v(v5)');
            mx = g('v(mx)'); xv = g('v(xvin)');
        end
        in = @(a, b) t >= a & t <= b;
        rms = @(y, a, b) sqrt(trapz(t(in(a, b)), y(in(a, b)).^2) / (b - a));
        M(k, :, p) = [max(vp(in(w(1), w(2)))) - min(vp(in(w(1), w(2)))), ...
            max(vp(in(w(3), w(4)))) - min(vp(in(w(3), w(4)))), min(vp(in(w(2), w(5)))), ...
            max(vp(in(w(1), w(5)))), rms(ic, w(1), w(2)), rms(ic, w(3), w(4)), rms(il, w(1), w(2)), ...
            min(v5(in(w(2), w(5)))), max(v5(in(w(3), w(4)))) - min(v5(in(w(3), w(4)))), ...
            min(mx(in(w(2), w(5)))), min(xv(in(w(2), w(5))))];
        prog = {'LTspice', 'ngspice'};
        fprintf(fid, '%d,%s,%s\n', k, prog{p}, strjoin(compose('%.5g', M(k, :, p)), ','));
    end
end
fclose(fid);
lt_cmp('q7', '470 uF rms current, hover and burst (14 cases)', 'A', M(1:14, 5:6, 1), M(1:14, 5:6, 2));
lt_cmp('q7', 'cell-lead rms current, hover (14 cases)', 'A', M(1:14, 7, 1), M(1:14, 7, 2));
lt_cmp('q7', 'pads lowest through the step (14 cases)', 'V', M(1:14, 3, 1), M(1:14, 3, 2));
o = 1:14; b = 15:NK;
lt_cmp('q7', '5 V pad lowest through the step (14 cases)', 'V', M(o, 8, 1), M(o, 8, 2));
lt_cmp('q7', 'polymer bank rms current, hover and burst (7 cases)', 'A', M(b, 5:6, 1), M(b, 5:6, 2));
lt_cmp('q7', 'polymer bank: pads lowest through the step (7 cases)', 'V', M(b, 3, 1), M(b, 3, 2));
lt_cmp('q7', 'polymer bank: pads highest (7 cases)', 'V', M(b, 4, 1), M(b, 4, 2));
lt_cmp('q7', 'polymer bank: 5 V pad lowest (7 cases)', 'V', M(b, 8, 1), M(b, 8, 2));

% pad ripple with the 30 ns switching spikes averaged out over 1 us (the spike peaks are the one quantity the two
% programs do not settle): the 470 uF in phase and drifting (cases 2, 10), then the polymer bank (15 to 21)
ka = [2 10 15:NK];
mavg = @(t, v, a, b) movmean(interp1(t, v, a:10e-9:b), 100, 'Endpoints', 'discard');
PA = zeros(numel(ka), 3, 2);
for j = 1:numel(ka)
    k = ka(j);
    if win(k), w = [1e-3 8e-3 12e-3 16e-3]; else, w = [1e-3 2e-3 10e-3 12e-3]; end
    for p = 1:2
        if p == 1
            t = abs(lt_col(LT{k}, RUN(k), 'x')); vp = lt_col(LT{k}, RUN(k), 'V(pad)');
        else
            N = lt_raw(fullfile(P.ng, sprintf('q7_tran_k%d.raw', k))); t = lt_col(N, 1, 'x'); vp = lt_col(N, 1, 'v(pad)');
        end
        [t, iu] = unique(t); vp = vp(iu);
        mh = mavg(t, vp, w(1), w(2)); mb = mavg(t, vp, w(3), w(4));
        PA(j, :, p) = [max(mh) - min(mh), max(mb) - min(mb), min(mb)];
    end
end
fid = fopen(fullfile(P.log, 'q7_pad_avg.csv'), 'w');
fprintf(fid, 'case,lt_pp_hover_v,ng_pp_hover_v,lt_pp_burst_v,ng_pp_burst_v,lt_low_burst_v,ng_low_burst_v\n');
for j = 1:numel(ka)
    fprintf(fid, '%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n', ka(j), PA(j, 1, 1), PA(j, 1, 2), PA(j, 2, 1), PA(j, 2, 2), ...
        PA(j, 3, 1), PA(j, 3, 2));
end
fclose(fid);
lt_cmp('q7', 'pads over 1 us: ripple and lowest (9 cases)', 'V', PA(:, :, 1), PA(:, :, 2));

% (b) three PWM periods of the hover
ax = pf_axes(f, [0.10 0.545 0.58 0.175]);
t0 = 1.5e-3; xl = [0 31.25]; yl = [0 7.6];
xlim(ax, xl); ylim(ax, yl);
sh = {1, S.dark, 0.9, 'no 470 uF, in phase'; 2, S.accent, S.lw, '470 uF, in phase'; 3, S.mid, S.lw, '470 uF, a quarter apart'};
ye = zeros(1, 3);
for j = 1:3
    k = sh{j, 1};
    t = lt_col(LT{k}, RUN(k), 'x'); v = lt_col(LT{k}, RUN(k), 'V(pad)');
    s = t >= t0 & t <= t0 + xl(2) * 1e-6;
    plot(ax, (t(s) - t0) * 1e6, v(s), '-', 'Color', sh{j, 2}, 'LineWidth', sh{j, 3});
    N = lt_raw(fullfile(P.ng, sprintf('q7_tran_k%d.raw', k)));
    tn = lt_col(N, 1, 'x'); vn = lt_col(N, 1, 'v(pad)');
    q = t0 + (1.3:2.6:31) * 1e-6;
    plot(ax, (q - t0) * 1e6, interp1(tn, vn, q), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', ...
        'MarkerEdgeColor', sh{j, 2});
    ye(j) = v(find(t >= t0 + xl(2) * 1e-6, 1));
end
pf_endlabels(ax, xl(2) * ones(1, 3), ye, sh(:, 4)', sh(:, 2)', 10);
xlabel(ax, 'time from 1.5 ms (us)');
ylabel(ax, 'voltage at the pads (V)');
pf_label(ax, 0.3, yl(2), '(b) hover, 96 kHz, board 20 uF', S.mid, 'left', 'top', 0, -1);

% (c) the step with the clocks drifting: envelope over 25 us bins
ax = pf_axes(f, [0.10 0.335 0.58 0.14]);
xl = [0 16]; yl = [-3 10];
xlim(ax, xl); ylim(ax, yl);
sh = {14, S.dark, 'no 470 uF'; 10, S.accent, '470 uF, 0.094 Ohm'};
for j = 1:2
    k = sh{j, 1};
    t = lt_col(LT{k}, RUN(k), 'x'); v = lt_col(LT{k}, RUN(k), 'V(pad)');
    e = 0:25e-6:16e-3; lo = nan(1, numel(e) - 1); hi = lo;
    b = discretize(t, e);
    ok = ~isnan(b);
    lo(1:max(b(ok))) = accumarray(b(ok), v(ok), [], @min)'; hi(1:max(b(ok))) = accumarray(b(ok), v(ok), [], @max)';
    xc = (e(1:end - 1) + 12.5e-6) * 1e3;
    fill(ax, [xc fliplr(xc)], [lo fliplr(hi)], sh{j, 2}, 'EdgeColor', 'none', 'FaceAlpha', 0.35 + 0.3 * (j == 2));
end
plot(ax, [8 8], yl, ':', 'Color', S.mid, 'LineWidth', 0.8);
xlabel(ax, 'time (ms)');
ylabel(ax, 'pads (V)');
pf_label(ax, 0.2, yl(2), '(c) clocks drifting', S.mid, 'left', 'top', 0, -1);
pf_label(ax, 8, yl(2), 'throttle step to the 70 % limit', S.mid, 'left', 'top', 3, -1);
pf_endlabels(ax, [xl(2) xl(2)], [8.5 2.2], sh(:, 3)', sh(:, 2)', 10);

% (d) ripple current in the 470 uF
ax = pf_axes(f, [0.10 0.135 0.58 0.125]);
ks = [2 3 4 7 9 10 11 12 13];
names = {'in', 'quarter', 'cold', '48 kHz', '24 kHz', 'drift', '47 uF', '100 uF', 'drift, 100 uF'};
xlim(ax, [0.4 numel(ks) + 0.6]); ylim(ax, [0 12.5]);
plot(ax, [0.4 numel(ks) + 0.6], [0.54 0.54], '--', 'Color', S.dark, 'LineWidth', 0.8);
bar(ax, (1:numel(ks)) - 0.18, M(ks, 5, 1), 0.34, 'FaceColor', S.accent, 'EdgeColor', 'none');
bar(ax, (1:numel(ks)) + 0.18, M(ks, 6, 1), 0.34, 'FaceColor', S.mid, 'EdgeColor', 'none');
plot(ax, (1:numel(ks)) - 0.18, M(ks, 5, 2), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.ink);
plot(ax, (1:numel(ks)) + 0.18, M(ks, 6, 2), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.ink);
xticks(ax, 1:numel(ks)); xticklabels(ax, names);
ylabel(ax, '470 uF rms (A)');
ax.YGrid = 'on';
pf_label(ax, numel(ks) + 0.6, 0.54, '0.54 A rating (6.3 x 11 mm, 100 kHz)', S.dark, 'left', 'middle', 3, 0);
pf_label(ax, numel(ks) + 0.6, 9.5, 'hover', S.accent, 'left', 'middle', 3, 0);
pf_label(ax, numel(ks) + 0.6, 7.5, 'burst', S.mid, 'left', 'middle', 3, 0);
pf_label(ax, 0.5, 12.5, '(d) 96 kHz in phase unless named; board 20 uF unless named', S.mid, 'left', 'top', 0, -1);

el_note(f, ['Lines and bars: LTspice. Circles: ngspice. Loop 160 nH, board 20 uF (est), ESC 96 kHz (est). ' ...
    'Hover at the 3.30 V point, 8.44 A to the ESC; burst 24 A.'], 0.004);
lt_export(f, P, 'lt_q7');
