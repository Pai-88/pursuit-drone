function Y = pt_yaw(S, B, Pkeep, Ilist)
%PT_YAW  Yaw rate loop: margins of the default P and I and the best integer pair over motor lag, inertia and torque.
%   Yaw moment = 4 (QT dT + J_r dw/dt): drag torque plus the reaction to spinning the rotors up (calc).
%   flight/pid_init.c: yaw Ki x 2.5, P term through a PT1 at yaw_lowpass_hz 100; D yaw is 0 by default.
f = B.f; s = 2i * pi * f;
QT = [4.0 5.56 7.0] * 1e-3;     % m, torque per thrust (est, dt_params)
Jr = 1.264e-7;                  % kg m2, rotor and prop (calc, pt_motor_lag)
corners = [];
for ic = 1:2, for ia = 1:numel(B.air), for iv = 1:3, for it = 1:numel(B.tau), for ig = 1:3, for iq = 1:3
    corners(end + 1, :) = [ic ia iv it ig iq]; %#ok<AGROW>
end, end, end, end, end, end
base = cell(2, numel(B.air), 3);
for ic = 1:2
    ch = S.P.chip.(B.chips{ic});
    for ia = 1:numel(B.air)
        a = B.air(ia); f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
        for iv = 1:3
            op = B.ops(ia).(B.curves{iv});
            St = da_stack(S.cfg, ch.fs, ch.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, ch.fs));
            base{ic, ia, iv} = struct('Hg', da_sosresp(St.g, f, ch.fs), 'act', op.act, 'Izz', a.Izz, ...
                'w0', 25500 * sqrt((a.m_g / 4) / 27.55) * 2 * pi / 60, 'T0', a.m_g / 4 * 9.80665e-3, ...
                'Ts', 1 / ch.fs, 'Td', ch.hw_delay + 1 / ch.fs + S.P.t_esc);
        end
    end
end
    function [pm, gm] = ev(P, I)
        pm = inf; gm = inf;
        for k = 1:size(corners, 1)
            c = corners(k, :); b = base{c(1), c(2), c(3)};
            z = exp(-s * b.Ts);
            kp = 2 * pi * 100 * b.Ts; kp = kp / (kp + 1);
            C = S.bf.PTERM * P * kp ./ (1 - (1 - kp) * z) + 2.5 * S.bf.ITERM * I * b.Ts ./ (1 - z);
            Kr = Jr * b.w0 / (2 * b.T0);
            G = 4 * (QT(c(6)) + Kr * s) / b.Izz ./ s * b.act * B.tg(c(5)) ./ (B.tau(c(4)) * s + 1) * 180 / pi / 1000 .* exp(-s * b.Td);
            [p, g] = da_margin(G .* b.Hg .* C, f);
            pm = min(pm, p); gm = min(gm, g);
        end
    end
[Y.def_pm, Y.def_gm] = ev(45, 80);
Y.n = size(corners, 1);
Y.P = Pkeep; Y.I = NaN; Y.pm = NaN; Y.gm = NaN;
for I = Ilist                     % the highest I that meets both limits with P at its default
    [p, g] = ev(Pkeep, I);
    fprintf('  yaw P %d I %d: PM %.1f deg, GM %.1f dB\n', Pkeep, I, p, g);
    if p >= 45 && g >= 6, Y.I = I; Y.pm = p; Y.gm = g; break; end
end
Y.use = [Y.P Y.I];
[Y.keep_pm, Y.keep_gm] = deal(Y.def_pm, Y.def_gm);
fprintf('yaw, %d corners: default P 45 I 80: PM %.1f deg, GM %.1f dB; used P %d I %d: PM %.1f, GM %.1f\n', Y.n, Y.def_pm, Y.def_gm, Y.P, Y.I, Y.pm, Y.gm);
end
