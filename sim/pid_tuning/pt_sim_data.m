function D = pt_sim_data(S, B, tA, tB, tau, aircraft, curve, axis_name)
%PT_SIM_DATA  Workspace numbers of pursuit_pid_tune.slx: one aircraft and axis, default (A) and proposed (B) gains.
%   Plant in physical units: per-motor thrust difference (N) to gyro rate (deg/s), rigid body plus the FE modes below
%   400 Hz. The motor block is the thrust curve with motor_output_limit and idle, then the first-order lag.
if nargin < 6, aircraft = 2; end
if nargin < 7, curve = 'a'; end
if nargin < 8, axis_name = 'roll'; end
P = S.P;
chip = 'ICM42688P'; ch = P.chip.(chip); fs = ch.fs; Ts = 1 / fs;
a = B.air(aircraft);
op = B.ops(aircraft).(curve);
if strcmp(axis_name, 'roll'), J = a.Ixx; ix = 1; else, J = a.Iyy; ix = 2; end
f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
St = da_stack(S.cfg, fs, ch.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, fs));
D.T = 6; D.Ts = Ts; D.fs = fs;
D.sos_g = St.g; D.sos_d = St.d;
D.dnum = [1 -1] / Ts;
w = 2 * pi * S.bf.attitude_hz * 1.961459177 * Ts; k = w / (w + 1);
D.pt3n = k^3; D.pt3d = conv(conv([1 k - 1], [1 k - 1]), [1 k - 1]);
wr = 2 * pi * S.bf.iterm_relax_hz * Ts; kr = wr / (wr + 1);
D.relax_n = kr; D.relax_d = [1 kr - 1];
D.relax_thr = S.bf.iterm_relax_thr * 0.2;      % deg/s, ANGLE mode (flight/pid.c applyItermRelax)
D.pidsum = S.bf.pidsum;
D.td_steps = max(1, round((ch.hw_delay + Ts + P.t_esc) * fs));
for side = 'AB'
    if side == 'A', t = tA; else, t = tB; end
    if ix == 1, g = t.roll; else, g = t.pitch; end
    bp = (t.tpa_bp - 1000) / 1000;
    tpa = 1 - (t.tpa_rate / 100) / (1 - bp) * max(op.throttle - bp, 0);
    D.(['Kp_' side]) = S.bf.PTERM * g(1);
    D.(['Ki_' side]) = S.bf.ITERM * g(2);
    D.(['Kd_' side]) = S.bf.DTERM * g(3) * tpa;
    D.(['Kl_' side]) = t.level / 10;
end
% motors: output u (0 to 1), idle and limit, thrust curve at the hover point
D.u_h = op.u; D.du = S.bf.out_lim - S.bf.idle;
D.u_lo = S.bf.idle; D.u_hi = S.bf.out_lim;
D.u_bp = linspace(0, 1, 101);
switch curve
    case 'a', Tg = 107 * D.u_bp.^2;
    case 'b', Tg = 93 * D.u_bp + 14 * D.u_bp.^2;
    otherwise, error('pt_sim_data: curve a or b');
end
D.T_tab = Tg * 9.80665e-3;
D.T_h = interp1(D.u_bp, D.T_tab, D.u_h);
D.km = 1 - exp(-Ts / tau);
D.tau = tau;
% airframe, per-motor thrust difference (N) to rate (deg/s), modes below 400 Hz
M = P.modal.free.(axis_name);
keep = M.w < 2 * pi * 400;
wm = M.w(keep); r = M.r(keep) * 131.69 / a.m_g; n = numel(wm);
Ac = zeros(2 * n + 1); Bc = zeros(2 * n + 1, 1); Cc = zeros(1, 2 * n + 1);
Bc(1) = 4 * P.arm / J; Cc(1) = 1;
for q = 1:n
    i = 2 * q;
    Ac(i:i + 1, i:i + 1) = [0 1; -wm(q)^2 -2 * P.zeta * wm(q)];
    Bc(i + 1) = r(q); Cc(i + 1) = 1;
end
sysd = c2d(ss(Ac, Bc, Cc * 180 / pi, 0), Ts, 'zoh');
D.Ad = sysd.A; D.Bd = sysd.B; D.Cd = sysd.C; D.Dd = sysd.D;
D.arm = P.arm; D.J = J; D.m_g = a.m_g;
% disturbance and command defaults (a scenario overrides them)
D.cmd_t = [0; 6]; D.cmd_v = [0; 0];
D.gust_t = [0; 6]; D.gust_v = [0; 0];
D.noise_gain = 0;
X = da_noise_td(P, chip, 'T', D.T + 0.1, 'follow', 0, 'seed', 7);
D.vib = X.noise(:);
end
