function ops = pt_ops(S, m_g)
%PT_OPS  Hover operating point of each thrust curve at all-up mass m_g.
%   Curves a and b: sim/dyn_toolbox dt_params. Curve go: as da_params, through pursuit_params at this mass.
%   act is newtons per motor for one unit of mixer output, throttle is Betaflight's 0 to 1 throttle (the TPA argument).
g = 9.80665;
idle = S.bf.idle; lim = S.bf.out_lim; du = lim - idle;
Tg = m_g / 4;
ua = sqrt(Tg / 107);
ops.a = struct('throttle', (ua - idle) / du, 'act', du * 2 * 107 * ua * g / 1000, 'u', ua);
r = roots([14 93 -Tg]); ub = r(r > 0 & r < 1);
ops.b = struct('throttle', (ub - idle) / du, 'act', du * (93 + 28 * ub) * g / 1000, 'u', ub);
addpath(fullfile(S.root, 'sim', 'simulink'));
R = pursuit_params('m', m_g / 1000);
rmpath(fullfile(S.root, 'sim', 'simulink'));
v = R.v_hover;
good = 1 - min(max((R.sag_full - v) / (R.sag_full - R.sag_warn), 0), 1);
att = (R.sag_full - R.sag_warn) / R.sag_full * good;
hi = R.out_lim - att * (R.out_lim - idle);
urange = hi - idle;
Tt = R.thr_g(:) * (v / R.v_ref)^2; U = R.thr_u(:);
ug = interp1(Tt, U, R.hover_g);
d = 0.005;
dT = (interp1(U, Tt, ug + d) - interp1(U, Tt, ug - d)) / (2 * d);
ops.go = struct('throttle', (ug - idle) / urange, 'act', dT / 1000 * g * urange, 'u', ug);
end
