function S = rf_fb_inputs()
%RF_FB_INPUTS  Inputs of the final-build ELRS antenna study (Quatrefoil r3 body, carrier rev A, two GNB packs).
%   Frame axes as in cad/concepts2/quatrefoil_r3/build/r3_layout.py: mm, x forward, y left, z up, bed face z = 0.
%   Every value carries its tag: (spec) published, (calc) arithmetic from the layout, (est) assumed here.

S.here = fileparts(mfilename('fullpath'));
S.root = fileparts(fileparts(S.here));
S.modeldir = fullfile(S.here, 'model_fb');
S.resdir = fullfile(S.here, 'out_fb');
S.figdir = fullfile(S.here, 'fig_fb');
for d = {S.modeldir, S.resdir, S.figdir}
    if ~isfolder(d{1}), mkdir(d{1}); end
end

% ---------------------------------------------------------------- radio ----
S.f0 = 2.44e9;                  % Hz (spec) centre of the 80 ELRS channels, 2400.4 to 2479.4 MHz (ExpressLRS 3.4.3 FHSS.cpp)
S.fband = [2.4004e9 2.44e9 2.4794e9];
S.z0 = 50;                      % ohm (est) receiver port; the Matrix's matching network is not published

% ------------------------------------------- r3_layout.py, read 29 Nov 2026 ----
% carrier: z_under 2.5, t 0.8 (ZCU, ZCT = 3.3); Matrix band ZM0 3.3 to ZM1 8.8 (est height in the layout)
% packs: ZP0 = ZM1 + 3.0 = 11.8, foam 0.5 each side; check box in r3_checks.wire(): x XD +/- (0.8 .. 65.8), y +/- 9.25, z ZP0+0.5 .. ZP0+9.5
XD = -10.4; ZP0 = 11.8;
S.pack(1).lo = [XD + 33.3 - 32.5, -9.25, ZP0 + 0.5];  S.pack(1).hi = [XD + 33.3 + 32.5, 9.25, ZP0 + 9.5];   % (calc)
S.pack(2).lo = [XD - 33.3 - 32.5, -9.25, ZP0 + 0.5];  S.pack(2).hi = [XD - 33.3 + 32.5, 9.25, ZP0 + 9.5];   % (calc)
% pack size 9 x 18.5 x 65 mm (spec, HobbyRC listing GNB10501S60WHV); the pouch is taken as a closed conductor (est)
S.maix.lo = [-11.5, 22.0, 0.2]; S.maix.hi = [11.5, 58.0, 5.9];   % (calc) r3_layout MAI, the box used by r3_checks
S.motor_xy = 114.0/2/sqrt(2)*[1 1; -1 1; -1 -1; 1 -1];          % (calc) r3_layout MOTORS, 40.31 mm
S.motor_r = 13.5/2;             % mm (spec) GTS V3 1003 bell diameter 13.5 (Rotorama manual, as in heat.md [M1])
S.motor_z = [1.6 10.8];         % mm (est) 9.2 mm tall (spec) under the prop plane ZPROP 11.6
S.wire_r3 = [10.5, 24.95, 21.5; -7.5, 50.3, 21.5];   % mm (calc) r3_layout WIRE, the drawn 31 mm element, z 21.5
S.wire_r3_R = 0.57;             % mm r3_layout WIRE_R, the radius the layout check uses (1.13 mm coax)

% ------------------------------------------------- flight board (Matrix 1S 4IN1) ----
S.board_l = 29.5;               % mm (est) 25.5 mm pattern (spec) + 2 x 2.0, as in docs/record/notes/rf_toolbox.md
S.board_c = [0, 2.0];           % mm (calc) on the carrier origin, which sits 2.0 mm toward +y (r3_layout CARRIER dy)
S.board_z = 5.0;                % mm (est) board ground plane inside the layout's 3.3 to 8.8 band
S.exit = [10.5, S.board_c(2) + S.board_l/2, S.board_z];   % mm (est) antenna exit on the board edge over the open
                                % fork end (PCB_SPEC section 9), at the x of the drawn guide (r3 WIRE start x 10.5)
% carrier B.Cu ground: board Y 15.0 to the tail edge 56.8 (PCB_SPEC section 8), X +/- 12.5; frame y = -Y + 2
S.cgnd = struct('x', [-12.5 12.5], 'y', [-54.8 -13.0], 'z', 2.5);   % (calc) from the outline, X width simplified (est)
S.batlead = struct('x', 0.0, 'w', 2.0);   % mm (est) the factory BAT- lead, the only ground between carrier and Matrix

% ---------------------------------------------------------- receiver antenna ----
S.wire_len = 31.0;              % mm (spec, sibling board) BetaFPV Matrix 1S 4IN1 P1 HD listing, "Copper wire 31mm length";
                                % (est) for the plain 4IN1, whose listing names no antenna
S.wire_d = 0.30;                % mm (est) wire diameter, not published
S.coax_d = 1.13;                % mm (est) U.FL pigtail coax, as drawn (cad/frame_b/params.json elrs_ant.d)

% ---------------------------------------------------------------- flight ----
S.h_air = 0.8;                  % m (spec) follow height, FRONTIER_2026-11-21.md section 2.4
S.h_radio = 1.2;                % m (est) radio at chest height
S.dist = [3 5 10 20];           % m, indoor range of use
S.el_pilot = asind((S.h_radio - S.h_air)./S.dist);   % deg (calc) elevation of the radio seen from the aircraft
end
