function S = pp_speeds(P)
%PP_SPEEDS  Contact speeds of PURSUIT-1 against a person, case by case.
%   Point-mass models of the aircraft at the firmware limits (calc), and the flight simulation's own traces and
%   results for the follow, drift and landing cases (sim, sim/deploy_sil/out). Every speed is the relative speed
%   at contact in m/s; nom is the central value, hi the upper bound of the case.

g = P.g; m = P.m;
q = @(CdA) 0.5 * P.rho * CdA;                       % N per (m/s)^2

% ------------------------------------------------------------------ highest speed under the 12 deg limit
th = deg2rad(P.pitch_follow_deg);
Fh = m * g * tan(th);                               % horizontal force with the height held
S.term12.nom = vterm(Fh, P.c_lin, q(P.CdA_front));
S.term12.lo  = vterm(Fh, P.c_lin_hi, q(P.CdA_front_hi));
S.term12.hi  = vterm(Fh, P.c_lin_lo, q(P.CdA_front_lo));
S.term12.lin_only = [Fh / P.c_lin_hi, Fh / P.c_lin, Fh / P.c_lin_lo];   % the SIL plant's linear drag alone

% from rest at the follow standoff, the 12 deg command at the companion's slew, ANGLE response, height held
r = run_level(P, th, P.c_lin, q(P.CdA_front), P.standoff_m, 0);
S.fault12.nom = r.v; S.fault12.t = r.t;
r = run_level(P, th, P.c_lin_lo, q(P.CdA_front_lo), P.standoff_m, 0);
S.fault12.hi = r.v;
% the same with the person walking towards the aircraft: contact when the two have closed the 3 m
r = run_level(P, th, P.c_lin, q(P.CdA_front), P.standoff_m, P.v_walk);
S.fault12w.nom = r.v + P.v_walk; S.fault12w.t = r.t;
r = run_level(P, th, P.c_lin_lo, q(P.CdA_front_lo), P.standoff_m, P.v_walk);
S.fault12w.hi = r.v + P.v_walk;
% time history for the record (nominal drag, standing person)
S.fault12.trace = run_level(P, th, P.c_lin, q(P.CdA_front), 6.0, 0);

% ------------------------------------------------------------------ drift: an attitude trim error, no position hold
% (est) 1 to 2 deg of accelerometer trim error, height held, drag balancing the tilt
S.drift.trim_deg = [1 2];
S.drift.nom = vterm(m * g * tand(1), P.c_lin, q(P.CdA_front));
S.drift.hi = vterm(m * g * tand(2), P.c_lin, q(P.CdA_front));

