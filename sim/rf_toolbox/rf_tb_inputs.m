function S = rf_tb_inputs()
%RF_TB_INPUTS  Inputs of the ELRS antenna and link study, each with its source and tag.
%   Geometry is read from cad/frame_b/params.json (frame axes, mm: x forward to the camera, y to the left, z up), so
%   the model moves with the CAD. Tags as in the record: (spec), (calc), (est).

S.here = fileparts(mfilename('fullpath'));
S.root = fileparts(fileparts(S.here));
S.modeldir = fullfile(S.here, 'model');
S.resdir = fullfile(S.here, 'results');
S.figdir = fullfile(S.root, 'docs', 'record', 'fig');
P = jsondecode(fileread(fullfile(S.root, 'cad', 'frame_b', 'params.json')));

% ---------------------------------------------------------------- radio ----
S.f0 = 2.44e9;                 % Hz (spec) centre of the 80 ELRS channels, 2400.4 to 2479.4 MHz, ExpressLRS 3.4.3 FHSS.cpp
S.fband = [2.4004e9 2.4794e9]; % Hz (spec) same source
S.sens = -104;                 % dBm (spec) D500 (RATE_DVDA_500HZ), ExpressLRS 3.4.3 common.cpp and expresslrs.org signal-health
S.ptx = [14 20];               % dBm (spec) LiteRadio 3 at 25 and 100 mW (YourFPV listing, docs/record/notes/rf.md)
S.gtx = [-2 -5];               % dBi (est) LiteRadio 3 internal antenna, no figure published (rf.md cases A and B)
S.z0 = 50;                     % ohm (est) receiver front end taken as 50 ohm

% ------------------------------------------------------------ flight board ----
b = P.aio_boards.matrix_1s_4in1;
S.board_l = b.outline;         % mm (est) no drawing found: pitch 25.5 + 2 x 2.0 (params.json, MEASURE)
S.board_t = b.pcb_t;           % mm (spec) one listing
S.board_z = P.plate_t + P.standoff_h + b.pcb_t/2;   % mm (calc) board mid-plane, on the standoffs

% ------------------------------------------------------------------- cell ----
S.cell_r = P.batt_w/2;         % mm (spec) Molicel P30B 18650, params.json batt_w 18.6
S.cell_l = P.cell_l;           % mm (spec) params.json cell_l 65.2
S.cell_c = [0, P.cell_y, P.plate_t + P.standoff_h + P.aio_stack_h + P.bay_lift + P.batt_w/2];
                               % mm (calc) axis along y; z = 24.4 agrees with cad/frame_b/out/checks.json cell_axis_z

% ---------------------------------------------------------- receiver antenna ----
S.wire_len = 31.0;             % mm (spec, sibling board) BetaFPV Matrix 1S P1 HD listing, "Copper wire 31mm length"; (est) for the 4IN1
S.wire_d = 0.30;               % mm (est) enamelled wire, diameter not published
S.pad_x = P.elrs_ant.route(1,1);   % mm (est) params.json connector position, "no drawing found"
S.route = P.elrs_ant.route;    % mm the route drawn in params.json (elrs_ant.route), a coax pigtail and a 31 mm element
S.coax_d = P.elrs_ant.d;       % mm (est) 1.13 mm coax, params.json
S.elem_d = 0.24;               % mm (est) centre conductor of 1.13 mm coax
S.lean_deg = 15;               % deg, the alternative: the wire stood up at the pad, leaning out from the cell

% ---------------------------------------------------------------- flight ----
S.h_air = 0.8;                 % m (spec) follow height, FRONTIER_2026-11-21.md section 2.4 (1.0 m ceiling)
S.h_radio = 1.2;               % m (est) the radio held at chest height
S.dist = [2 5 10 20];          % m, the study's distances

% ----------------------------------------------------------- losses and paths ----
S.body_db = 10;                % dB (spec) one person blocking the path at 2.4 GHz, median, Januszkiewicz, Sensors 18(10) 3412, 2018
S.body_close_db = 21;          % dB (spec) same paper, FDTD: receiver close behind the body (44 to 65 dB)
S.n_los = 2.0;                 % path-loss exponent, free space (Friis)
S.n_nlos = 3.0;                % (spec) ITU-R P.1238-10 Table 2, office, 2.4 GHz (N = 30)
S.fade_los = 10;               % dB (est) small-scale multipath allowance, rf.md case A
S.fade_nlos = 12.8;            % dB (calc) 1.28 x 10 dB, 90 % of locations, ITU-R P.1238-10 Table 4 (sigma from its 1.8 to 2 GHz row)
end
