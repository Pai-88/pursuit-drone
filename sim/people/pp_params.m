function P = pp_params()
%PP_PARAMS  Every input of the people-safety and noise study, with its tag and source.
%   P.<name> holds the value (SI units unless the name says otherwise); P.inputs is a table
%   (name, value, unit, tag, source) written to sim/people/out/inputs.csv by run_all.m.
%   Tags: (spec) set, drawn or documented value; (calc) hand calculation from (spec) values;
%   (est) estimate or assumption; (sim) simulation result; (FE) finite-element result;
%   (lit) value from a cited publication.

rows = cell(0, 6);

% ------------------------------------------------------------------ aircraft
add('m', 0.1102, 'kg', 'spec', 'all-up mass, docs/deploy/DEPLOY_CORE.md section 3 (110 +- 2 g)');
add('g', 9.80665, 'm/s^2', 'spec', 'standard gravity');
add('rho', 1.204, 'kg/m^3', 'est', 'room air at 20 C, 101.3 kPa');
add('c0', 343.2, 'm/s', 'est', 'speed of sound in air at 20 C');
add('nu', 1.51e-5, 'm^2/s', 'est', 'kinematic viscosity of air at 20 C');
add('pitch_follow_deg', 12, 'deg', 'spec', 'CompanionConfig::max_cmd_angle_deg, firmware/src/companion/companion.h; vision/pursuit/config.py pitch_max');
add('angle_limit_deg', 25, 'deg', 'spec', 'Betaflight angle_limit, docs/deploy/betaflight_matrix1s.txt');
add('out_limit', 0.70, '-', 'spec', 'Betaflight motor_output_limit 70, docs/deploy/betaflight_matrix1s.txt');
add('thr_max_companion', 0.85, '-', 'spec', 'CompanionConfig::max_throttle, firmware/src/companion/companion.h');
add('ceiling_m', 1.0, 'm', 'spec', 'CompanionConfig::alt_ceiling_m');
add('ceiling_peak_m', 1.114, 'm', 'sim', 'largest FOLLOW take-off peak in the SIL follow sweep, docs/record/notes/sil.md section 4');
add('standoff_m', 3.0, 'm', 'spec', 'follow standoff, vision/pursuit/config.py standoff_m');
add('v_walk', 1.2, 'm/s', 'est', 'walking subject of the flight simulation, docs/record/notes/sil.md section 1');
add('slew_dps', 110, 'deg/s', 'spec', 'command slew, vision/pursuit/config.py slew_deg_per_s');
add('wn_angle', 20, 'rad/s', 'est', 'Betaflight ANGLE response in the SIL plant (12 to 30), sil.md section 1');
add('zeta_angle', 0.8, '-', 'est', 'same');
add('tau_thrust', 0.040, 's', 'est', 'thrust lag in the SIL plant (30 to 60 ms), sil.md section 1');
add('c_lin', 0.08, 'N/(m/s)', 'est', 'linear translational drag of the SIL plant, sil.md section 1');
add('c_lin_lo', 0.05, 'N/(m/s)', 'est', 'low end of the SIL drag range');
add('c_lin_hi', 0.15, 'N/(m/s)', 'est', 'high end of the SIL drag range');
add('CdA_front', 5.0e-3, 'm^2', 'est', 'frontal drag area: four rings 3.4e-3 m^2 at Cd 1 (AERO_STUDY_2026-11-18.md section 5) plus core, cell and canopy');
add('CdA_front_lo', 3.0e-3, 'm^2', 'est', 'low end');
add('CdA_front_hi', 8.0e-3, 'm^2', 'est', 'high end');
add('CdA_plan', 8.0e-3, 'm^2', 'est', 'planform drag area in a flat fall with the props stopped (guard rims, core, open disks)');
add('thrust_a_g', 107, 'g at u=1', 'est', 'thrust curve a of the SIL: 107 u^2 g per motor, sim/deploy_sil/deploy_sil.py');
add('thrust_b_lin', 93, 'g', 'spec', 'thrust curve b: 93 u + 14 u^2 g per motor, through the vendor points 50 g and 107 g');
add('thrust_b_sq', 14, 'g', 'spec', 'same');
add('room_ceiling_m', 2.5, 'm', 'est', 'indoor ceiling height for the flyaway cases');
add('head_z_m', 1.6, 'm', 'est', 'face and forehead height of a standing adult');
add('trim_err_deg', 1, 'deg', 'est', 'accelerometer trim error that drifts the aircraft with no position hold (2 deg upper)');

