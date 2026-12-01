function [p, U] = ht_params()
%HT_PARAMS  Inputs of the PURSUIT-1 heat study: nominal values, ranges, tags and sources.
%   [p, U] = ht_params()
%   p   struct of nominal values, SI units (m, kg, s, W, K; temperatures as inputs in C)
%   U   struct array of the uncertain inputs swept by the tornado and the Monte Carlo:
%       name (field of p), nom, lo, hi, unit, label (plain words for charts), tag, src.
%       Values in U are in the units printed in 'unit'; ht_set converts them into p.
%   Tags: (spec) data sheet, vendor page or CAD value; (calc) derived by the formula given;
%   (est) engineering estimate; (sim) result of another simulation in this repository.
%   Source keys [..] are listed in docs/record/notes/heat.md, section 2.

% ------------------------------------------------------------------ environment --
p.T_amb_C = 25;                 % C, nominal room (as sim/thermal) (est)
p.Tref = 298.15;                % K, reference film temperature of the calibrations
p.rho_ref = 1.184;              % kg/m3, air at 25 C (calc, ht_air)

% ------------------------------------------------------------ hover operating point --
p.mass_g = 110.2;               % g all-up (spec) [DC] DEPLOY_CORE.md section 3
p.Pe_hover = 23.2 / 4;          % W per motor drive, ESC included, lip duct (calc) [DC] 23.2 W / 4
p.n_hover_rpm = 25500;          % rpm at 27.6 g (est): vendor table + motor law 22,500; BEMT 28,600 [AS]
p.Kv = 18000;                   % rpm/V (spec) [M1]
p.R_mot = 0.068;                % ohm lead to lead at 20 C, 5 cm leads included (spec) [M1]
p.f_lead = 0.30;                % share of R_mot in the two 5 cm leads (est: 30 AWG would be 0.5)
p.L_lead = 0.05;                % m (spec) [M1]
p.R_conn = 0.001;               % ohm per motor phase at the board: lead soldered to the back of its JST-1.25
                                % socket pin (BUILD.md section 4), pin and two solder joints, no mated contact (est)
p.alpha_cu = 0.00393;           % 1/K copper (spec)
p.Pnl_hover = 0.70;             % W no-load loss at hover speed (calc/est from 1.3 A at 5 V [M1])
p.Pnl_exp = 1.8;                % speed exponent of the no-load loss (est, 1.3 to 2.3)
p.f_fe = 0.60;                  % share of the no-load loss in the stator iron (est)
p.f_rot = 0.25;                 % share in the rotor (magnet eddy current, windage) (est)
p.f_brg = 0.15;                 % share in the bearings (est)

% ------------------------------------------------------------------------- ESC --
p.R_ds = 0.012;                 % ohm per conducting FET at 25 C (est; part number not published)
p.tc_ds = 0.004;                % 1/K rise of R_ds(on) (est, typical 1.5x at 150 C)
p.f_pwm = 96e3;                 % Hz (spec) [BG] firmware A_X_5_96KHz_V0.19
p.t_sw = 25e-9;                 % s per switching transition (est)
p.t_dead = 30e-9;               % s dead time per transition (est)
p.V_body = 0.7;                 % V body diode (est)
p.Qg = 8e-9;                    % C gate charge per switched FET (est)
p.Vg = 3.3;                     % V gate drive (est)
p.sw_fac = 1.0;                 % multiplier on all switching loss (est)
p.P_escmcu = 0.033;             % W per ESC MCU (est, EFM8BB51 about 10 mA at 3.3 V)
p.d_cap = 0.70;                 % motor_output_limit 70 (spec) [BF]
p.d_idle = 0.055;               % dshot_idle_value 550, Betaflight default (spec)
p.I_burst_cell = 24;            % A at the cell, four motors at the output limit (spec) [DC]
p.burst_speed_fac = sqrt(2);    % rotor speed at a burst over hover, thrust about 2x (est) [DC]
p.f_on_lock = 0.9;              % share of time a jammed motor is driven (calc from the Bluejay
                                % 0.19.2 restart: 100 ms pause per restart, about 1 s of drive) [BJ]

