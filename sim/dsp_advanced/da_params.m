function P = da_params()
%DA_PARAMS  Plant, controller and sensor numbers for the gyro filter study, each with its source.
%   Thrust table, cell and level loop: sim/simulink/pursuit_params.m. Inertia, thrust curves a and b, hover throttle
%   and frame modes: sim/dyn_toolbox/out (study1.mat, fe_modes.mat). PID gains: Betaflight 2026.6.2 flight/pid.h,
%   because docs/deploy/betaflight_matrix1s.txt sets no PID values and the Simulink model closes the rate loop as a lag.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
P.root = root;
addpath(fullfile(root, 'sim', 'simulink'));
R = pursuit_params();
rmpath(fullfile(root, 'sim', 'simulink'));
P.source_plant = 'sim/simulink/pursuit_params.m; sim/dyn_toolbox/out/study1.mat';
P.source_gains = 'Betaflight 2026.6.2 src/main/flight/pid.h (CLI file sets none)';
St = load(fullfile(root, 'sim', 'dyn_toolbox', 'out', 'study1.mat'));
op = find_op(St);
P.m = R.m;
P.Jxx = op.I_kg_m2(1, 1); P.Jyy = op.I_kg_m2(2, 2);   % CAD mass table (calc)
P.Jxx_simulink = R.Jxx; P.Jyy_simulink = R.Jyy;       % pursuit_params estimate, kept for the record
P.arm = op.arm_m;                          % m, motor axis to roll or pitch axis (spec)
P.tauT = R.tauT;                           % s, thrust lag (est), swept 0.030 to 0.060 in pursuit_params
P.tauT_set = [0.010 0.020 0.030 0.040 0.060];   % motor lag is the main unknown (est)
P.level_gain = R.level_gain;               % deg/s per deg
P.level_pt3_hz = R.level_pt3_hz;

% motor output scaling, flight/mixer.c and drivers/dshot.c
idle = 0.055;                              % motor_idle 550 in the CLI file (spec)
lim = R.out_lim;
v = R.v_hover;
good = 1 - min(max((R.sag_full - v) / (R.sag_full - R.sag_warn), 0), 1);
att = (R.sag_full - R.sag_warn) / R.sag_full * good;        % vbat_sag_compensation 100
hi = lim - att * (lim - idle);
P.u_range = hi - idle;                     % motor output fraction per unit of mixer output (calc)
scale = (v / R.v_ref)^2;
Tg = R.thr_g(:) * scale;  U = R.thr_u(:);
ug = interp1(Tg, U, R.hover_g);            % motor output at hover
du = 0.005;
dTg = (interp1(U, Tg, ug + du) - interp1(U, Tg, ug - du)) / (2 * du);
P.dTdu = dTg / 1000 * 9.80665;             % N per unit motor output at hover (calc)
P.u_hover = ug;
thr_go = (ug - idle) / P.u_range;          % Betaflight throttle at hover, 'go' curve with sag compensation (calc)
P.ops.a = struct('throttle', op.thr_hover_a, 'act', op.du_dmix * op.dTdu_N_a);
P.ops.b = struct('throttle', op.thr_hover_b, 'act', op.du_dmix * op.dTdu_N_b);
P.ops.go = struct('throttle', thr_go, 'act', P.dTdu * P.u_range);
P.curves = {'a', 'b', 'go'};
P.du_pct = op.du_dmix * 100;               % percent of motor output per unit of mixer output
P.throttle = P.ops.a.throttle;             % nominal hover, 0.775
P.v_hover = v;

% PID, flight/pid.h and pid_init.c
P.PTERM = 0.032029; P.ITERM = 0.244381; P.DTERM = 0.000529;
P.pid_roll  = [45 80 30];  P.dmax_roll  = 40;
P.pid_pitch = [47 84 34];  P.dmax_pitch = 46;
P.tpa_rate = 65; P.tpa_bp = 1350;          % TPA_MODE_D, flight/pid.c
tb = (P.tpa_bp - 1000) / 1000;
P.tpa = @(T) 1 - (P.tpa_rate / 100) / (1 - tb) * max(T - tb, 0);

% sensors
P.chips = {'ICM42688P', 'BMI270'};
P.chip.ICM42688P = struct('fs', 8000, 'nd', 0.0028, 'hw_fc', 258, 'hw_delay', 0.2e-3, ...
    'nd_src', 'DS-000347 rev 1.2, Table 1, Rate Noise Spectral Density');
P.chip.BMI270 = struct('fs', 3200, 'nd', 0.007, 'hw_fc', 187.5, 'hw_delay', 0, ...
    'nd_src', 'BST-BMI270-DS000-04 rev 1.2, Table 3, Output Noise, performance mode');
P.t_esc = 16 / 300e3;                      % s, DShot300 frame (calc)

% frame modes
S = load(fullfile(root, 'sim', 'dyn_toolbox', 'out', 'fe_modes.mat'));
P.modes = S.M;
P.zeta = 0.02;                             % modal damping of printed PLA (est)
for c = {'free', 'bond', 'slip'}
    M = P.modes.(c{1});
    for ax = {'roll', 'pitch'}
        if strcmp(ax{1}, 'roll'), rc = 4; sg = [1 1 -1 -1]'; else, rc = 5; sg = [-1 1 1 -1]'; end
        z = squeeze(M.seat(:, 3, :));
        r = M.board(rc, :)' .* (sg' * z)';
        k = (7:numel(M.f_hz))';
        k = k(M.f_hz(k) < 2500 & abs(r(k)) > 1e-3 * max(abs(r(7:end))));
        P.modal.(c{1}).(ax{1}) = struct('w', 2 * pi * M.f_hz(k)', 'r', r(k)');
    end
end
end

function op = find_op(St)
% study1.mat stores the operating point as R.op
if isfield(St, 'R'), op = St.R.op; else, op = St.op; end
end
