function P = tb_params()
%TB_PARAMS  Every input of the target-tracking study, with its source and tag.
%   Tags as in docs/record/notes: (spec) published or set in code, (calc) arithmetic on stated inputs,
%   (est) an estimate. Source keys:
%     VC  vision/pursuit/config.py (ControlConfig, TrackerConfig, LockConfig)
%     KF  vision/pursuit/target_kf.py
%     RF  vision/pursuit/rangefuse.py (TofConfig)
%     CT  vision/pursuit/control.py (FollowController)
%     BT  vision/pursuit/bytetrack.py
%     ID  vision/pursuit/identity.py (IdentityConfig), lock.py
%     MC  vision/configs/maixcam_device.yaml, gc4653_portrait.yaml, vision/maixcam/camera.py
%     TF  firmware/src/companion/tof.h
%     DS  ST DS13754 Rev 2: Table 17 (4x4 at 30 Hz, range), Table 19 (accuracy), section 5.2.1 (conditions)
%     UM  ST UM2884 Rev 2: 4.8 sharpener, 4.9 target order, 4.10 targets per zone, Table 4 status
%     SL  sim/simulink/pursuit_params.m
%     DE  docs/review/DECISIONS_2026-11-22.md

% ------------------------------------------------------------------- time
P.fps   = 30;                   % Hz, detector input and ToF frames (spec; MC, TF)
P.dt    = 1 / P.fps;
P.T     = 60;                   % s, the MIS-01 window (spec; DE section 2 item 2)
P.N     = round(P.T * P.fps);   % frames
P.nsub  = 8;                    % plant steps per frame, 1/240 s
P.latencies = [0.045 0.070 0.100];   % s, exposure to command acting: 45 to 70 (est, FRONTIER), 100 the margin case
P.nruns = 200;                  % Monte Carlo runs per configuration
P.eval_seeds = 3001:3200;       % evaluation seeds, used for nothing else
P.tune_seeds = 1001:1020;       % tuning seeds

% ------------------------------------------------------------------- room
P.room.x = [0 6];               % m, north wall at 6 (study brief)
P.room.y = [0 5];               % m
P.room.h = 2.6;                 % m, ceiling (est)
P.wall_eps = 0.001;             % m, the aircraft's centre stops this far from a wall: a strike

% ----------------------------------------------------------------- camera
C.W = 180; C.H = 320;           % px, upright detection channel (spec; MC)
C.f = 1499 * C.W / 1440;        % px, 187.4 (calc; gc4653_portrait.yaml, nominal lens)
C.tilt_deg = 10;                % deg up from the body x axis (est; gc4653_portrait.yaml)
C.height = 0.50;                % m, camera above the floor at the 3 m standoff (calc; VC aim_elev_deg 7 deg)
C.height_sigma = 0.02;          % m, height telemetry noise, per frame (est; SL range_sigma 0.03 filtered)
C.height_bias = 0.01;           % m, 1 sigma per run (est)
C.att_sigma = 0.2;              % deg, attitude telemetry at the exposure (est)
C.hdg_sigma = 0.10;             % deg, heading telemetry at the exposure (est)
intr = cameraIntrinsics([C.f C.f], [C.W/2 + 0.5, C.H/2 + 0.5], [C.H C.W]);   % MATLAB pixel centres
C.K = intr.K;
C.K(1, 3) = C.K(1, 3) - 0.5;    % to the repository's continuous pixel coordinates (box edges)
C.K(2, 3) = C.K(2, 3) - 0.5;
P.cam = C;

% --------------------------------------------------------------- detector
D.conf_min = 0.25;              % device profile detector threshold (spec; MC, placeholder there)
D.score0 = 0.85;                % score of a clear person (est)
D.score_sd = 0.05;              % (est)
D.pd_clear = 0.98;              % per frame detection of a clear person (est)
D.vis_full = 0.60;              % visible fraction at and above which the detection rate is full (est)
D.vis_zero = 0.25;              % visible fraction at which it reaches zero (est)
D.edge_px0 = 0.6;               % px, box-edge jitter 1 sigma at the detector input (est)
D.edge_rel = 0.010;             % plus this fraction of the box height: 1.7 px on a 109 px person (est)
D.edge_ar  = 0.70;              % frame-to-frame correlation of the jitter (est)
P.det = D;

% ----------------------------------------------------------------- people
H.h_target = 1.75;  H.h_target_sd = 0.07;   % m (est; vision_arch.md uses 1.75 m)
H.h_other  = 1.70;  H.h_other_sd  = 0.08;   % m (est)
H.h_enrol_sd = 0.02;            % m, error of the enrolled height (est)
H.w_torso = 0.44;               % m, shoulders (calc basis of the 8.4 deg in vision_arch.md)
H.w_legs  = 0.34;               % m (est)
H.w_head  = 0.18;               % m (est)
H.depth   = 0.26;               % m, front to back (est)
H.f_legs  = 0.49;               % fraction of standing height at the hip (est)
H.f_neck  = 0.84;               % fraction at the neck (est)
H.crouch_h = 0.60;              % crouched height / standing height (est)
H.crouch_w = 0.50;              % m, crouched width (est)
H.crouch_d = 0.55;              % m, crouched depth (est)
H.rho_lo  = 0.12;               % reflectance of clothes at 940 nm, log-uniform (est)
H.rho_hi  = 0.60;               % (est)
H.acc     = 1.5;                % m/s^2, walking start and stop (est)
H.v_lo    = 1.2;                % m/s (study brief)
H.v_hi    = 1.6;                % m/s (study brief)
P.people = H;

