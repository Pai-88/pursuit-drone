% PID_FINAL  First-hover tune and the table rows of sim/pid_tuning on the Quatrefoil inertia. Reads sim/pid_tuning, writes
%   pid_final.csv, pid_by_lag.csv, pid_corners.mat here. Method, filters, curves, lags, thrust gain: the study's (pt_bank, pt_eval).
H = fileparts(mfilename('fullpath')); RT = fileparts(fileparts(fileparts(fileparts(H))));
addpath(fullfile(RT, 'sim', 'pid_tuning')); addpath(H); maxNumCompThreads(1); S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat')); T = load(fullfile(S.out, 'tunes.mat')); def = pt_default_tune(S);
fid = fopen(fullfile(H, 'pid_final.csv'), 'w');
fprintf(fid, 'set,tune,lags_ms,axis,pass,disk_pass,n,unstable,rate_pm,rate_gm,att_pm,att_gm,disk_db,disk_deg,rate_delay_ms,att_delay_ms,fc_min,fc_max,worst_case\n');
% 1 the study's own four aircraft on the 23 Nov plant file (build frameB): must give 16,636 of 18,144
setenv('PURSUIT_BUILD', 'frameB'); B0 = pt_bank(S, I.A); setenv('PURSUIT_BUILD', ''); put(fid, 'study inertia (check)', S, B0, T.first, struct(), '10 to 60');
% 2 Quatrefoil: RELEASE mass 128.42, 128.27 with the repository inertia, 125 and 131 g scaled (mc_draw)
J = [7.58e-5 1.571e-4 2.222e-4]; A = I.A; A.case = A.case(1:0);
for m = [128.42 125 131]
    k = m / 128.27; if m == 128.42, k = 1; end
    A.case(end + 1) = struct('name', sprintf('Quatrefoil %.2f g', m), 'tag', 'calc', 'm_g', m, 'cg_mm', [.65 .68 11.42], 'Ixx', J(1) * k, 'Iyy', J(2) * k, 'Izz', J(3) * k, 'groups', []); %#ok<SAGROW>
end
B = pt_bank(S, A); fprintf('ops go %.3f %.3f a %.3f %.3f b %.3f %.3f\n', B.ops(1).go.throttle, B.ops(1).go.act, B.ops(1).a.throttle, B.ops(1).a.act, B.ops(1).b.throttle, B.ops(1).b.act);
tm20 = round(B.tau * 1e3) >= 20;
for ax = 0:2
    s0 = struct(); if ax, s0.axis = ax; end
    put(fid, 'Quatrefoil, v3.4 frame modes', S, B, T.first, s0, '10 to 60'); s0.tau = tm20; put(fid, 'Quatrefoil, v3.4 frame modes', S, B, T.first, s0, '20 to 60');
    for k = 1:numel(T.table), r = T.table{k}; s0.tau = round(B.tau * 1e3) >= r.lag_ms(1) & round(B.tau * 1e3) <= r.lag_ms(2); put(fid, 'Quatrefoil, v3.4 frame modes', S, B, r, s0, sprintf('%g to %g', r.lag_ms)); end
    s0 = rmfield(s0, 'tau'); put(fid, 'Quatrefoil, v3.4 frame modes', S, B, def, s0, '10 to 60');
end
% 3 rigid body alone (no frame mode): what the inertia does by itself
Sr = S; for c = {'free', 'bond', 'slip'}, for a = {'roll', 'pitch'}, Sr.P.modal.(c{1}).(a{1}).r = 0 * S.P.modal.(c{1}).(a{1}).r; end, end
Br = pt_bank(Sr, A);
for ax = 0:2, s0 = struct('tau', tm20); if ax, s0.axis = ax; end, put(fid, 'Quatrefoil, rigid body', S, Br, T.first, s0, '20 to 60'); s0 = rmfield(s0, 'tau'); put(fid, 'Quatrefoil, rigid body', S, Br, T.first, s0, '10 to 60'); end
fclose(fid);
f2 = fopen(fullfile(H, 'pid_by_lag.csv'), 'w'); fprintf(f2, 'plant,axis,lag_ms,pass,n,rate_pm,rate_gm,att_gm,disk_db,disk_deg,delay_ms\n');
Bw = B; Bw.tau = [10 15 20 25 30 35 40 45 50 55 60] * 1e-3; Bx = Br; Bx.tau = Bw.tau; nm = {'v3.4 modes', 'rigid'};
for v = 1:2, bb = {Bw, Bx}; for ax = 1:2, R = fc_eval(S, bb{v}, T.first, struct('axis', ax));
    for t = Bw.tau, q = abs(R.map(:, 8) - t) < 1e-6; fprintf(f2, '%s,%s,%g,%d,%d,%.1f,%.2f,%.2f,%.2f,%.1f,%.1f\n', nm{v}, B.axes{ax}, t * 1e3, nnz(R.pass(q)), nnz(q), ...
        min(R.E(q, 1)), min(R.E(q, 2)), min(R.E(q, 4)), min(min(R.E(q, [5 7]))), min(min(R.E(q, [6 8]))), 1e3 * min(R.E(q, 11))); end, end, end
