function R = pursuit_params(varargin)
%PURSUIT_PARAMS  One run's plant, sensor and timing numbers for the Simulink SIL (pursuit_sil.slx).
%   R = pursuit_params()                      the final build (Quatrefoil r3, two GNB packs), the 'go' thrust curve
%   R = pursuit_params('build','frameB')      the 22 Nov build (frame B v3.4, one P30B), kept for the A/B record
%   R = pursuit_params('curve','b','m',0.12)  name-value overrides of any field below ('build' is read first)
%   With no 'build' argument the environment variable PURSUIT_BUILD picks it (a whole scenario set on frame B numbers
%   through lib/sil_cases.m); unset, the final build.
%
% Tags as in docs/record/notes: (spec) set in code, a CLI file or a data sheet; (calc) arithmetic from stated inputs;
% (est) an estimate; (CFD) an OpenFOAM result. Sources:
%   QF   cad/concepts2/quatrefoil_r3/build: r3_layout.py (packaging table, mm, x forward, y left, z up from the frame's
%        underside), r3_cg.py with body_mass.json (mass and CG), the r3 STL solids (extents, inertia: lib/qf_mass_props.m)
%   R4   cad/concepts2/quatrefoil_r4/build/r4_pololu.py (Pololu 3417 in the nose, turned 90 deg)
%   CFD  docs/record/notes/cfd.md section 6 (hover of the assembled Quatrefoil; that section is marked superseded on
%        29 Nov and is the number of record until the rotorDisk study replaces it)
%   CAR  sim/electrical/carrier/net/carrier_path.inc (carrier rev A power path, release_20261123d)
%   CAD  cad/frame_b/out/mass_table.json, params.json, checks_tof.json (frame B, the 'frameB' build only)
%   BF   docs/deploy/betaflight_matrix1s.txt (2026.6.2 CLI), pid.c / pid_init.c as read by the review (FC-07)
%   FW   firmware/src/companion (companion.h, tof.h, estimator.h, shield.h, main_companion.cpp)
%   CELL sim/thermal/p30b_curves.csv (digitised Molicel P30B data sheet discharge curves)
%   REV  docs/review/REVIEW_2026-11-21.md items PROP-03, FC-02, FC-07; docs/review/DECISIONS_2026-11-22.md
%   SIL  the plant numbers of the retired Python SIL (sim/deploy_sil/old), kept where nothing better exists
build = getenv('PURSUIT_BUILD');
if isempty(build), build = 'final'; end
k = find(strcmp(varargin(1:2:end), 'build'), 1);
if ~isempty(k)
    build = varargin{2 * k};
    varargin(2 * k - 1:2 * k) = [];
end
d = defaults(build);
if mod(numel(varargin), 2), error('pursuit_params: name-value pairs'); end
for k = 1:2:numel(varargin)
    if ~isfield(d, varargin{k}), error('pursuit_params: unknown field %s', varargin{k}); end
    d.(varargin{k}) = varargin{k + 1};
end
R = derive(d);
end

function d = defaults(build)
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
d.root = root;
d.build = build;
d.Ts = 0.001;                 % s, base step of the model