% ------------------------------------------------------------------ guard, frame and feet (FE, CAD)
add('k_guard', 6.5, 'N/mm', 'FE', 'guard squeeze stiffness at azimuth 0, docs/record/notes/fe.md section 3');
add('k_guard_lo', 4.5, 'N/mm', 'FE', 'softest azimuth (60 deg); the 2026-11-18 run gave 4.49 N/mm, fe.md section 7');
add('k_guard_hi', 9.9, 'N/mm', 'FE', 'stiffest azimuth (120 deg)');
add('gapclose_lo', 0.033, 'mm/N', 'FE', 'tip-gap closing per N of squeeze, stiffest azimuth, fe.md section 3');
add('gapclose_hi', 0.090, 'mm/N', 'FE', 'weakest azimuth (-45 deg)');
add('gapclose_az0', 0.087, 'mm/N', 'FE', 'azimuth 0');
add('gap_nom', 0.85, 'mm', 'spec', 'nominal tip gap, cad/frame_b/out/checks.json');
add('gap_worst', 0.307, 'mm', 'spec', 'worst-case tip gap of the tolerance stack, checks.json');
add('F_strike_nom_lo', 9.5, 'N', 'FE', 'squeeze that brings a blade tip to the wall, nominal gap, weakest azimuth, fe.md');
add('F_strike_nom_hi', 25.4, 'N', 'FE', 'same, strongest azimuth');
add('F_strike_worst_lo', 3.4, 'N', 'FE', 'same at the worst-case gap, weakest azimuth');
add('F_strike_worst_hi', 9.2, 'N', 'FE', 'same, strongest azimuth');
add('sig_guard10_lo', 12.3, 'MPa', 'FE', 'P99.9 max principal stress in the guard at a 10 N squeeze, lowest azimuth, fe.md');
add('sig_guard10_hi', 18.6, 'MPa', 'FE', 'same, highest azimuth');
add('sig_pla_lo', 25, 'MPa', 'est', 'across-layer strength of printed PLA, low end, fe.md section 4');
add('sig_pla_hi', 40, 'MPa', 'est', 'same, high end');
add('k_foot', 32.0, 'N/mm', 'FE', 'one foot, 10 N up, fe.md section 3');
add('sig_foot10', 7.9, 'MPa', 'FE', 'P99.9 von Mises at 10 N on one foot, fe.md section 3');
add('foot_d_mm', 4.0, 'mm', 'spec', 'flat foot end diameter, cad/frame_b/params.json foot_d, frame.py foot()');
add('A_guard_lo_mm2', 5.5, 'mm^2', 'FE', 'contact patch of the FE squeeze case (5 mm by 1.1 mm), fe.md section 2');
add('A_guard_hi_mm2', 40, 'mm^2', 'est', 'contact patch when soft tissue wraps the lip nose and chamfer');
add('A_lip_eye_mm2', 80, 'mm^2', 'est', 'projected area of the lip rim (3.3 mm) across an eye (24 mm)');

% ------------------------------------------------------------------ guard section (cad/frame_b/params.json, guard_profiles.section)
add('prop_d_mm', 50.8, 'mm', 'spec', 'Gemfan 2015 two-blade prop, params.json prop_d');
add('wall_mm', 0.84, 'mm', 'spec', 'params.json wall');
add('plate_t_mm', 1.6, 'mm', 'spec', 'params.json plate_t');
add('motor_seat_h_mm', 9.0, 'mm', 'spec', 'params.json motor_seat_h');
add('prop_above_seat_mm', 1.0, 'mm', 'spec', 'params.json prop_above_seat');
add('lip_r_mm', 2.5, 'mm', 'spec', 'params.json lipduct_rl');
add('throat_above_mm', 1.0, 'mm', 'spec', 'params.json lipduct_throat_above');
add('flange_mm', 1.0, 'mm', 'spec', 'sim/duct_cfd/guard_profiles.py P_DEFAULT flange');
add('dia_lo_mm', 2.4, 'mm', 'spec', 'params.json lipduct_dia_lo');
add('dia_below_prop_mm', 4.0, 'mm', 'spec', 'params.json lipduct_dia_below_prop');
add('dia_half_mm', 2.6, 'mm', 'spec', 'params.json lipduct_dia_half');
add('pod_d_mm', 16.0, 'mm', 'spec', 'params.json pod_d');
add('fin_h_mm', 4.0, 'mm', 'spec', 'params.json fin_h (spoke height)');
add('fin_w_mm', 1.2, 'mm', 'spec', 'params.json fin_w');
add('keel_h_mm', 7.0, 'mm', 'spec', 'frame.py keel: 7 mm from r 11 to the wall');
add('bell_d_mm', 13.5, 'mm', 'spec', 'GTS V3 1003 bell, params.json _note (13.5 x 9.2)');
add('bell_h_mm', 9.2, 'mm', 'spec', 'same');
add('prop_band_mm', 1.5, 'mm', 'spec', 'prop disk envelope +-1.5 mm about the blade plane, frame.py disks');