fclose(f2);
% yaw with the Quatrefoil Izz (pt_yaw: P 45, I 30)
x = evalc('Y = pt_yaw(S, B, 45, 30);'); x = str2double(regexp(x, 'PM ([\d.]+) deg, GM ([\d.]+)', 'tokens', 'once')); Y.pm = x(1); Y.gm = x(2); YI = pt_yaw(S, B, 45, 29:-1:10); fprintf('yaw I that meets 45 deg: %g, %.1f deg %.1f dB\n', YI.I, YI.pm, YI.gm); Y2 = pt_yaw(S, B0, 45, 30); f3 = fopen(fullfile(H, 'pid_yaw.csv'), 'w');
fprintf(f3, 'inertia,corners,P,I,pm,gm,I80_pm,I80_gm\nQuatrefoil Izz 2.222e-4,%d,45,30,%.1f,%.1f,%.1f,%.1f\nstudy,%d,45,30,%.1f,%.1f,%.1f,%.1f\nQuatrefoil highest I meeting 45 deg,%d,45,%d,%.1f,%.1f,,\n', Y.n, Y.pm, Y.gm, Y.def_pm, Y.def_gm, Y2.n, Y2.pm, Y2.gm, Y2.def_pm, Y2.def_gm, YI.n, YI.I, YI.pm, YI.gm); fclose(f3);
% worst-case disk margin (Robust Control Toolbox), as pt_step5_robust, 20 to 60 ms, curve a
f4 = fopen(fullfile(H, 'pid_wcdisk.csv'), 'w'); fprintf(f4, 'set,axis,lags,wc_disk_db_lo,wc_disk_db_hi,wc_disk_deg_lo\n');
for v = 1:2, bb = {B0, B}; n = {'study', 'Quatrefoil'}; ac = [2 1];
    for ax = {'roll', 'pitch'}, M = pt_robust_model(S, bb{v}, [20 60] * 1e-3, ac(v), 'a', ax{1}); t = T.first; g = t.(ax{1});
        tpa = 1 - (t.tpa_rate / 100) / (1 - .8) * max(M.throttle - .8, 0);
        C = S.bf.PTERM * g(1) + S.bf.ITERM * g(2) * tf(1, [1 0]) + S.bf.DTERM * g(3) * tpa * tf([1 0], [1 / (2 * pi * 2000) 1]) * M.Hd;
        w = 2 * pi * unique([logspace(log10(0.5), log10(900), 260), linspace(95, 160, 120)]);
        wd = wcdiskmargin(ufrd(M.G * M.Hg * C, w), 'siso', wcOptions('Display', 'off', 'Sensitivity', 'off')); al = [wd.LowerBound wd.UpperBound];
        fprintf(f4, '%s,%s,20 to 60,%.2f,%.2f,%.1f\n', n{v}, ax{1}, 20 * log10((2 + al) ./ (2 - al)), 2 * atand(al(1) / 2)); end, end
fclose(f4);
save(fullfile(H, 'pid_corners.mat'), 'A');
for c = {'pid_final', 'pid_by_lag', 'pid_yaw', 'pid_wcdisk'}, type(fullfile(H, [c{1} '.csv'])); end

function put(fid, set, S, B, t, sel, lags)
R = fc_eval(S, B, t, sel); E = double(R.E); [~, i] = min(double(R.J)); m = R.map(i, :); an = 'both'; if isfield(sel, 'axis'), an = B.axes{sel.axis}; end
fprintf(fid, '%s,%s,%s,%s,%d,%d,%d,%d,%.1f,%.2f,%.1f,%.2f,%.2f,%.1f,%.1f,%.0f,%.1f,%.1f,%s %s frame %s x%.2f %s curve %s lag %.0f ms gain %.1f\n', set, t.name, lags, an, R.n_pass, R.n_pass_disk, R.n, ...
    nnz(~R.stable), min(E(:, 1)), min(E(:, 2)), min(E(:, 3)), min(E(:, 4)), min(min(E(:, [5 7]))), min(min(E(:, [6 8]))), 1e3 * min(E(:, 11)), 1e3 * min(E(:, 12)), min(E(:, 10)), max(E(:, 10)), ...
    B.chips{m(1)}, B.axes{m(2)}, B.mcases{m(3)}, B.mscales(m(4)), B.air(m(5)).name, B.curves{m(6)}, m(8) * 1e3, m(9));
end
