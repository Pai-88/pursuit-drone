function Lp = dt_rate_loop(S, P, M, axis_name, f, opt)
%DT_RATE_LOOP  Open-loop frequency response of one Betaflight rate axis with the frame's modes.
%   Control System Toolbox model: rigid body plus the CalculiX modes in modal state-space form, first-order motor lag,
%   output delay, and the PID with the filter stack S at the frequencies f (Hz).
%   opt: curve 'a' or 'b', tau (s), gain (multiplier on P, I and D), dmult (extra multiplier on D), tpa (false to
%   leave D unattenuated at hover), flex (true to add the frame modes), zeta, yaw_sign.
w = 2 * pi * f(:);
Ts = 1 / S.fs_pid;
z1 = exp(-1i * w * Ts);
Hg = dt_eval(S.gyro, f) .* exp(-1i * w * S.sensor_delay_s);
Hd = dt_eval(S.dterm, f);
g = P.pid.(axis_name);
T = P.(['thr_hover_' opt.curve]);
Kp = g(1) * P.Kp_scale;
Ki = g(2) * P.Ki_scale * (1 + 1.5 * strcmp(axis_name, 'yaw'));    % yaw Ki x 2.5, pid_init.c
if ~isfield(opt, 'dmult'), opt.dmult = 1; end
if ~isfield(opt, 'tpa'), opt.tpa = true; end
Kd = g(3) * P.Kd_scale * opt.dmult;
if opt.tpa, Kd = Kd * P.tpa(T); end
Cp = Kp * ones(size(w));
if strcmp(axis_name, 'yaw'), Cp = Cp .* yaw_pt1(w, S.fs_pid); end
C = opt.gain * (Cp + Ki * Ts ./ (1 - z1) + Kd * (1 - z1) / Ts .* Hd) .* Hg / P.mixer_scale;
act = P.du_dmix * P.(['dTdu_N_' opt.curve]);          % N of thrust per unit mixer output, each motor
mot = 1 ./ (1 + 1i * w * opt.tau);
del = exp(-1i * w * (Ts + P.dshot_s));
idx = strcmp(axis_name, {'roll', 'pitch', 'yaw'});
I = P.I_kg_m2(idx, idx);
lever = [4 * P.arm_m, 4 * P.arm_m, 4 * P.QT_m];
Grig = lever(idx) / I ./ (1i * w);                    % rad/s per N in the mixer pattern
Gflex = zeros(size(w));
if opt.flex
    sysf = flex_model(M.free, axis_name, opt);
    Gflex = squeeze(freqresp(sysf, w));
end
Lp.f = f(:);
Lp.C = C;
Lp.L = C * act .* mot .* del .* (Grig + Gflex(:)) * 180 / pi;
Lp.L_rigid = C * act .* mot .* del .* Grig * 180 / pi;
Lp.Cact = C * act .* mot .* del * 180 / pi;           % loop factor in front of the plant, rad/s per N
Lp.frd = frd(Lp.L, w);
Lp.thr = T;
end

function h = yaw_pt1(w, fs)
k = 2 * pi * 100 / fs; k = k / (k + 1);
h = k ./ (1 - (1 - k) * exp(-1i * w / fs));
end

function sys = flex_model(F, axis_name, opt)
[b, c] = dt_mode_gains(F, axis_name);
if strcmp(axis_name, 'yaw'), b = b * opt.yaw_sign; end
keep = 7:numel(F.f_hz);
n = numel(keep);
Am = zeros(2 * n); Bm = zeros(2 * n, 1); Cm = zeros(1, 2 * n);
for q = 1:n
    wk = 2 * pi * F.f_hz(keep(q));
    i = 2 * q - 1;
    Am(i:i + 1, i:i + 1) = [0 1; -wk^2 -2 * opt.zeta * wk];
    Bm(i + 1) = b(keep(q));
    Cm(i + 1) = c(keep(q));
end
sys = ss(Am, Bm, Cm, 0);
end