% ------------------------------------------------------------------ test probes and openings
add('probe_d_mm', 12, 'mm', 'spec', 'IEC 61032 test probe B (jointed test finger), 12 mm, 80 mm long');
add('probe_tip_r_mm', 4, 'mm', 'spec', 'probe B tip: spherical R4 with R2 edge (probe vendor drawing)');
add('probe_force', 10, 'N', 'spec', 'IP2X test force of the jointed test finger (probe vendor listing)');
add('rod_d_mm', 2.5, 'mm', 'spec', 'IEC 61032 test probe C, 2.5 mm rod');

% ------------------------------------------------------------------ propeller and rotor
add('B', 2, '-', 'spec', 'blades');
add('m_prop', 0.5e-3, 'kg', 'spec', 'Gemfan 2015 mass, DEPLOY_CORE.md section 2');
add('m_bell', 1.2e-3, 'kg', 'est', 'rotating bell, magnets and shaft of the 1003 motor');
add('rg_bell', 5.5e-3, 'm', 'est', 'radius of gyration of the bell');
add('mass_per_rotor_g', 110.2 / 4, 'g', 'calc', 'all-up mass / 4');

% ------------------------------------------------------------------ noise
add('Re_frac', 0.8, '-', 'lit', 'effective radius of the Gutin loading, 0.8 R (Gutin, NACA TM 1195)');
add('n_harm', 20, '-', 'spec', 'BPF harmonics computed');
add('src_R', 0.1194, 'm', 'lit', 'DJI 9443 carbon replica, 9.4 in diameter (Zawodny et al. 2016, Table 1)');
add('src_rpm', 5400, 'rpm', 'lit', 'broadband spectra of Zawodny et al. 2016 Fig. 11');
add('src_cR75', 0.13, '-', 'lit', 'c/R at 0.75 R of that rotor, read from Zawodny et al. 2016 Fig. 3(b)');
add('src_r', 1.905, 'm', 'lit', 'microphone radius, Zawodny et al. 2016');
add('src_T', 0.472 * 4.44822, 'N', 'lit', 'thrust at 5400 rpm, Zawodny et al. 2016 Fig. 9 (0.472 lb)');
add('cR75', 0.255, '-', 'est', 'Gemfan 2015 c/R at 0.75 R, sim/duct_cfd/bemt.py gemfan_2015()');
add('bb_unc_dB', 6, 'dB', 'est', 'band on the scaled broadband (Reynolds number and blade shape differ)');
add('harm_allow_dB', -10, 'dB re BPF', 'est', 'high case: BPF harmonics 2 to 10 at this level (spoke and duct interaction, Zawodny and Boyd 2020)');
add('ear_elev_deg', atan2d(1.6 - 1.0, 3.0), 'deg', 'calc', 'ear 1.6 m high, aircraft at the 1.0 m ceiling, 3 m standoff');
add('L_bg_oct', 30, 'dB', 'est', 'quiet-room background in each octave band 500 Hz to 4 kHz (floor of the SIL)');
add('room_V', 50, 'm^3', 'est', 'domestic room 5 x 4 x 2.5 m');
add('room_S', 85, 'm^2', 'est', 'its surface');
add('room_T', 0.5, 's', 'est', 'reverberation time of a furnished room');
add('hall_V', 240, 'm^3', 'est', 'larger room 10 x 8 x 3 m');
add('hall_S', 268, 'm^2', 'est', 'its surface');
add('hall_T', 0.8, 's', 'est', 'its reverberation time');

% ------------------------------------------------------------------ body model (ISO/TS 15066:2016 Annex A)
% region: effective spring constant (N/mm), effective mass (kg), quasi-static maximum permissible force (N)
body = {'skull and forehead', 150, 4.4, 130;
        'face',                75, 4.4,  65;
        'chest',               25,  40, 140;
        'abdomen',             10,  40, 110;
        'lower arm and wrist', 40,   2, 160;
        'hand and fingers',    75, 0.6, 140;
        'lower legs',          60,  75, 130};
