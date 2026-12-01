function H = height_loop_now(P, opt)
% GENERATED from old/lib/height_loop.m with the firmware's range-age step added (companion.cpp EC-01): a range sample is moved to
% now on the filter's predicted climb rate, z + vz (age + range_age_extra_s), range_age_extra_s = 16.5 ms (companion.h). opt.age_comp
% is that total, 0 for the 22 Nov model.
%HEIGHT_LOOP  The companion's height loop as one 50 Hz linear model, about a steady hover.
%   Plant (continuous, exact zero-order-hold discretisation with the MSP delay inside the period):
%       throttle --(3 ms)--> thrust slope K_u through the 40 ms lag --> m dv/dt = F - drag v --> height
%   Sensors: range at age opt.age_r before each step (mean wait for the 50 Hz step, plus opt.range_delay);
%            accelerometer (true vertical acceleration) at age P.T_imu.
%   Companion, every 20 ms, in the order of companion.cpp and alt_hold.cpp:
%       Kalman predict on the accelerometer, update on the range with a constant gain (opt.K)
%       climb rate = 0.25 smoothing of the difference of the filtered height
%       throttle = kp e + ki sum(e Ts) - kd climb (+ the learned hover, frozen unless opt.learner)
%   Saturations, the setpoint slew and the innovation gate are not in the linear model.
%
%   H.L(w)        open loop broken at the throttle, -u_out / u_in, at w rad/s (z = exp(j w Ts))
%   H.Acl, H.Bsp  closed loop xi(k+1) = Acl xi(k) + Bsp sp(k); H.Cz picks the true height in xi
%   H.pz, H.ps    closed-loop poles in z and their equivalents s = log(z) / Ts
if nargin < 2, opt = struct(); end
S = [];
if ~isfield(opt, 'K')
    S = kf_height_steady(P);
    opt.K = S.Kbar;
end
if ~isfield(opt, 'age_r'), opt.age_r = 0.010; end            % mean 0 to 20 ms wait for the next step
if ~isfield(opt, 'range_delay'), opt.range_delay = P.range_delay; end
if ~isfield(opt, 'age_comp'), opt.age_comp = opt.age_r + 0.0165; end
if ~isfield(opt, 'age_a'), opt.age_a = P.T_imu; end
if ~isfield(opt, 'learner'), opt.learner = false; end
if ~isfield(opt, 'd'), opt.d = P.T_msp; end
if ~isfield(opt, 'tau_T'), opt.tau_T = P.tau_T; end
if ~isfield(opt, 'K_u'), opt.K_u = P.K_u; end
Ts = P.Ts; A_ = P.alt; m = P.m; c = P.c;

% ---------------------------------------------------------------- plant
Ap = [-1 / opt.tau_T 0 0; 1 / m -c 0; 0 1 0];        % x = [thrust change F; climb rate v; height z]
Bp = [opt.K_u / opt.tau_T; 0; 0];
Cz = [0 0 1];
Ca = [1 / m, -c, 0];                                 % true vertical acceleration, what the accelerometer reads
D = zoh_delay(Ap, Bp, Ts, opt.d);
[Mxr, M2r, M1r] = D.at(Ts - opt.age_r - opt.range_delay);
[Mxa, M2a, M1a] = D.at(Ts - opt.age_a);
Yx = [Cz * Mxr; Ca * Mxa]; Y2 = [Cz * M2r; Ca * M2a]; Y1 = [Cz * M1r; Ca * M1a];

% ------------------------------------------------------------- companion
% controller vector [h v cl i (hov) | z a sp]
K1 = opt.K(1); K2 = opt.K(2);
nc = 4 + opt.learner;
e_ = @(j, n) full(sparse(1, j, 1, 1, n));
N = nc + 3;
iz = nc + 1; ia = nc + 2; isp = nc + 3;
hp  = e_(1, N) + Ts * e_(2, N) + Ts^2 / 2 * e_(ia, N);
vp  = e_(2, N) + Ts * e_(ia, N);
zc  = e_(iz, N) + opt.age_comp * vp;
hn  = (1 - K1) * hp + K1 * zc;
vn  = vp - K2 * hp + K2 * zc;
cln = (1 - A_.climb_a) * e_(3, N) + A_.climb_a / Ts * (hn - e_(1, N));
err = e_(isp, N) - hn;
ii  = e_(4, N) + A_.ki * Ts * err;
pid = A_.kp * err + ii - A_.kd * cln;
if opt.learner
    al = A_.learn_hz * Ts;
    u   = e_(5, N) + pid;
    hov = e_(5, N) + al * pid;
    ii  = (1 - al) * ii;
    Cn = [hn; vn; cln; ii; hov];
else
    u = pid;
    Cn = [hn; vn; cln; ii];
end
Ac = Cn(:, 1:nc); By = Cn(:, [iz ia]); Bs = Cn(:, isp);
Cc = u(1:nc); Dy = u([iz ia]); Ds = u(isp);

% ------------------------------------------------------------ closed loop
% xi = [x(k-1); u(k-2); u(k-1); c(k-1)]
Acl = [D.Phi, D.G1, D.G0, zeros(3, nc);
       zeros(1, 3), 0, 1, zeros(1, nc);
       Dy * Yx, Dy * Y2, Dy * Y1, Cc;
       By * Yx, By * Y2, By * Y1, Ac];
Bsp = [zeros(3, 1); 0; Ds; Bs];
H.Acl = Acl; H.Bsp = Bsp; H.Cz = [Cz, 0, 0, zeros(1, nc)];
% sensor noise [range; accelerometer] enters where the measurements do
H.Bn = [zeros(3, 2); zeros(1, 2); Dy; By];
H.pz = eig(Acl);
H.ps = log(H.pz) / Ts;

% -------------------------------------------------- open loop at the throttle
Ao = Acl; Ao(5, :) = 0;                       % the u(k) row is the input now
Bo = zeros(size(Acl, 1), 1); Bo(5) = 1;
Co = [Dy * Yx, Dy * Y2, Dy * Y1, Cc];
H.Ao = Ao; H.Bo = Bo; H.Co = Co;
H.L = @(w) loop_eval(Ao, Bo, Co, w, Ts);
H.opt = opt; H.kf = S; H.Ts = Ts;
end

function L = loop_eval(Ao, Bo, Co, w, Ts)
n = size(Ao, 1);
L = zeros(size(w));
for k = 1:numel(w)
    z = exp(1i * w(k) * Ts);
    L(k) = -Co * ((z * eye(n) - Ao) \ Bo);
end
end