% --------------------------------------------------------------- board and loads --
p.P_vtx = 0.75;                 % W DC draw of the VTX at 25 mW (est from BetaFPV Air VTX 150 mA) [BG]
p.P_rf = 0.025;                 % W radiated (spec setting, 22 to 59 mW measured on a sibling) [OL]
p.P_fc = 0.55;                  % W MCU, receiver, OSD, flash, gyro, 3.3 V regulator (est) [ST][E8]
p.eta_bec = 0.88;               % 5 V boost efficiency at 0.5 A (est)
p.R_pcb = 0.002;                % ohm battery pads to the ESC stages on the board (est)
p.P_xiao = 0.45;                % W at the XIAO 5 V pin, Wi-Fi associated, 160 MHz (est) [XW][E3]
p.eta_xreg = 0.94;              % SGM6029 efficiency at 0.1 A (spec, plot) [SG]
p.V_d2 = 0.39;                  % V XIAO input diode at 0.1 A (spec) [EL] electrical.md
p.P_cam = 0.55;                 % W C04 camera (est from RunCam Nano 3, 110 mA at 5 V) [RC]
p.P_flow = 0.20;                % W MATEK 3901-L0X, 40 mA at 5 V (spec) [EL]
p.P_led = 0.12;                 % W status light, nominal pattern (as sim/thermal) (est)

% ------------------------------------------------------------- motor construction --
% 3.45 g with 5 cm leads (spec) [M1]; split by part (est): copper 0.45, insulation 0.05,
% stator steel 0.75, base and bearing tube 0.45 (aluminium), bell 0.55 (aluminium),
% magnets 0.55, shaft and bearing races 0.28, leads 0.37.
p.m_cu = 0.45e-3; p.m_ins = 0.05e-3; p.m_fe = 0.75e-3; p.m_base = 0.45e-3;
p.m_bell = 0.55e-3; p.m_mag = 0.55e-3; p.m_shaft = 0.28e-3;
p.cp_cu = 385; p.cp_ins = 1500; p.cp_fe = 460; p.cp_al = 900; p.cp_mag = 440; p.cp_st = 470;
p.V_air_int = 5.0e-7;           % m3 of air inside the bell (calc, 12.5 x 6 mm less the stator)
p.G_ws = 0.35;                  % W/K winding to stator (est: about 150 mm2, enamel and coat)
p.G_sb = 0.25;                  % W/K stator to base and bearing tube (est: 38 mm2 bonded fit)
p.G_brg = 0.02;                 % W/K rotor to base through the two bearings (est)
p.G_prop = 0.004;               % W/K shaft into the prop hub and blades (est)
p.A_gap = pi * 10e-3 * 3e-3;    % m2 stator face at the air gap (calc, 10 x 3 mm stator) [M1]
p.r_gap = 5.0e-3;               % m
p.delta_gap = 0.25e-3;          % m air gap (est)
p.A_end = 150e-6;               % m2 winding end turns open to the bell air (est)
p.A_sint = 40e-6;               % m2 stator steel open to the bell air (est)
p.A_bin = 120e-6;               % m2 bell inner surfaces (est)
p.h_int0 = 160;                 % W/(m2 K) inside the bell at hover speed (calc, flat plate at
                                % half the bell surface speed, 6.7 m/s over 4 mm)
p.Vdot_vent0 = 6.0e-5;          % m3/s through the bell at hover (calc: downwash dynamic pressure
                                % 38 Pa through about 17 mm2 at Cd 0.6, rounded down)
p.k_int = 1.0;                  % multiplier on the bell-inside convection and through-flow (est)
p.D_bell = 13.5e-3;             % m (spec) [M1]
p.L_bell = 6.0e-3;              % m exposed bell side above the base (est from 9.2 mm overall)
p.A_bout = pi * 13.5e-3 * 6.0e-3 + 0.7 * pi / 4 * 13.5e-3^2;   % m2 outer bell (calc)
p.k_bell = 1.0;                 % multiplier on the bell outer convection (est)
p.eps_bell = 0.80;              % anodised aluminium (est)
p.A_base_exp = 40e-6;           % m2 base sides and bore face open to the air (est)

