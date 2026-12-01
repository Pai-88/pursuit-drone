function r = da_stable(P, S, chip, q)
%DA_STABLE  Closed-loop pole check of the rate loop and the attitude loop for one corner (Control System Toolbox).
ch = P.chip.(chip); Ts = 1 / S.fs;
if strcmp(q.axis, 'roll'), pid = P.pid_roll; dm = P.dmax_roll; else, pid = P.pid_pitch; dm = P.dmax_pitch; end
Dg = pid(3); if q.dboost, Dg = dm; end
Kp = P.PTERM * pid(1); Ki = P.ITERM * pid(2); Kd = P.DTERM * Dg * P.tpa(P.ops.(q.curve).throttle);
Gd = c2d(da_plant_ss(P, q.axis, q.tau, q.mcase, q.mscale, q.curve) / 1000, Ts, 'zoh');
nd = max(1, round((ch.hw_delay + Ts + P.t_esc) / Ts));
Gd = Gd * ss(tf(1, [1 zeros(1, nd)], Ts));
Hg = sosss(S.g, Ts); Hd = sosss(S.d, Ts);
PI = ss(tf([Kp + Ki * Ts, -Kp], [1 -1], Ts));
Dz = ss(tf(Kd * [1 -1] / Ts, [1 0], Ts));
PI.u = 'e'; PI.y = 'up';
Dh = Dz * Hd; Dh.u = 'yf'; Dh.y = 'ud';
Gd.u = 'u'; Gd.y = 'y';
Hg.u = 'y'; Hg.y = 'yf';
s1 = sumblk('u = up - ud');
s2 = sumblk('e = sp - yf');
T = connect(PI, Dh, Gd, Hg, s1, s2, 'sp', 'yf');
r.rate = isstable(T);
w = 2 * pi * P.level_pt3_hz * 1.961459177 * Ts; k = w / (w + 1);
pt3 = ss(tf(k^3, conv(conv([1 k - 1], [1 k - 1]), [1 k - 1]), Ts, 'Variable', 'z^-1'));
Lang = P.level_gain * pt3 * T * ss(tf(Ts, [1 -1], Ts));
r.attitude = isstable(feedback(Lang, 1));
end

function H = sosss(sos, Ts)
H = ss(1, 'Ts', Ts);
for k = 1:size(sos, 1)
    H = H * ss(tf(sos(k, 1:3), sos(k, 4:6), Ts, 'Variable', 'z^-1'));
end
end