% ---------------------------------------------------------------- airframe
switch build
    case 'final'
        d.m_cad = 0.12827;    % kg, all-up (est; QF r3_cg.py with body_mass.json: 128.27 g)
        d.cg_mm = [0.65 0.68 11.42];  % mm from the rotor centre, x forward, y left, z up from the underside (calc, QF)
        % inertia about the CG, body axes x forward, y right, z down (calc, lib/qf_mass_props.m: bought parts as point
        % masses at their r3_cg.py positions, the six printed parts integrated over their STL at their CAD mass). The
        % packs' own box inertia, left out, would add 0.7e-6, 15.6e-6, 15.6e-6 (calc)
        d.J = [ 7.58e-5  1.9e-6  -3.9e-6
                1.9e-6   1.571e-4  2.7e-6
               -3.9e-6   2.7e-6   2.222e-4];
        d.rotor_xy = 0.04031; % m, each rotor axis at (+/-40.31, +/-40.31) mm (spec, QF MOTORS: 114 / 2 / sqrt 2)
        d.rotor_z = 0.0116;   % m, disk plane above the underside (spec, QF ZPROP)
        d.wb_m = 0.114;       % m, motor to motor across the diagonal (spec, QF)
        d.guard_r = 0.0290;   % m, guard outer radius from the motor axis: frame STL y extent 69.30 - 40.31 mm (calc)
        d.ext_front = 0.07556;   % m, nose ahead of the CG: frame STL x max 76.21 - 0.65 mm (calc)
        d.ext_rear = 0.08580;    % m, tail behind the CG: frame STL x min -85.15 - 0.65 mm (calc)
        % front VL53L5CX on the Pololu 3417 in the nose (R4): board back face x 71.25, 1.02 mm board, 1.5 mm package
        % (spec, Pololu 0J1873, ST data sheet); centre y -10.2 (right), z 8.4 mm. Relative to the CG, z above the feet
        d.front_x = 0.07312;  % m, 71.25 + 1.02 + 1.5 - 0.65 mm (calc)
        d.front_y = 0.01088;  % m, right of the CG: 10.2 + 0.68 mm (calc)
        d.front_z = 0.0144;   % m, above the feet plane: 8.4 + 6.0 mm soles (calc)
        d.rear_x = -0.0839;   % m, a rear VL53L1X at the tail wall (est; not in the order, no mount, no pad on rev A)
        d.rear_z = 0.0180;    % m, above the feet plane (est)
        d.sole_t = 0.0060;    % m, foam soles (est: r3_cg.py places them at z -3.0 mm; BUILD.md asks for 5 mm or more)
        d.lens_h = 0.00085 + d.sole_t;   % m, 3901-L0X lens above the floor at rest: 0.85 mm above the underside (spec,
                              %   QF FLOW z0) + soles (calc); the firmware's LANDED_LENS_M still reads 3.4 mm
        % 3901-L0X lens from the CG, body axes (calc, QF FLOW lens x 35.0 on the centreline, z 0.85): the lens is
        % 34.35 mm ahead, 0.68 mm right and 10.57 mm below the CG. estimator.h states 35.0 mm ahead of and 2.0 mm right
        % of the gyro (the Matrix 2.0 mm left of the centre); the rigid body turns about its CG, so the CG is used here
        d.flow_arm = [0.03435; 0.00068; 0.01057];
        d.cam_x = 0.06465;    % m, GC4653 optical centre ahead of the CG: camera at x 65.3 mm (est, QF r3_cg.py) (calc)
        d.cam_y = -0.00632;   % m, right of the CG (the camera is 7.0 mm left of the centreline) (calc)
        d.cam_h_above = 0.01075;  % m, camera above the 3901-L0X lens: 11.6 - 0.85 mm (calc, QF ZCAM, FLOW z0)
        d.contact_k = 21200;  % N/m, soles on the floor (est: frame B's four 5.3 N/mm soles; the r3 soles are not drawn)
        % hover: disk thrust per rotor at 128.27 g (calc from CFD); the rest of the weight is airframe lift
        d.T_disk_hover = 0.298;   % N per rotor (calc, CFD). sim/aero_campaign/rotor_model/RESULTS.md (12:31, 29 Nov) has no
                          %   hover value yet: its summary and Gemfan sections are placeholders and it takes 0.298 N as target
        d.cell = 'gnb2';
        d.cap_mAh = 1850;     % mAh between 4.20 V and the 3.0 V knee: two GNB 1050 mAh LiHV packs (spec) charged to
                              %   4.20 V on the TP4056 instead of 4.35 V, taken as 88 % of rated (est)
        d.r_cell = 0.0050;    % ohm, the two packs in parallel: 6 + 4 mOhm each (est, CAR, not published)
        d.r_path = 0.0085;    % ohm, per branch 4.7 lead + 3.2 A30 + 1.36 fuse + 2.8 copper = 12.06 mOhm, two branches
                              %   in parallel, + 2.45 mOhm shared link to the Matrix (calc, CAR)
        d.P_hover_W = 24.4 * (128.27 / 110.2)^1.5 * 0.95;   % W, motors at hover: the record's power model at 128.27 g
                              %   (calc, cells.md); the Quatrefoil hover power equals frame B's within -1.3 to +3.4 % (CFD)
    case 'frameB'
        m = jsondecode(fileread(fullfile(root, 'cad', 'frame_b', 'out', 'mass_table.json')));
        d.m_cad = m.total_g_est_ / 1000;     % kg, all-up as ordered 22 Nov (est; CAD mass table)
        d.cg_mm = [0 0 0];
        d.J = diag([6.5e-5 5.5e-5 9.0e-5]);  % kg m^2 (est: four motors at 40.3 mm, the cell, the boards)
        d.rotor_xy = 0.04031; d.rotor_z = 0.0116;
        d.wb_m = 0.114;       % m (spec, CAD wb)
        d.guard_r = 0.0283;   % m, 26.25 throat + 2.05 lip (calc, CAD)
        d.ext_front = d.wb_m / 2 / sqrt(2) + d.guard_r;   % m, the 22 Nov metric: the guard's reach
        d.ext_rear = d.ext_front;
        d.front_x = 0.0371;   % m, front sensor apex ahead of the frame centre (CAD checks_tof.json)
        d.front_y = 0;
        d.front_z = 0.0085 + 0.014;   % m, 8.5 mm above the frame origin + 14 mm feet and soles (CAD)
        d.rear_x = -0.05046;  % m, rear sensor apex (CAD, optional part)
        d.rear_z = 0.0090 + 0.014;
        d.sole_t = 0.006;
        d.lens_h = 0.0094;    % m, 3901-L0X lens above the floor at rest, with the 6 mm foam soles (calc, CAD)
        d.flow_arm = [0; 0; 0];   % the 22 Nov model put the lens at the rotation centre
        d.cam_x = 0; d.cam_y = 0;
        d.cam_h_above = 0.0211;   % m, pivot 16.5 mm + 14 mm feet and soles - 9.4 mm (calc, CAD)
        d.contact_k = 21200;  % N/m, four feet on foam: 5.3 N/mm each (calc, CAD params foot soles)
        d.T_disk_hover = NaN; % the weight carried by the disks alone (no airframe lift in the 22 Nov model)
        d.cell = 'p30b';
        d.cap_mAh = 3000;     % mAh (spec, P30B typical)
        d.r_cell = NaN;       % from the P30B curves
        d.r_path = 0.0125;    % ohm, leads, XT30, board and the 30 A blade fuse: 10 + 2.5 mOhm (est, FMEA F-47, cells.md)
        d.P_hover_W = NaN;    % from eta_gw below
    otherwise
        error('pursuit_params: unknown build %s', build);
end
d.m = d.m_cad;                % kg, this run
d.drag = 0.08;                % N per m/s, linear, all axes (est; SIL; swept 0.05 to 0.15)
d.contact_z = 0.3;            % damping ratio of that contact (est)
d.contact_mu = 0.5;           % floor friction (est)
d.flow_arm_on = 1;            % 1: the lens lever arm in the flow geometry (truth); 0: lens at the CG (a trial)

% ------------------------------------------------------------- propulsion
d.n_mot = 4;
d.curve = 'go';               % thrust curve: 'go', 'dc', 'a', 'b' (see thrust_table)
d.v_ref = 3.70;               % V at which the thrust tables hold (SIL; vendor table)
d.out_lim = 0.70;             % Betaflight motor_output_limit (spec, BF, provisional until the limit-current step)
d.i_lim_motor = 6.0;          % A per motor (spec, BF comments, carrier bringup.md section 10): checked, not enforced
d.i_lim_total = 24.0;         % A total (spec, same; the 28 A mode is gone)
d.sag_on = 1;                 % vbat_sag_compensation = 100 (spec, BF; review FC-02)
d.sag_full = 4.20;            % V, Betaflight vbat_max for the compensation (spec, BF: 4.30 max, 4.20 used by the review)
d.sag_warn = 3.30;            % V, vbat_warning_cell_voltage (spec, BF; companion vbat_cap_v 3.30, vbat_land_v 3.15)
d.tauT = 0.040;               % s, first-order thrust lag (est, SIL; swept 0.030 to 0.060)
d.eta_gw = 4.35;              % g/W at the hover point, frameB only: 24.4 W x (m/110.2 g)^1.5 x 0.95 over four
                              %   motors at 131.7 g (calc, cells.md)
d.P_av = 3.3;                 % W, avionics from the cell: MaixCAM, XIAO, flow, front ToF, 4IN1 (est, FRONTIER section 4
                              %   less the video transmitter and the rear sensor; band 3.2 to 4.2 W)

% ----------------------------------------------------- Betaflight attitude
d.ang_lim = 25;               % deg at full stick, angle_limit (spec, BF, FW)
d.yaw_full = 200;             % deg/s at full stick (spec, FW, BF)
d.level_gain = 5.0;           % deg/s per deg, angle_p_gain 50 / 10 (spec, pid_init.c as read by the review FC-07)
d.level_ff = 0.5;             % angle_feedforward 50 / 100 (spec, same)
d.level_ff_hz = 2.0;          % Hz, PT3 on the feed-forward: 1000 / (2 pi x 80 ms) (spec, same)
d.level_pt3_hz = 50;          % Hz, attitude output PT3 (spec, same)
d.tauR = 0.030;               % s, closed rate loop as a first-order lag (est, FC-07: 20 to 40 ms)
d.tauY = 0.050;               % s, yaw rate lag (est, SIL)
d.trim_roll = 0.0;            % deg, Betaflight level error: true attitude = estimate + trim (0 unless a scenario sets it)
d.trim_pitch = 0.0;

% ------------------------------------------------------------------- cell
d.q0_mAh = 0;                 % mAh already drawn when the run starts
d.tau_vbat = 0.48;            % s, Betaflight's battery voltage filter before MSP_ANALOG (0.33 Hz) (spec, SIL)

% -------------------------------------------------------------- 3901-L0X
d.range_min = 0.08;           % m, no reading below (spec, VL53L0X on the 3901-L0X)
d.range_max = 2.0;            % m
d.range_sigma = 0.03;         % m per frame (est, SIL)
d.flow_scale = 0.00070;       % rad per count (sensor truth; the stored calibration equals it) (est, SIL)
d.flow_noise = 0.7;           % counts per frame (est, SIL)
d.flow_q = 120;               % quality (est, SIL)

% ------------------------------------------------------------------ IMU
d.acc_lsb = 2048;             % counts per g as Betaflight reports them (spec)
d.acc_vib = 2.5;              % m/s^2 per 50 Hz sample with the motors running (est, SIL)
d.acc_rest = 0.03;            % m/s^2 with the motors stopped (est, SIL)

% --------------------------------------------------------------- range ToF
d.front_fitted = 1;           % the VL53L5CX (spec, order)
d.rear_fitted = 0;            % the VL53L1X (optional, not in the order)
d.tof_sigma_rel = 0.012;      % of distance, one sigma per zone (est: 3 to 4 cm at 3 m, FRONTIER 2.4)
d.tof_sigma_abs = 0.005;      % m (est)
d.refl_person = 0.17;         % reflectance of dark clothing (spec condition of ST's guaranteed range)
d.refl_wall = 0.60;           % painted wall (est)
d.refl_floor = 0.30;          % floor (est)
d.range_17_dark = 2.60;       % m, zone range to a 17 % target in the dark: above ST's 1.8 to 1.9 m minimum (est)
d.ambient = 6;                % kcps/SPAD, normal indoor light (est; the firmware's anchors are 2 dark, 40 at 5 klx)
d.person_r = 0.22;            % m, half width of the person (est, SIL)
d.walls = [-Inf Inf -Inf Inf];   % world x min, x max, y min, y max of a room (m); Inf: none

% ----------------------------------------------------------------- vision
d.fps_ms = 33;                % ms per camera frame: 30 fps on the model's 1 ms grid (spec, rounded)
d.lat_total = 0.0575;         % s, exposure to motor command, 45 to 70 ms (est, FRONTIER section 1)
d.T_tail = 0.014;             % s, after the MaixCAM sends: UART 1 ms + the companion's wait for its pass, 10 ms mean,
                              %   + MSP 3 ms (calc)
d.T_py = 0.016;               % s, of the time on the board, spent in the Python stage after it reads the frame (est)
d.box_sigma_px = 1.5;         % px of noise on each box edge at 180 x 320 (est: 3 px at the old 640 x 480)
d.gait = 0.02;                % relative ripple of the box height while walking (est, SIL)
d.follow_on = 1;              % 1: the real onboard app runs the follow law; 0: scripted setpoints only

% -------------------------------------------------------------- companion
d.seed_mode = 'gate3';        % hover_seed: 'gate3' (the true hover throttle to 0.01), or a number
d.seed_error = 0.0;           % added to the gate-3 seed
d.max_throttle = 0;           % 0: as compiled (0.85); > 0 overrides (trial runs only)
d.pass_phase_ms = 0;
d.msp_first_ms = 3;           % request written to first command handled (est, SIL)
d.msp_next_ms = 2;            % one command per serial-task run (serial_update_rate_hz 500) (spec, BF)
d.msp_jitter_ms = 1;          % (est, SIL)
d.box_errors = 0;
d.pid_profile = 0;
d.acc_uncal = 0;
d.seed = 1;                    % noise and jitter seed; the environment variable PURSUIT_SEED sets it for a whole set
if ~isempty(getenv('PURSUIT_SEED')), d.seed = str2double(getenv('PURSUIT_SEED')); end
end

function R = derive(d)
R = d;
g = 9.80665;
R.g = g;
R.Jxx = R.J(1, 1); R.Jyy = R.J(2, 2); R.Jzz = R.J(3, 3);
R.flow_arm_used = R.flow_arm(:) * R.flow_arm_on;
R.hover_g = R.m * 1000 / R.n_mot;                    % grams of weight per motor at hover
% airframe lift: the disks carry the weight less what the body adds, taken in proportion to disk thrust (calc, CFD:
% 72.1 mN is 5.6 % of disk thrust at 0.32 N per disk, 5.5 % at the 0.298 N hover point; the hover point is used)
if isfinite(R.T_disk_hover)
    R.k_lift = (R.m_cad * g) / (R.n_mot * R.T_disk_hover);
else
    R.k_lift = 1.0;
end
R.Th_disk_g = R.m_cad * 1000 / R.n_mot / R.k_lift;   % grams of disk thrust per motor at hover at the CAD mass
% thrust table: grams of disk thrust per motor against motor output u at v_ref
[R.thr_u, R.thr_g] = thrust_table(R);
% cell tables
T = readmatrix(fullfile(d.root, 'sim', 'thermal', 'p30b_curves.csv'));
Q = T(:, 1); v06 = T(:, 2); v3 = T(:, 4); v10 = T(:, 5);
ocv = v06 + 0.015;                                   % 0.6 A curve + 15 mV (cells.md, sim/thermal/README.md)
switch R.cell
    case 'p30b'
        v7 = v3 + (7 - 3) / 7 * (v10 - v3);
        res = (ocv - v7) / 7;                        % ohm, at 7 A
        R.q_bp = [0; Q(:)];
        R.ocv_tab = [4.20; ocv(:)];
        R.res_tab = [res(1); res(:)];
    case 'gnb2'
        % No published discharge curve for the GNB 1050 mAh LiHV: the P30B open-circuit shape from 4.20 V, its charge
        % axis scaled to cap_mAh (2700 mAh of the table = cap_mAh), the packs' resistance flat (est)
        R.q_bp = [0; Q(:)] * R.cap_mAh / max(Q);
        R.ocv_tab = [4.20; ocv(:)];
        R.res_tab = R.r_cell * ones(numel(Q) + 1, 1);
    otherwise
        error('pursuit_params: unknown cell %s', R.cell);
end
% power per motor against disk thrust: P = P_h (T / T_h)^1.5 through the hover point (momentum scaling) (calc)
Th = R.Th_disk_g;
if isfinite(R.P_hover_W)
    Ph = R.P_hover_W / R.n_mot;
else
    Ph = Th / R.eta_gw;
end
R.pw_g = [0 5 10 15 20 25 30 35 40 50 60 75 90 110];
R.pw_w = Ph * (R.pw_g / Th).^1.5;
R.v0 = interp1(R.q_bp, R.ocv_tab, R.q0_mAh);         % V, the reading at power-up
% hover throttle and seed
[R.v_hover, R.thr_hover] = hover_point(R);
if ischar(R.seed_mode) && strcmp(R.seed_mode, 'gate3')
    seed = round(R.thr_hover * 100) / 100 + R.seed_error;
else
    seed = R.seed_mode;
end
R.hover_seed = seed;
% contact
R.contact_c = 2 * R.contact_z * sqrt(R.contact_k * R.m);
% vision timing: exposure -> frame read in Python -> command sent
R.L_board = max(R.lat_total - R.T_tail, 0.012);      % exposure to the command leaving the board (calc)
R.T_cam = max(R.L_board - R.T_py, 0.002);            % exposure to the frame read (camera pipeline) (calc)
R.T_cam_steps = round(R.T_cam / R.Ts);
R.cfg = make_cfg(R);
end

function [u, tg] = thrust_table(R)
u = (0:0.02:1)';
switch R.curve
    case 'a'                     % 107 u^2, the SIL's pessimistic curve (est)
        tg = 107 * u.^2;
    case 'b'                     % 93 u + 14 u^2, through the vendor points; review PROP-03: not physical at 50 % duty
        tg = 93 * u + 14 * u.^2;
    case 'dc'                    % the DC-motor fit of PROP-03: 107 g at full output, 50 g at about 66 % duty
        tg = 107 * u.^1.83;
    case 'go'                    % the 'dc' shape scaled so that the motor test's GO limit is just met at the CAD mass:
                                 % hover at 0.85 of the limited range at 3.15 V on the stand (no sag compensation there)
        Th = R.Th_disk_g;        % the disk thrust the hover needs (final build: 0.298 N, CFD)
        base = 107 * (R.out_lim * 0.85)^1.83 * (3.15 / R.v_ref)^2;
        tg = (Th / base) * 107 * u.^1.83;
    otherwise
        error('pursuit_params: unknown thrust curve %s', R.curve);
end
end

function [v, thr] = hover_point(R)
% Steady hover at a full cell: board voltage and the companion throttle whose thrust equals the weight (algebra).
Th = R.hover_g / R.k_lift;                           % disk thrust per motor at this run's mass
Ph = interp1(R.pw_g, R.pw_w, Th) * R.n_mot + R.P_av;
Rtot = R.res_tab(2) + R.r_path;
e = interp1(R.q_bp, R.ocv_tab, R.q0_mAh);
v = 0.5 * (e + sqrt(max(e^2 - 4 * Rtot * Ph, 0)));
scale = (v / R.v_ref)^2;
ug = interp1(R.thr_g * scale, R.thr_u, Th, 'linear', 1);    % motor output for that thrust at v
if R.sag_on
    att = 1 - (R.sag_full - R.sag_warn) / R.sag_full * min(max((v - R.sag_warn) / (R.sag_full - R.sag_warn), 0), 1);
else
    att = 1;
end
thr = ug / (R.out_lim * att);
end

function c = make_cfg(R)
c = zeros(24, 1);
c(1) = R.hover_seed;                 % FCSIL_CFG_HOVER_SEED
c(2) = 1;                            % FCSIL_CFG_SEED_MEASURED
c(3) = R.flow_scale;                 % FCSIL_CFG_FLOW_SX
c(4) = R.flow_scale;
c(5) = 0;                            % FCSIL_CFG_LAND_HEIGHT: as compiled
c(6) = R.max_throttle;               % FCSIL_CFG_MAX_THROTTLE
c(7) = R.pass_phase_ms;
c(8) = R.msp_first_ms;
c(9) = R.msp_next_ms;
c(10) = R.msp_jitter_ms;
c(11) = R.seed;
c(12) = R.box_errors;
c(13) = R.pid_profile;
c(14) = 0;                           % FCSIL_CFG_LAPTOP_BENCH: the onboard build
c(15) = R.acc_lsb;
c(16) = 0;                           % landed lens: the firmware's constant
c(17) = 0;                           % bench mask: none
end
