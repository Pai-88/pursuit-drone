function p = th_params(bound)
%TH_PARAMS  Parameter set for the PURSUIT-1 cell thermal network.
%   p = th_params('nominal' | 'best' | 'worst')
%
%   Every bounded parameter is listed as [best nominal worst]; "worst" is the
%   hot side. Tags: (spec) data sheet or CAD value, (calc) derived from spec
%   values by the formula given, (est) estimate with no measurement behind it.
%   Sources and URLs: README.md in this folder. SI units unless a suffix says
%   otherwise.

if nargin < 1, bound = 'nominal'; end
k = find(strcmp(bound, {'best', 'nominal', 'worst'}));
if isempty(k)
    error('th_params:bound', 'bound must be best, nominal or worst');
end
pick = @(v) v(k);
p.bound = bound;

% ------------------------------------------------------------ environment --
p.T_amb = pick([20 25 30]);            % C. Room air (est; 30 C is the worst-case room)

% ------------------------------------------------------------------- cell --
% Mass: 47 g max (spec, Molicel data sheet); 45.2 g measured (Batemo); 46 g (est).
p.m_cell  = pick([47.0 46.0 45.2]) * 1e-3;       % kg
% Specific heat: 0.96 to 1.04 J/(g K) measured on a Sony US-18650 (Maleki 1999);
% 0.83 J/(g K) for NCA cells (batterydesign.net compilation). Nominal is the middle.
p.cp_cell = pick([1040 930 830]);                % J/(kg K)
% Multiplier on the datasheet polarisation resistance (p30b_polarisation.m).
% 0.85: warm, low-resistance cell (product page lowest DCIR 15.39 mOhm against
% 17 mOhm typical = 0.91). 1.5: aged cell, cell-to-cell spread, reversible heat
% and digitisation error together (est).
p.kR      = pick([0.85 1.00 1.50]);
% Series resistance that heats the cell node besides the cell itself (calc + est).
% Element values as in sim/electrical/q5_battery_path.cir where it has them:
%   nickel tabs, 2 x 15 mm of 8 x 0.2 mm strip, 0.096 uOhm m at 20 C
%     (Nickel 200, Special Metals SMC-061) = 1.80 mOhm, x 1.12 at 45 C     = 2.0 mOhm
%   spot welds, 0.1 mOhm per tab (est)                                    = 0.2 mOhm
%   20 AWG lead under the canopy, 33.31 mOhm/m at 20 C, x 1.10 at 45 C:
%     the far-end lead returns along the cell (70 mm, est: the build
%     documents do not draw it) plus 2 x 18 mm in the end dome, 106 mm     = 3.9 mOhm
%   XT30 pair, 2 x 1.2 mOhm (spec), 20 % of its heat reaching the cell
%     along the leads (est)                                               = 0.5 mOhm
% best 4.4 mOhm: two-layer tabs 1.37, welds 0.1, 85 mm of lead at 20 C 2.8,
%   XT30 2 x 0.65 mOhm x 10 %.
% worst 11.0 mOhm: tabs 2 x 20 mm at 60 C 2.9, welds 0.5, 130 mm of lead at 60 C
%   5.0, XT30 at the BUILD.md limit of 30 mV per pole at 7 A (4.3 mOhm per pole)
%   with 30 % of its heat reaching the cell 2.6.
% All of this heat is booked to the cell node (conservative: part of the lead
% heat leaves through the canopy air instead).
p.R_con   = pick([4.4 6.6 11.0]) * 1e-3;         % ohm

% ---------------------------------------------------- outside of the canopy --
% Convection on the canopy outer surface in hover (est). Rotor inflow as four
% point sinks of 0.015 m3/s each (momentum theory, 27 g per rotor, 50.8 mm disk)
% gives 0.5 m/s at the canopy mid-flank and 2.4 m/s at its ends; Hilpert for a
% 20.4 mm body gives 16 W/(m2 K) at 0.5 m/s, 22 at 1 m/s, 33 at 2.4 m/s.
% Worst is close to still air (natural convection is about 6 W/(m2 K)).
p.h_out   = pick([30 18 8]);                     % W/(m2 K), in flight
p.h_rest  = pick([7 6 5]);                       % W/(m2 K), rotors stopped (est)
% Share of the outside coefficient that reaches the cell surface where it is
% seen through an open window (the strap notches in the flanks; any window
% added as a design change). The surface is recessed 0.3 mm at the cell
% equator and up to 5.6 mm at the skirt (est).
p.f_notch = pick([0.9 0.75 0.5]);
p.eps     = pick([0.95 0.90 0.80]);              % emissivity, wrap and PLA (est)

