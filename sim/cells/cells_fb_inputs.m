function C = cells_fb_inputs()
%CELLS_FB_INPUTS  Inputs of the final-build hover endurance study: two GNB 1050 mAh 1S LiHV packs in parallel.
%   Tags: (spec) published, (meas, source) published measurement, (calc) arithmetic here, (est) assumed here.

C.here = fileparts(mfilename('fullpath'));
C.root = fileparts(fileparts(C.here));
C.modeldir = fullfile(C.here, 'model_fb');
C.outdir = fullfile(C.here, 'out_fb');
C.figdir = fullfile(C.here, 'fig_fb');
for d = {C.modeldir, C.outdir, C.figdir}
    if ~isfolder(d{1}), mkdir(d{1}); end
end

% ------------------------------------------------------------------ hover thrust ----
C.g0 = 9.80665;                 % m/s2
C.T_hover = 0.298;              % N per rotor (calc) from the Quatrefoil r3 hover CFD at 128.27 g, cfd.md section 6
                                % (sim/aero_campaign/rotor_model/RESULTS.md does not exist on 29 Nov 2026)
% ------------------------------------------- motor table (meas, RCinpower manual) ----
% RCinpower GTS V3 1003 18000KV user manual (Rotorama mirror), GF2015 2-blade, 3.7 V supply:
% throttle 50 %: 3.0 A, 50 g, 11.1 W; 100 %: 10.8 A, 107 g, 40.0 W (meas, RCinpower), as read for heat.md [M1]
C.mt.thrust_g = [50 107];
C.mt.current_A = [3.0 10.8];
C.mt.power_W = [11.1 40.0];
C.mt.volt = 3.7;
% hover point between (0, 0) and the two rows: P = a T^n through both rows (calc)
C.mt.n = log(C.mt.power_W(2)/C.mt.power_W(1))/log(C.mt.thrust_g(2)/C.mt.thrust_g(1));
C.T_hover_g = C.T_hover/C.g0*1e3;
C.P_motor = C.mt.power_W(1)*(C.T_hover_g/C.mt.thrust_g(1))^C.mt.n;          % W per motor (calc)
C.I_motor = C.P_motor/C.mt.volt;                                           % A per motor at 3.7 V (calc)
C.P_motor_n15 = C.mt.power_W(1)*(C.T_hover_g/C.mt.thrust_g(1))^1.5;        % W (calc) momentum-theory exponent bound
C.P_motor_mark = C.T_hover_g/4.2;                                          % W (calc) MOTOR_TEST.md pass mark 4.2 g/W (est)

% ------------------------------------------------------------------ avionics ----
% FRONTIER_2026-11-21.md section 4, DEPLOY_CORE.md section 3 (est): MaixCAM 1.6 W at 5 V, about 1.95 W from the cell
% through the diode and the Matrix 5 V regulator; range sensor about 0.4 W through the XIAO's 3.3 V regulator; XIAO
% (Wi-Fi off), flow sensor, Matrix logic and ELRS receiver: the record's 2.3 W less the C04 camera (0.75 W) and the
% XIAO's Wi-Fi (0.3 W), plus 0.05 W of extra XIAO work; 3.6 W in all, band 3.2 to 4.2 W
C.av.maixcam = 1.95; C.av.range = 0.40; C.av.base = 2.3 - 0.75 - 0.3 + 0.05;
C.P_av = 3.6;                   % W (est)
C.P_av_band = [3.2 4.2];        % W (est)
C.P_hover = 4*C.P_motor + C.P_av;   % W at the Matrix pads (calc)