% ----------------------------------------------------- front ToF VL53L5CX
T.fov_deg = 45;                 % deg, both axes (spec; TF, DS Table 2)
T.rows = 4; T.cols = 4;         % zones (spec; TF, DE section 4 item 2)
T.nsub = 8;                     % sub-rays per zone axis, 64 per zone
T.below_cam = 0.03;             % m, sensor below the camera (est; TF front_above_flow_m)
T.r_max = 4.0;                  % m, longest reported range (spec; DS)
% maximum range at a 90 % detection rate on a 17 % grey target filling the field (spec; DS Table 17)
T.r90_inner_dark = [2.4 1.9];   % m, typical and minimum
T.r90_corner_dark = [2.2 1.8];  % m
T.r90_inner_5k = [1.0 0.9];     % m
T.r90_corner_5k = [0.95 0.85];  % m
T.rho_ref = 0.17;               % Munsell N4.75 (spec; DS 5.2.1)
T.pd_span = 1.25;               % range ratio over which detection falls from 90 % to 10 % (est)
T.acc_dark = 0.05 / 2.7;        % 1 sigma of range, fraction, 17 % grey dark (spec; DS Table 19, 2.7 sigma)
T.acc_5k   = 0.08 / 2.7;        % at 5 klx (spec; DS Table 19)
T.acc_floor = 0.008;            % m, 1 sigma floor on the zone noise (est)
T.bin = 0.20;                   % m, histogram bin of the return model (est)
T.merge = 0.60;                 % m, two returns nearer than this merge into one peak (est)
T.person_cos = 0.80;            % mean cosine of incidence on a body (est)
T.rho_wall = [0.60 0.85];       % painted wall at 940 nm, uniform (est)
T.rho_floor = [0.25 0.50];      % floor at 940 nm, uniform (est)
T.order = 'strongest';          % driver default, one target per zone (spec; UM 4.9, 4.10; tof_hw.cpp keeps it)
T.band_top = 0.15;              % torso band, from the box top (spec; RF)
T.band_bottom = 0.70;           % (spec; RF)
T.spread = 0.50;                % m, nearest-cluster width (spec; RF)
T.sigma_zone = 0.04;            % m, one zone (spec; RF placeholder)
T.sigma_rel = 0.01;             % of range (spec; RF)
T.speed_bound = 2.0;            % m/s for the frame-age term (spec; RF)
T.max_age = 0.15;               % s (spec; RF)
T.proc_s = 0.025;               % s, exposure to the newest ToF frame being read (est)
P.tof = T;
P.gate.margin = 0.35;           % m, a zone further than this from the camera range, either way, is not the person (est; VC tof_gate_margin_m)

% ---------------------------------------------------------------- tracker
B.high = 0.50; B.low = 0.10; B.birth = 0.60; B.match = 0.80;   % (spec; VC TrackerConfig)
B.buffer_s = 45 / 30;           % s (spec; VC, BT)
B.min_area = 400;               % px^2 (spec; VC)
B.gate0 = 0.55; B.gate_grow = 0.11; B.gate_max = 2.2; B.height_ratio = 1.6;   % (spec; VC)
B.std_pos = 1 / 20; B.std_vel = 1 / 160; B.fps0 = 30;           % (spec; BT KalmanBoxFilter)
B.lost_decay = 0.82;            % per frame at 30 fps (spec; BT)
P.bt = B;

% ------------------------------------------------------------------- lock
L.overlap_iou = 0.05;           % (spec; ID)
L.coast_s = 20 / 30;            % s (spec; VC coast_frames)
L.unlock_s = 45 / 30;           % s (spec; VC unlock_frames)
P.lock = L;

% -------------------------------------------------------------- follow law
F.yaw_kp = 2.6; F.yaw_kd = 0.25; F.yaw_max = 46; F.yaw_db = 1.5;   % (spec; VC)
F.kp = 7.3; F.kd = 6.5; F.db = 0.10; F.rate_max = 4.0;             % (spec; VC)
F.pitch_max = 12; F.slew = 110;                                    % (spec; VC)
F.standoff = 3.0; F.keepout = 1.5; F.posture_ratio = 1.3;          % (spec; VC)
F.edge_px = 4; F.coast_tau = 0.20; F.brake_s = 1.0;                % (spec; VC)
F.lead_max_px = 220;            % (spec; VC)
P.fol = F;

% ---------------------------------------------- kinematic point-mass follower
A.g = 9.80665;                  % m/s^2
A.mass = 0.128;                 % kg, as ordered (est; DE)
A.drag = 0.08;                  % N per m/s (est; SL)
A.c = A.drag / A.mass;          % 1/s (calc)
A.resp_delay = 0.10;            % s, the response the follow law assumes, here a pure delay (spec; VC fc_response_s)
A.flow_sigma = 0.05;            % m/s, flow velocity noise per frame (est)
A.flow_scale = 0.03;            % 1 sigma scale error per run (est; 1.5 cm on a 0.5 m height)
P.air = A;

% ------------------------------------------------------- target filter tuning
K.angle_std_px = 6.0;           % px (spec; VC kf_angle_std_px)
K.accel_ang = 30.0;             % deg/s^2 (spec; VC when the study began; config.py is now 45, notes section 12)
K.accel_rng = 7.0;              % m/s^2 (spec; VC)
K.range_rel = 0.03;             % (spec; VC)
K.gate = 4.0;                   % sigma (spec; VC)
K.max_coast = 1.0;              % s (spec; KF)
P.kf = K;
end