% ------------------------------------------------------------------- pod and arm --
% frame v3.4 (spec) [CAD] cad/frame_b/params.json: pod_d 16, plate_t 1.6, motor_bore_d 3.5,
% 3 x 1.8 mm holes on 6.6, two 1.5 x 1.0 mm pins on 9.0, spokes 1.2 x 4.0 teardrop with
% 0.8 to 1.2 mm foot, keel 1.2 thick, 4 mm rising to 7 mm, to the throat at r 26.55 mm.
p.k_pla = 0.16;                 % W/(m K) printed PLA (spec range 0.13 to 0.20) [PL1][PL2]
p.rho_pla = 1240;               % kg/m3 (spec) [BP]
p.eps_pla = 0.92;               % (spec) [PL3]
p.t_pod = 1.6e-3; p.r_pod = 8.0e-3;
p.r_seat = 4.8e-3;              % m radius of the base footprint used as the seat (est)
p.A_seat = 55e-6;               % m2 seat area (replaced by the 3D mesh value when present)
p.h_c = 800;                    % W/(m2 K) base to printed PLA contact (est, 300 to 3000)
p.G_screw = 0.008;              % W/K base to the pod underside through three M1.4 screws (est)
p.A_spoke = 4.0e-6;  p.P_spoke = 9.5e-3;    % m2, m teardrop section (calc from frame.py)
p.A_keel = 6.6e-6;   p.P_keel = 13.4e-3;    % mean section of the keel (calc)
p.L_arm = 18.5e-3;              % m pod rim to the guard throat (calc)
p.k_jet = 1.0;                  % multiplier on the convection of the pod and arm (est)
p.k_rad = 1.0;                  % multiplier on the radial PLA links of the pod; run_all sets it so the
                                % network's mount conductance equals the 3D CalculiX value (sim)

% --------------------------------------------------------------------- the board --
p.board_w = 25.5e-3;            % m (spec) [BG]
p.C_pcb = 2.8;                  % J/K board with its small parts (calc, 4.1 g at 0.7 J/(g K))
p.C_fet = 0.06;                 % J/K one ESC's three dual MOSFETs and their copper (est)
p.C_vtx = 0.15; p.C_bec = 0.10; % J/K (est)
p.Rth_jb = 20;                  % K/W one ESC stage to the board (est)
p.Rth_vtx = 20;                 % K/W VTX amplifier to the board (est)
p.Rth_bec = 25;                 % K/W (est)
p.A_brd_open = 230e-6;          % m2 board top and edges outside the cell's shadow (calc)
p.A_vtx_open = 60e-6;           % m2 VTX shield open to the air (est)
p.h_brd = 1.0;                  % multiplier on all board convection (est)
p.f_cov = 18.6 / 25.5;          % share of the board under the cell (calc)
p.G_so = 0.003;                 % W/K four standoffs with their screws (calc, PLA spreading)
p.eps_pcb = 0.90;
p.pig_A = 0.823e-6; p.pig_D = 2.2e-3; p.pig_R = 2.933e-3;   % 18 AWG pigtail pair (spec) [EL]
p.lead_A = 0.0509e-6; p.lead_D = 0.6e-3;                    % 30 AWG motor leads (est)