% ----------------------------------------------------------------------- cell ----
% No resistance or discharge curve is published for the GNB pack (HobbyRC listing GNB10501S60WHV: 1050 mAh, 3.8 V
% LiHV, 60C, 21 g, 9 x 18.5 x 65 mm). Open-circuit voltage against state of charge: the Simscape Battery 26.1
% predefined parameterization of the Panasonic (Sanyo) UR18650ZTA, a 4.35 V high-voltage LiCoO2-type cell, the only
% 4.35 V cell in the toolbox catalogue (Battery Equivalent Circuit, OpenCircuitVoltage on SOCBreakpoints 0:0.01:1,
% fitted by MathWorks to Panasonic's published discharge curves). Used as the LiHV curve shape (est).
C.cap_Ah = 1.05;                % Ah (spec) per pack
C.soc = 0:0.01:1;
C.ocv = [3.04339 3.19969 3.32733 3.41897 3.47789 3.5189 3.54757 3.56926 3.58543 3.59715 3.60656 3.61458 ...
    3.62125 3.62859 3.63585 3.64117 3.64677 3.65281 3.65754 3.6622 3.66686 3.67118 3.67547 3.67953 3.68333 ...
    3.68679 3.68929 3.69163 3.69398 3.69633 3.69868 3.70108 3.7035 3.70592 3.70834 3.71076 3.71334 3.71599 ...
    3.71889 3.72198 3.72508 3.72817 3.73126 3.73436 3.73745 3.74054 3.74364 3.74686 3.75011 3.75346 3.75768 ...
    3.7621 3.76652 3.77094 3.77575 3.78058 3.78546 3.79147 3.79777 3.80409 3.8104 3.81672 3.82303 3.82935 ...
    3.83618 3.84344 3.8508 3.85816 3.86553 3.87289 3.88052 3.88833 3.89603 3.90423 3.91256 3.92124 3.93029 ...
    3.93933 3.94837 3.95788 3.96788 3.97854 3.98931 4.00008 4.01149 4.02304 4.03459 4.04614 4.05768 4.06947 ...
    4.08184 4.09422 4.1067 4.11982 4.1326 4.14615 4.15754 4.16699 4.17222 4.18119 4.30838];
assert(numel(C.ocv) == numel(C.soc));
% pack resistance (est): 6 mOhm ohmic plus 4 mOhm with a 0.2 s time constant, the carrier record's pack model
% (sim/electrical/carrier/net/carrier_path.inc: r0p 6 mOhm, r1p 4 mOhm, c1p 50 F); not published
C.R0 = 6e-3; C.R1 = 4e-3; C.tau1 = 0.2;
% charge state
C.soc0_435 = 1.00;              % charged to 4.35 V: full by definition of the 1050 mAh rating (spec)
C.soc0_420 = 0.90;              % charged to 4.20 V (TP4056): "only using 90% of its capacity", oscarliang.com/lihv-battery
                                % (published figure, not a test of this pack)
C.soc0_420_table = interp1(C.ocv(end-1:end), C.soc(end-1:end), 4.20);  % the catalogue curve read at 4.20 V (bound)

% ------------------------------------------------------------- path to the Matrix ----
% per pack branch, both poles: pack lead and A30-F pigtail 4.7 mOhm (calc, 20 AWG, 70 mm out and back at 33.3 mOhm/m),
% one mated A30 3.2 mOhm (est, 2 x 1.6 mOhm forum table), fuse JFC2410-2200TS 1.88 mOhm cold (spec), carrier copper
% 2.26 mOhm per branch (calc, 35 um, 20 C); shared: carrier copper 0.68 mOhm (calc) and the Matrix factory lead
% trimmed to 15 mm, 0.85 mOhm (est). Carrier copper with two packs = 2.26/2 + 0.68 = 1.81 mOhm, the RELEASE figure
% of 1.82 mOhm both poles (calc, PCB_SPEC section 8)
C.R_lead = 4.7e-3; C.R_a30 = 3.2e-3; C.R_fuse = 1.88e-3; C.R_cu_branch = 2.26e-3;
C.R_cu_shared = 0.68e-3; C.R_fc_lead = 0.85e-3;
C.R_branch = C.R_lead + C.R_a30 + C.R_fuse + C.R_cu_branch;
C.R_shared = C.R_cu_shared + C.R_fc_lead;

% ------------------------------------------------------------- firmware thresholds ----
C.v_cap = 3.30; C.v_land = 3.15; C.hold = 2.0;   % V, V, s (firmware) loaded volts at the flight controller
C.v_stop = 3.05;                                 % V, the run ends here (after the landing crossing, before the cells empty)
end
