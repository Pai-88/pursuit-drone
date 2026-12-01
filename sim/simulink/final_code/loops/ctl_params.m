function P = ctl_params(curve, d)
%CTL_PARAMS  Numbers of the height and bearing loop models on the final build, in the fields of old/pursuit_params.m.
%   Plant: sim/simulink/pursuit_params.m (final build) through mc/mc_params.m (d: an mc_draw struct; d.k = 0 nominal).
%   Companion: firmware/src/alt_hold.cpp, companion.h/.cpp (min 0.15, max 0.85), estimator.h. Vision: vision/pursuit/
%   config.py with vision/configs/maixcam_device.yaml. Tags as in docs/record/notes.
if nargin < 1, curve = 'go'; end
if nargin < 2, d = mc_draw(0); end
R = mc_params(curve, d);
P.R = R; P.curve = curve; P.g = 9.80665;
P.Ts = 0.020; P.Tr = 0.033; P.Tr_off = 0.007; P.T_msp = 0.003; P.T_imu = 0.015; P.T_bf = 0.001;   % as old (spec, est)
P.m = R.m; P.drag = R.drag; P.c = R.drag / R.m; P.tau_T = R.tauT; P.v_ref = R.v_ref; P.n_mot = R.n_mot;
P.k_lift = R.k_lift; P.v_hover = R.v_hover; P.vscale = (R.v_hover / R.v_ref)^2; P.thr_hover = R.thr_hover;
att = 1 - (R.sag_full - R.sag_warn) / R.sag_full * min(max((R.v_hover - R.sag_warn) / (R.sag_full - R.sag_warn), 0), 1);
P.out_lim = R.out_lim * att;                          % motor output per unit throttle at the hover cell voltage
P.F_hover = P.m * P.g;
thr = @(x) R.n_mot * interp1(R.thr_u, R.thr_g, P.out_lim * x, 'pchip') * P.vscale * R.k_lift * P.g / 1000;
P.K_u = (thr(P.thr_hover + 0.01) - thr(P.thr_hover - 0.01)) / 0.02;      % N per unit throttle, cell voltage held
% with the cell's own sag at constant attenuation (the MSP voltage filter is 0.48 s): dT/T (1 + 3 a) = p du/u
pw = interp1(R.pw_g, R.pw_w, R.hover_g / R.k_lift) * 4; Rt = R.res_tab(2) + R.r_path; V = R.v_hover;
a = Rt * 1.5 * pw / V^2 / (1 - Rt * (pw + R.P_av) / V^2); P.K_u_sag = P.K_u / (1 + 2 * a);
u0 = P.out_lim * P.thr_hover;
g0 = interp1(R.thr_u, R.thr_g, u0); p = P.K_u * P.thr_hover / thr(P.thr_hover);
P.thrust_pow = p; P.thrust_expr = sprintf('%.8g*u^%.6g', g0 / u0^p, p);    % the curve through the hover point (go: exact)
P.wn = 20; P.zeta = 0.8; P.ang_lim = R.ang_lim; P.yaw_full = R.yaw_full; P.tau_yaw = R.tauY;
P.range_sigma = R.range_sigma; P.range_delay = 0; P.acc_sigma = R.acc_vib; P.flow_period = 0.015;
P.alt = struct('kp', 0.35, 'ki', 0.08, 'kd', 0.22, 'i_lim', 0.20, 'max_climb', 0.6, 'learn_hz', 0.05, 'learn_err', 0.12, ...
    'learn_vz', 0.15, 'climb_a', 0.25, 'thr_min', 0.15, 'thr_max', 0.85, 'seed', R.hover_seed, 'ceiling', 1.0);   % (spec)
P.kf = struct('accel_sigma', 2.5, 'range_sigma', 0.03, 'gate', 9.0);        % (spec, estimator.h)
% vision app: 30 fps, exposure to send L_board; UART 1 ms (T_tail less the companion wait 10 ms and MSP 3 ms, calc)
P.fol = struct('T_result', R.fps_ms / 1000, 'lat_sil', R.L_board, 'T_wifi', R.T_tail - P.Ts / 2 - P.T_msp);
P.yaw = struct('kp', 2.6, 'kd', 0.25, 'max', 46, 'deadband', 1.5, 'slew', 110, 'fc_resp', 0.10, 'one_way', 0.002, ...
    'T_tel', 0.031, 'kf_acc', 45, 'kf_std', 6 / (1499 / 8) * 180 / pi);      % one_way, T_tel replaced by yaw_probe.csv
P.person = struct('speed', 1.2, 'accel', 1.5);
end