% ------------------------------------------------------------- companion and sensors --
p.C_xd = 0.3; p.C_xp = 2.1;     % J/K XIAO chip under its shield; XIAO board (calc, 3.0 g)
p.Rth_xd = 15;                  % K/W chip to the XIAO board (est)
p.A_xd = 120e-6;                % m2 shield face (est)
p.A_xp = 21e-3 * 17.8e-3 - 120e-6 + 2 * (21e-3 + 17.8e-3) * 3.5e-3;   % m2 rest of underside and edges
p.G_xm = 0.010;                 % W/K XIAO to the plate through foam tape (est)
p.gap_xiao = 1.5e-3;            % m to the floor when landed (calc: feet to -5.0, XIAO to -3.5) [CAD]
p.C_cam = 2.5;                  % J/K camera (calc, 2.74 g)
p.A_cam = 1400e-6;              % m2 (calc, 14.3 x 14 x 19 mm less the cradle faces)
p.G_cam_cradle = 0.010;         % W/K two M2 screws and the cheek faces (est)
p.C_ck = 0.4; p.A_ck = 200e-6;  % J/K, m2 PLA cradle cheeks next to the camera (calc)
p.C_fs = 1.6; p.A_fs = 468e-6 + 2 * (36e-3 + 13e-3) * 3e-3;   % flow sensor (calc)
p.G_fs_mount = 0.008;           % W/K (est)
p.gap_flow = 1.4e-3;            % m lens to the floor when landed (spec) [DC]

% ------------------------------------------------------------- flow speeds (CFD) --
% Lip-duct CFD at 24.25 gf per rotor [CF], scaled by sqrt(thrust) to the hover thrust;
% ht_cfd_flow reads the field. Values here are the fallbacks used if the field is absent.
p.u_bell_ax = 11.2;  p.u_bell_sw = 4.3;  % m/s just outside the bell (CFD, scaled)
p.u_core = 1.0;                 % m/s round the board, below the rotor inlets (est)
p.u_under = 1.5;                % m/s under the plate between the jets (est)
p.u_nose = 2.0;                 % m/s round the camera, rotor inflow (est)
p.u_lead = 5.0;                 % m/s mean over the motor leads (est)
p.h_under = 1.0;                % multiplier on convection under the plate and at the nose (est)

% ---------------------------------------------------------------- cell (sim/thermal) --
p.kR = 1.0; p.h_out = 18; p.Vdot_bay = 20e-6;  % passed into th_params fields (est) [TH]
p.R_path = 9.63e-3;             % ohm cell tabs to board pads, cell itself excluded (calc) [EL]
p.V_land = 3.15;                % V companion landing threshold (spec) [DC]

% ---------------------------------------------------------------------------- limits --
p.lim.seat   = [55 60];         % PLA motor seat: heat deflection 54 to 57, Tg 60 (spec) [BP]
p.lim.magnet = [80 120];        % NdFeB N and H grades (spec) [SM]; grade of this motor unknown
p.lim.enamel = [155 180];       % class F and H magnet wire (spec) [MW]; class of this motor unknown
p.lim.fet    = 150;             % MOSFET junction (est, usual maximum)
p.lim.esp    = [65 85];         % ESP32-S3R8 ambient 65 C, 85 C with PSRAM ECC (spec) [E3]
p.lim.cell   = 60;              % P30B discharge range (spec) [TH]
p.lim.vtx    = 80;              % VTX operating range of the sibling board (spec) [OL]
p.lim.pcb    = 85;              % STM32G473CEU6 ambient, suffix 6 (spec) [ST]
p.lim.canopy = 54;              % PLA canopy and saddles (spec) [TH]
p.lim.cradle = 55;              % PLA camera cradle (spec) [BP]

% ------------------------------------------------------------------ uncertain inputs --
U = struct('name', {}, 'nom', {}, 'lo', {}, 'hi', {}, 'unit', {}, 'label', {}, 'tag', {}, 'src', {});
add = @(U, nm, nom, lo, hi, un, lab, tag, src) [U, struct('name', nm, 'nom', nom, 'lo', lo, ...
    'hi', hi, 'unit', un, 'label', lab, 'tag', tag, 'src', src)];