% ------------------------------------------------------------------ flyaway at the firmware limits
% level: Betaflight's angle limit (pilot's full stick, or a command past the companion's clamp) with the height held
th25 = deg2rad(P.angle_limit_deg);
r = run_level(P, th25, P.c_lin, q(P.CdA_front), P.standoff_m, 0);
S.fly_level.nom = r.v; S.fly_level.t = r.t;
r = run_level(P, th25, P.c_lin_lo, q(P.CdA_front_lo), P.standoff_m, 0);
S.fly_level.hi = r.v;
S.fly_level.term = vterm(m * g * tan(th25), P.c_lin, q(P.CdA_front));
% climbing: full thrust at the limits, no height hold. Companion clamps: 12 deg and throttle 0.85 (motor output
% 0.85 x 0.70); Betaflight: 25 deg and output 0.70. Speed where the path crosses the head height of a standing
% adult, and where it meets the room ceiling.
u_c = P.thr_max_companion * P.out_limit;
u_b = P.out_limit;
Ta = @(u) 4 * P.thrust_a_g * u^2 * 1e-3 * g;                              % N, four motors, curve a
Tb = @(u) 4 * (P.thrust_b_lin * u + P.thrust_b_sq * u^2) * 1e-3 * g;      % N, curve b
S.fly_up_comp.TW = [Ta(u_c), Tb(u_c)] / (m * g);
S.fly_up_bf.TW   = [Ta(u_b), Tb(u_b)] / (m * g);
zh = P.head_z_m;
ca = run_fly(P, deg2rad(P.pitch_follow_deg), Ta(u_c), P.c_lin, q(P.CdA_front), zh);
cb = run_fly(P, deg2rad(P.pitch_follow_deg), Tb(u_c), P.c_lin, q(P.CdA_front), zh);
S.fly_up_comp.v = [ca.v, cb.v]; S.fly_up_comp.x = [ca.x, cb.x]; S.fly_up_comp.t = [ca.t, cb.t];
S.fly_up_comp.vx = [ca.vx, cb.vx]; S.fly_up_comp.vz = [ca.vz, cb.vz];
ba = run_fly(P, th25, Ta(u_b), P.c_lin, q(P.CdA_front), zh);
bb = run_fly(P, th25, Tb(u_b), P.c_lin, q(P.CdA_front), zh);
S.fly_up_bf.v = [ba.v, bb.v]; S.fly_up_bf.x = [ba.x, bb.x]; S.fly_up_bf.t = [ba.t, bb.t];
S.fly_up_bf.vx = [ba.vx, bb.vx]; S.fly_up_bf.vz = [ba.vz, bb.vz];
S.fly_up_bf.nom = ba.v; S.fly_up_bf.hi = bb.v;
ka = run_fly(P, th25, Ta(u_b), P.c_lin, q(P.CdA_front), P.room_ceiling_m);
kb = run_fly(P, th25, Tb(u_b), P.c_lin, q(P.CdA_front), P.room_ceiling_m);
S.fly_ceiling.v = [ka.v, kb.v]; S.fly_ceiling.x = [ka.x, kb.x]; S.fly_ceiling.t = [ka.t, kb.t];

% ------------------------------------------------------------------ motor stop (Betaflight DROP) from the ceiling
qp = q(P.CdA_plan);
fall = @(h) sqrt(m * g / qp) * sqrt(1 - exp(-2 * qp * h / m));
S.drop.nom = fall(P.ceiling_m);
S.drop.hi = sqrt(2 * g * P.ceiling_peak_m);          % from the take-off overshoot, no drag
S.drop.vac = sqrt(2 * g * P.ceiling_m);
S.drop.t = sqrt(2 * P.ceiling_m / g);

% ------------------------------------------------------------------ flight simulation results
silout = fullfile(pp_root(), 'sim', 'deploy_sil', 'out');
R = jsondecode(fileread(fullfile(silout, 'results.json')));
S.rangeloss.v1m = [R.s08_squared_100cm.touchdown_speed, R.s08_vendor_100cm.touchdown_speed];
S.rangeloss.v05m = [R.s08_squared_50cm.touchdown_speed, R.s08_vendor_50cm.touchdown_speed];
S.rangeloss.seedlow = [2.27, 2.44];                  % sim/deploy_sil/README.md, D-17 and D-18 (seed 0.10 low)
S.rangeloss.nom = max(S.rangeloss.v1m);
S.rangeloss.hi = max(S.rangeloss.seedlow);
S.linkloss.v = [R.s04_squared_100cm.touchdown_speed, R.s04_vendor_100cm.touchdown_speed];
SW = jsondecode(fileread(fullfile(silout, 'sweep_summary.json')));
S.linkloss.sweep_worst = SW.s04.worst_touchdown_speed.touchdown_speed;

% follow: largest closing rate on the person and largest aircraft speed in the walk with turns
files = {'s11_follow_noreverify_squared_gate3.csv', 's11_follow_noreverify_vendor_gate3.csv', ...
         's11_follow_asbuilt_squared_gate3.csv', 's11_follow_asbuilt_vendor_gate3.csv'};
clos = zeros(1, numel(files)); spd = clos; rmin = clos;
for k = 1:numel(files)
    T = readsil(fullfile(silout, files{k}), {'t', 'vxw', 'vyw', 'range_true'});
    ok = isfinite(T.range_true) & T.range_true > 0;
    t = T.t(ok); rt = movmean(T.range_true(ok), 0.5, 'SamplePoints', t);   % range is updated in steps
    dr = gradient(rt, t);
    clos(k) = max(-dr);
    spd(k) = max(hypot(T.vxw, T.vyw));
    rmin(k) = min(T.range_true(ok));
