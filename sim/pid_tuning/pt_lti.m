function [L, T] = pt_lti(S, B, t, tau)
%PT_LTI  Discrete LTI rate loop L (opened at the mixer) and attitude step T, two-pack aircraft, curve a, roll, ICM-42688-P.
D = pt_sim_data(S, B, t, t, tau, 2, 'a', 'roll');
Ts = D.Ts;
G = ss(D.Ad, D.Bd, D.Cd, D.Dd, Ts);
act = interp1(D.u_bp, gradient(D.T_tab, D.u_bp), D.u_h) * D.du;
lag = tf(D.km, [1 D.km - 1], Ts, 'Variable', 'z^-1');
dly = tf(1, [1 zeros(1, D.td_steps)], Ts);
P = ss(G * ss(lag) * ss(dly) * act / 1000);
Hg = sosss(D.sos_g, Ts); Hd = sosss(D.sos_d, Ts);
PI = ss(tf([D.Kp_B + D.Ki_B * Ts, -D.Kp_B], [1 -1], Ts));
Dz = ss(tf(D.Kd_B * [1 -1] / Ts, [1 0], Ts));
L = minreal(P * Hg * (PI + Dz * Hd), 1e-7, false);
PI.u = 'e'; PI.y = 'up';
Dh = Dz * Hd; Dh.u = 'yf'; Dh.y = 'ud';
P.u = 'u'; P.y = 'y';
Hg.u = 'y'; Hg.y = 'yf';
s1 = sumblk('u = up - ud');
s2 = sumblk('e = sp - yf');
Rate = connect(PI, Dh, P, Hg, s1, s2, 'sp', 'yf');
pt3 = ss(tf(D.pt3n, D.pt3d, Ts, 'Variable', 'z^-1'));
Lang = D.Kl_B * pt3 * Rate * ss(tf(Ts, [1 -1], Ts));
T = feedback(Lang, 1);
end

function H = sosss(sos, Ts)
H = ss(1, 'Ts', Ts);
for k = 1:size(sos, 1)
    H = H * ss(tf(sos(k, 1:3), sos(k, 4:6), Ts, 'Variable', 'z^-1'));
end
end