% ------------------------------------------------ air under the canopy (bay) --
% Convection between the bay air and the cell underside, board, plate and
% saddles (est). Worst is still air with no exchange with the room ("sealed").
p.h_bay      = pick([15 8 3]);                   % W/(m2 K), in flight
p.h_bay_rest = 3;                                % W/(m2 K), rotors stopped
p.Vdot       = pick([100 20 0]) * 1e-6;          % m3/s exchanged with the room, in flight
p.Vdot_rest  = pick([10 5 0]) * 1e-6;            % m3/s, rotors stopped

% --------------------------------------------- flight board under the cell --
% The board is a boundary at room temperature plus dT_board while flying (est;
% its own temperature is not modelled). It cools with tau_board after landing.
p.dT_board  = pick([15 30 45]);                  % K
p.tau_board = 180;                               % s (est)

% ------------------------------------------------------- status light strip --
% 8 LEDs under the ridge. Cap 60 mA at 4.3 V = 0.26 W (spec, DEPLOY_CORE.md
% section 9); typical patterns are dimmer (est). The strip lies on a 0.5 mm
% shelf 1.5 mm over the cell top and 2.3 mm under the ridge: about 300 K/W each
% way (calc), so half of its heat is booked to the cell and half to the two
% ridge strips of the shell.
p.P_led = pick([0.05 0.12 0.26]);                % W
p.led_to_cell = 0.5;                             % share of the light's heat into the cell (calc)

% ------------------------------------------------------------------ geometry --
% Flank clearance between cell and canopy wall: CAD 0.3 mm (spec, params.json
% canopy_clear). Print and fit tolerance taken as -0.15 / +0.2 mm (est).
p.canopy_clear_mm = pick([0.15 0.30 0.50]);
p.canopy_on  = true;        % false: no canopy fitted (design change)
p.window_len_mm = NaN;      % open flank length per side; NaN = the strap notch (CAD)
p.roof_open_len_mm = 0;     % open roof length per side, ridge strips kept (design change)
p.P_sun      = 0;           % W absorbed by the roof from sunlight (indoor: 0)
p.n_flank = 14; p.n_roof = 8;   % shell strips per side (twice as many moves the nominal peak by 0.03 K)

% ------------------------------------------------------------------ materials --
p.k_air   = 0.0265;         % W/(m K), air at 35 C (standard tables)
p.rho_air = 1.16;           % kg/m3
p.cp_air  = 1007;           % J/(kg K)
p.k_pla   = 0.13;           % W/(m K) (est, literature 0.11 to 0.20)
p.cp_pla  = 1400;           % J/(kg K) (est, literature 1200 to 1800)

% ---------------------------------------------- saddle contact (BUILD.md 4.6) --
% Cell wrap, Kapton and a fish-paper pad between the can and the PLA saddle.
p.pad_t = [0.08 0.06 0.25] * 1e-3;   % m: PVC wrap, Kapton, fish paper (est)
p.pad_k = [0.16 0.12 0.12];          % W/(m K) (est)
p.h_contact = 1000;                  % W/(m2 K), dry contact under strap load (est)
p.contact_frac = 0.5;                % share of the saddle arc in real contact (est)

% -------------------------------------------------- hold-down gusset contact --
% PLA surface at a gusset tip: T_cell - f_gus x (T_cell - T_roof wall). Series
% of the wrap under a 1 x 0.2 mm line contact (2500 K/W), the spreading
% resistance in the 1 mm web (6600 K/W) and the web to the wall (7700 K/W):
% 2500 / 16800 = 0.15 (calc on est dimensions).
p.f_gus = 0.15;

% --------------------------------------------------------------------- limits --
p.lim_cell_C     = 60;      % C (spec): data sheet discharge temperature range, -40 to 60 C
p.lim_surface_C  = 80;      % C (spec): cell surface must not exceed 80 C on discharge
p.lim_pla_hdt18  = 54;      % C (spec): Bambu PLA Basic, heat deflection at 1.8 MPa
p.lim_pla_hdt045 = 57;      % C (spec): heat deflection at 0.45 MPa; Vicat is also 57 C
p.lim_pla_tg     = 60;      % C (spec): glass transition (DSC)
end
