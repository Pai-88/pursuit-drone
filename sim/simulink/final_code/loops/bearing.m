% BEARING  Linear bearing loop with the onboard settings (old/lib/bearing_loop.m) at both breaks, and the worst corner.
%   one_way and telemetry age from probe_yaw.csv (the SIL's own link). Corners: latency 45, 57.5, 100, 150 ms (ff/margin_corners),
%   yaw lag 33, 50, 67 ms (50 ms scaled by the study's 20 to 40 over 30 ms, est), telemetry stamp -20, 0, +20 ms (yaw_margin.py).
%   'command': the predictor sees the injected part; 'plant': it does not (what an error in the aircraft's yaw does).
H = fileparts(mfilename('fullpath')); U = fileparts(fileparts(H));
addpath(fullfile(U, 'old', 'lib'), fullfile(U, 'lib'), fullfile(U, 'mc'), U); addpath(H); maxNumCompThreads(1);
P = ctl_params('go'); T = readtable(fullfile(H, 'probe_yaw.csv')); n = T(abs(T.lat_ms - 57.5) < .01 & abs(T.tauY_ms - 50) < .01, :);
P.yaw.one_way = mean(n.one_way_s); Tt = mean(n.tel_age_mean);
w = logspace(-2, log10(pi / P.fol.T_result * .98), 6000);
fid = fopen(fullfile(H, 'bearing.csv'), 'w'); fprintf(fid, 'lat_ms,tauY_ms,stamp_ms,break,pm_deg,wc_hz,gm_db,w180_hz,gm_low_db,delay_ms,disk_alpha,disk_db,disk_deg\n');
for lat = [.0575 .045 .1 .15], for ty = [.05 .033 .067], for sk = [0 -.02 .02], for br = 1:2
    L = bl(P, w, lat, ty, Tt, sk, br); m = loop_marg(w, L); bn = {'command', 'plant'};
    fprintf(fid, '%g,%g,%g,%s,%.1f,%.3f,%.2f,%.2f,%.1f,%.0f,%.3f,%.2f,%.1f\n', lat * 1e3, ty * 1e3, sk * 1e3, bn{br}, m.pm_deg, m.wc / 2 / pi, m.gm_db, m.w180 / 2 / pi, m.gm_low_db, ...
        m.dm_s * 1e3, m.alpha, m.dgm, m.dpm);
end, end, end, end
fclose(fid);
% the SIL probe against the linear plant break
f2 = fopen(fullfile(H, 'probe_yaw_vs_lin.csv'), 'w'); fprintf(f2, 'lat_ms,tauY_ms,f_hz,sil_mag,sil_phase,lin_mag,lin_phase\n');
for i = 1:height(T)
    L = bl(P, 2 * pi * T.f_hz(i), T.lat_ms(i) / 1e3, T.tauY_ms(i) / 1e3, T.tel_age_mean(i), 0, 2);
    fprintf(f2, '%g,%g,%g,%.4f,%.1f,%.4f,%.1f\n', T.lat_ms(i), T.tauY_ms(i), T.f_hz(i), T.sil_mag(i), T.sil_phase(i), abs(L), angle(L) * 180 / pi);
end
fclose(f2); type(fullfile(H, 'probe_yaw_vs_lin.csv'));
B = readtable(fullfile(H, 'bearing.csv'), 'VariableNamingRule', 'preserve'); disp(B(1:2, :));
for b = {'command', 'plant'}, q = B(strcmp(B.('break'), b{1}), :); for c = {'pm_deg', 'gm_db', 'delay_ms', 'disk_db'}, [~, i] = min(q.(c{1})); disp([b{1} ' ' c{1}]); disp(q(i, :)); end, end

function L = bl(P, w, lat, ty, Tt, sk, br)
s = 1i * w; T = P.fol.T_result; kp = P.yaw.kp; kd = P.yaw.kd;
Tdn = P.fol.T_wifi + P.Ts / 2 + P.T_msp;                 % UART, companion wait, MSP
C = (kp + kd * (1 - exp(-s * T)) / T) .* (1 - exp(-s * T)) ./ (s * T);
d = P.yaw.one_way + P.yaw.fc_resp;
A = C .* exp(-s * (Tt + sk + Tdn)) ./ (ty * s + 1) ./ s;  % heading read Tt + sk old while the predictor takes it as Tt old
Bp = C .* (1 - exp(-s * (Tt + d))) ./ s;
if br == 1, L = A + Bp; else, L = A ./ (1 + Bp); end
end