P.body = cell2struct(body, {'name', 'k', 'm', 'F'}, 2);
for i = 1:size(body, 1)
    rows(end + 1, :) = {['body: ' body{i, 1}], sprintf('%g N/mm, %g kg, %g N', body{i, 2:4}), '', 'lit', ...
        'ISO/TS 15066:2016 Annex A body model, as reproduced by Ghanbarzadeh and Najafi 2023 (arXiv 2311.13814) Table 1', ''}; %#ok<AGROW>
end

% ------------------------------------------------------------------ thresholds (lit)
add('E_faa_cat2', 11 * 1.35582, 'J', 'lit', '14 CFR 107.120(a)(1): injury no worse than a transfer of 11 ft-lb from a rigid object');
add('E_faa_cat3', 25 * 1.35582, 'J', 'lit', '14 CFR 107.125: 25 ft-lb');
add('E_navair', 15 * 1.35582, 'J', 'lit', 'NAVAIR 15 ft-lb, 10 % probability of skull fracture (ASSURE A4 report, section 4.2)');
add('E_c0', 0.5 * 0.250 * 19^2, 'J', 'calc', 'EU class C0 limits, under 250 g and 19 m/s (Reg. (EU) 2019/945 Part 1)');
add('F_skull_min', 8809, 'N', 'lit', 'lowest dynamic skull fracture force, Yoganandan et al. 1995, via ASSURE A4 section 4.8');
add('F_nasal_lo', 450, 'N', 'lit', 'nasal bone, 50 % risk of fracture 450 to 850 N, Cormier et al. 2010');
add('F_nasal_hi', 850, 'N', 'lit', 'same');
add('En_hyphema', 11700, 'J/m^2', 'lit', 'eye, 50 % risk of hyphema, normalised energy (Duma et al. 2012)');
add('En_lens', 17300, 'J/m^2', 'lit', 'eye, 50 % risk of lens damage (Duma et al. 2012)');
add('En_retina', 17979, 'J/m^2', 'lit', 'eye, 50 % risk of retinal damage (Duma et al. 2012)');
add('En_globe', 35519, 'J/m^2', 'lit', 'human eye, 50 % risk of globe rupture, Kennedy et al. 2006 (CI 32018 to 40641)');
add('ED_skin_10pct', 1.7, 'J/cm^2', 'lit', 'skin penetration energy density, under 10 % probability (AFSCOM 91-710, ASSURE A4 Table 31)');
add('ED_skin_rcc', 7.23, 'J/cm^2', 'lit', 'RCC 321-07 penetration threshold with light clothing (ASSURE A4 Table 31)');
add('v_tip_abrasion', 25, 'm/s', 'lit', 'blade tip speed above which minor abrasions occurred (Duma et al. 2021, fetal bovine skin)');
add('v_tip_laceration', 60, 'm/s', 'lit', 'blade tip speed above which minor lacerations occurred (Duma et al. 2021)');
add('HIC_limit', 700, '-', 'lit', 'HIC15 limit of FMVSS 208 (49 CFR 571.208) for the 50th percentile adult male dummy');
add('L_who_indoor', 35, 'dB LAeq,16h', 'lit', 'WHO Guidelines for Community Noise 1999, dwelling indoors, speech and moderate annoyance');
add('L_speech_normal', 60, 'dB(A) at 1 m', 'lit', 'ISO 9921-1:1996 Table 1, normal vocal effort');
add('L_speech_raised', 66, 'dB(A) at 1 m', 'lit', 'same, raised vocal effort');
add('SIL_margin', 10, 'dB', 'lit', 'ISO 9921-1 6.3: speech level minus SIL >= 10 dB for satisfactory communication');
add('tello_LAFmax', 46.1, 'dB(A)', 'lit', 'DJI Tello (80 g) hovering 10 m up, about 10 m horizontally, LAFmax (Hui et al. 2021)');
add('tello_r', sqrt(10^2 + (10 - 1.2)^2), 'm', 'calc', 'slant range of that measurement (microphone 1.2 m high)');
add('mini4_LWA_C0', 74, 'dB(A)', 'lit', 'DJI Mini 4 Pro, C0 variant MT4MFVD, sound power level in the EASA drone register');
add('mini4_LWA_C1', 81, 'dB(A)', 'lit', 'DJI Mini 4 Pro, C1 variant MT4MFVDB, guaranteed sound power level (EASA register)');

P.inputs = cell2table(rows(:, 1:5), 'VariableNames', {'name', 'value', 'unit', 'tag', 'source'});

    function add(name, value, unit, tag, source)
        P.(name) = value;
        rows(end + 1, :) = {name, value, unit, tag, source, ''};
    end
end