end
S.follow.closing = clos; S.follow.speed = spd; S.follow.rmin = rmin; S.follow.files = files;
S.follow.nom = max(clos(1:2));                       % as the follow loop flies today (no re-verification)
S.follow.hi = max(spd);                              % fastest the aircraft flew in any follow run

% drift: vision failsafe without flow (no position hold): largest horizontal speed from the hold to the floor
dv = zeros(1, 2); nm = {'vendor', 'squared'};
for k = 1:2
    T = readsil(fullfile(silout, ['s06_vision_failsafe_noflow_' nm{k} '_gate3.csv']), {'t', 'vxw', 'vyw'});
    th0 = R.(['s06_' nm{k} '_noflow']).t_hold;
    w = T.t >= th0 & T.t <= th0 + 8;
    dv(k) = max(hypot(T.vxw(w), T.vyw(w)));
end
S.drift.sil_v = dv;                                  % the SIL has no trim error: drift is millimetres
end

% ====================================================================== helpers
function v = vterm(F, c, q)
% speed at which linear plus quadratic drag balances F
v = (-c + sqrt(c^2 + 4 * q * F)) / (2 * q);
end

function out = run_level(P, thmax, c, q, D, vp)
% level flight from rest toward the person: command slewed to thmax, second-order ANGLE response,
% height held (thrust m g / cos th). Stops when the aircraft (x) and a person walking at vp have closed D.
m = P.m; g = P.g; wn = P.wn_angle; z = P.zeta_angle; sl = deg2rad(P.slew_dps);
f = @(t, s) [s(2); g * tan(s(3)) - (c * s(2) + q * s(2) * abs(s(2))) / m; s(4); ...
             wn^2 * (min(thmax, sl * t) - s(3)) - 2 * z * wn * s(4)];
opt = odeset('Events', @(t, s) ev(t, s, D, vp), 'RelTol', 1e-8, 'AbsTol', 1e-10, 'MaxStep', 0.01);
[t, s] = ode45(f, [0 30], [0; 0; 0; 0], opt);
out.t = t(end); out.v = s(end, 2); out.x = s(end, 1);
out.tt = t; out.vv = s(:, 2); out.xx = s(:, 1); out.th = rad2deg(s(:, 3));
    function [val, term, dir] = ev(t, s, D, vp)
        val = s(1) + vp * t - D; term = 1; dir = 1;
    end
end

function out = run_fly(P, th, Tmax, c, q, zt)
% flyaway: tilt th held from a hover at the ceiling, thrust rising to Tmax through the thrust lag, no height hold.
% Stops when the aircraft climbs through the height zt.
m = P.m; g = P.g; wn = P.wn_angle; z = P.zeta_angle; sl = deg2rad(P.slew_dps); tau = P.tau_thrust;
f = @(t, s) fly(t, s);
opt = odeset('Events', @(t, s) evz(t, s, zt), 'RelTol', 1e-8, 'AbsTol', 1e-10, 'MaxStep', 0.005);
[t, s] = ode45(f, [0 10], [0; P.ceiling_m; 0; 0; 0; 0; m * g], opt);
out.t = t(end); out.x = s(end, 1); out.z = s(end, 2);
out.vx = s(end, 3); out.vz = s(end, 4); out.v = hypot(s(end, 3), s(end, 4));
    function ds = fly(t, s)
        vx = s(3); vz = s(4); sp = hypot(vx, vz); T = s(7);
        ds = [vx; vz; (T * sin(s(5)) - c * vx - q * sp * vx) / m; (T * cos(s(5)) - m * g - c * vz - q * sp * vz) / m; ...
              s(6); wn^2 * (min(th, sl * t) - s(5)) - 2 * z * wn * s(6); (Tmax - T) / tau];
    end
    function [val, term, dir] = evz(~, s, zt)
        val = s(2) - zt; term = 1; dir = 1;
    end
end

function T = readsil(file, cols)
% selected numeric columns of a flight-simulation trace ("nan" read as NaN)
o = detectImportOptions(file);
o.SelectedVariableNames = cols;
o = setvartype(o, cols, 'double');
T = readtable(file, o);
end