U = add(U, 'R_mot', 68, 46, 75, 'mOhm', 'motor resistance', 'spec', 'M1; 46 to 75 across listings');
U = add(U, 'f_lead', 0.30, 0.0, 0.5, '-', 'lead share of resistance', 'est', '28 to 30 AWG, 5 cm');
U = add(U, 'R_conn', 1, 0.5, 2, 'mOhm', 'socket pin and solder joints', 'est', 'BUILD.md 4: lead soldered to the socket pin');
U = add(U, 'n_hover_rpm', 25500, 21500, 31000, 'rpm', 'hover rotor speed', 'est', 'vendor law to BEMT [AS]');
U = add(U, 'Pe_hover', 5.80, 4.64, 6.96, 'W', 'hover power per motor', 'calc', 'DC, +-20 % [AS]');
U = add(U, 'Pnl_hover', 0.70, 0.35, 1.20, 'W', 'motor no-load loss', 'calc', 'M1 idle current, speed^1.3 to 2.3');
U = add(U, 'f_fe', 0.60, 0.40, 0.80, '-', 'iron share of no-load loss', 'est', '');
U = add(U, 'm_cu', 0.45, 0.30, 0.60, 'g', 'winding copper mass', 'est', '');
U = add(U, 'G_ws', 0.35, 0.15, 0.80, 'W/K', 'winding to stator', 'est', '');
U = add(U, 'G_sb', 0.25, 0.10, 0.60, 'W/K', 'stator to base', 'est', '');
U = add(U, 'k_int', 1.0, 0.4, 2.0, 'x', 'air through the bell', 'est', '');
U = add(U, 'k_bell', 1.0, 0.7, 1.4, 'x', 'bell outer convection', 'est', 'correlation scatter');
U = add(U, 'G_brg', 0.02, 0.01, 0.05, 'W/K', 'bearings', 'est', '');
U = add(U, 'h_c', 800, 300, 3000, 'W/(m2 K)', 'base to PLA contact', 'est', '');
U = add(U, 'k_pla', 0.16, 0.13, 0.20, 'W/(m K)', 'PLA conductivity', 'spec', 'PL1, PL2');
U = add(U, 'k_jet', 1.0, 0.6, 1.5, 'x', 'pod and arm convection', 'est', 'CFD speed, turbulence');
U = add(U, 'R_ds', 12, 6, 25, 'mOhm', 'MOSFET on-resistance', 'est', 'part not published');
U = add(U, 'Rth_jb', 20, 10, 40, 'K/W', 'MOSFET to board', 'est', '');
U = add(U, 'sw_fac', 1.0, 0.5, 2.5, 'x', 'switching loss', 'est', '96 kHz');
U = add(U, 'P_vtx', 0.75, 0.50, 1.20, 'W', 'VTX draw', 'est', 'BG comparable');
U = add(U, 'Rth_vtx', 20, 10, 35, 'K/W', 'VTX to board', 'est', '');
U = add(U, 'P_fc', 0.55, 0.35, 0.90, 'W', 'flight controller and receiver', 'est', 'ST, E8');
U = add(U, 'eta_bec', 0.88, 0.80, 0.92, '-', '5 V regulator efficiency', 'est', '');
U = add(U, 'R_pcb', 2, 1, 5, 'mOhm', 'board copper', 'est', '');
U = add(U, 'h_brd', 1.0, 0.5, 2.0, 'x', 'board convection', 'est', '');
U = add(U, 'P_xiao', 0.45, 0.30, 0.65, 'W', 'companion draw', 'est', 'XW, E3');
U = add(U, 'G_xm', 0.010, 0.003, 0.030, 'W/K', 'companion mount', 'est', '');
U = add(U, 'P_cam', 0.55, 0.35, 0.80, 'W', 'camera draw', 'est', 'RC comparable');
U = add(U, 'h_under', 1.0, 0.5, 2.0, 'x', 'convection under the plate', 'est', '');
U = add(U, 'kR', 1.0, 0.85, 1.5, 'x', 'cell resistance', 'est', 'TH');
U = add(U, 'h_out', 18, 8, 30, 'W/(m2 K)', 'canopy outside convection', 'est', 'TH');
U = add(U, 'Vdot_bay', 20, 0, 100, 'cm3/s', 'air through the cell bay', 'est', 'TH');
end
