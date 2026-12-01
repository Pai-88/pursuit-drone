function N = pp_noise(P)
%PP_NOISE  Hover noise of PURSUIT-1: Gutin tonal noise plus scaled broadband self-noise, four rotors incoherent.
%   Operating point: each rotor carries a quarter of 110.2 g; rotor speed and torque from the blade-element model
%   of the aero study (sim/duct_cfd/bemt_gf2015.json), interpolated between its 24.25 g and 50 g points on a
%   power law (calc). Spectra in 1/3-octave bands at 1 m, directivity in the vertical plane, sound power, levels
%   against distance in free field and in two rooms, and the speech interference level of ISO 9921-1.

% ------------------------------------------------------------------ operating point at 27.55 g per rotor
J = jsondecode(fileread(fullfile(pp_root(), 'sim', 'duct_cfd', 'bemt_gf2015.json')));
Tg = P.mass_per_rotor_g;
nomb = J.summary.nominal;
[rpm0, Q0, Pw0] = at_thrust(nomb, Tg);
rows = J.rows;
rpmv = zeros(numel(rows), 1); Qv = rpmv; Pwv = rpmv;
for i = 1:numel(rows)
    [rpmv(i), Qv(i), Pwv(i)] = at_thrust(rows(i), Tg);
end
T = Tg * 1e-3 * P.g;
R = P.prop_d_mm / 2e3;
N.op = struct('T_g', Tg, 'T_N', T, 'rpm', rpm0, 'Q', Q0, 'P_shaft', Pw0, 'rpm_range', [min(rpmv) max(rpmv)], ...
              'Q_range', [min(Qv) max(Qv)], 'P_range', [min(Pwv) max(Pwv)], 'bpf', P.B * rpm0 / 60, ...
              'v_tip', rpm0 * pi / 30 * R, 'M_tip', rpm0 * pi / 30 * R / P.c0);

% ------------------------------------------------------------------ bands, angles
k = (-10:13)';
fc = 1000 * 10.^(k / 10);                           % exact base-10 1/3-octave centres, 100 Hz to 20 kHz
fnom = [100 125 160 200 250 315 400 500 630 800 1000 1250 1600 2000 2500 3150 4000 5000 6300 8000 10000 12500 16000 20000]';
fe = [fc * 10^(-0.05), fc * 10^(0.05)];             % band edges
Aw = pp_aweight(fc);
beta = (-90:1:90)';                                 % elevation from the rotor plane, + above
N.fc = fc; N.fnom = fnom; N.Aw = Aw; N.beta = beta;

% ------------------------------------------------------------------ per rotor at 1 m: tones and broadband
nh = P.n_harm;
[pt, ft] = pp_gutin(P.B, rpm0, T, Q0, R, P.Re_frac, P.c0, 1.0, 90 - beta, nh);   % nh x nbeta, Pa rms
N.tone_f = ft; N.tone_p = pt;
[Lbb, N.bb_info] = pp_broadband(P, rpm0, fc, 1.0, beta);                          % nbands x nbeta
% tonal range over the blade-element sweep (pitch, chord and section varied)
ptv = zeros(nh, numel(beta), numel(rows));
for i = 1:numel(rows)
    ptv(:, :, i) = pp_gutin(P.B, rpmv(i), T, Qv(i), R, P.Re_frac, P.c0, 1.0, 90 - beta, nh);
end
bpf_lv = 20 * log10(squeeze(ptv(1, :, :)) / 2e-5);    % nbeta x ncases
N.bpf_L = 20 * log10(pt(1, :)' / 2e-5);
N.bpf_L_range = [min(bpf_lv, [], 2), max(bpf_lv, [], 2)];

% ------------------------------------------------------------------ fold tones into bands, add four rotors
n4 = 10 * log10(4);
fold = @(p) fold_tones(p, ft, fe);                   % nbands x nbeta, Pa^2
I_t = fold(pt);
% high case: tones of the stiffest sweep case plus harmonics 2 to 10 at harm_allow_dB re the BPF (strut and duct
% interaction, not in Gutin); low case: the quietest sweep case and no extra harmonics
[~, ihi] = max(max(bpf_lv, [], 1)); [~, ilo] = min(max(bpf_lv, [], 1));
pt_hi = ptv(:, :, ihi);
for m = 2:10
    pt_hi(m, :) = max(pt_hi(m, :), pt_hi(1, :) * 10^(P.harm_allow_dB / 20));
end
I_t_hi = fold(pt_hi); I_t_lo = fold(ptv(:, :, ilo));
I_b = 10.^(Lbb / 10) * 4e-10;                        % Pa^2
I_b_lo = I_b * 10^(-P.bb_unc_dB / 10); I_b_hi = I_b * 10^(P.bb_unc_dB / 10);
lv = @(I) 10 * log10(I / 4e-10);
N.L_tone = lv(I_t) + n4;                              % four rotors, band levels at 1 m
N.L_bb = lv(I_b) + n4;
N.L_tot = lv(I_t + I_b) + n4;
N.L_tot_lo = lv(I_t_lo + I_b_lo) + n4;
N.L_tot_hi = lv(I_t_hi + I_b_hi) + n4;
oas = @(Lb) 10 * log10(sum(10.^(Lb / 10), 1))';      % overall of band levels, per angle
oaA = @(Lb) 10 * log10(sum(10.^((Lb + Aw) / 10), 1))';
N.OA = oas(N.L_tot); N.OA_A = oaA(N.L_tot);
N.OA_A_tone = oaA(N.L_tone); N.OA_A_bb = oaA(N.L_bb);
N.OA_A_lo = oaA(N.L_tot_lo); N.OA_A_hi = oaA(N.L_tot_hi);
N.OA_tone = oas(N.L_tone); N.OA_bb = oas(N.L_bb);

% ------------------------------------------------------------------ angles of interest
[~, iw] = max(N.OA_A); N.beta_worst = beta(iw);
ie = interp1(beta, (1:numel(beta))', P.ear_elev_deg, 'nearest'); N.beta_ear = beta(ie);
N.i_worst = iw; N.i_ear = ie;
N.i_plane = find(beta == 0); N.i_below45 = find(beta == -45);

% ------------------------------------------------------------------ sound power (integrate over the sphere at 1 m)
wgt = cosd(beta) * deg2rad(1) * 2 * pi;              % solid angle of each 1 deg ring
LW = @(OAb) 10 * log10(sum(10.^(OAb / 10) * 4e-10 / (P.rho * P.c0) .* wgt) / 1e-12);
N.LW = LW(N.OA); N.LWA = LW(N.OA_A); N.LWA_lo = LW(N.OA_A_lo); N.LWA_hi = LW(N.OA_A_hi);
N.LWA_tone = LW(N.OA_A_tone); N.LWA_bb = LW(N.OA_A_bb);

% ------------------------------------------------------------------ levels against distance
r = logspace(log10(0.5), log10(20), 200)';
N.r = r;
ff = @(L1) L1 - 20 * log10(r);                       % free field from the 1 m level
N.Lr_worst = ff(N.OA_A(iw)); N.Lr_worst_lo = ff(N.OA_A_lo(iw)); N.Lr_worst_hi = ff(N.OA_A_hi(iw));
N.Lr_ear = ff(N.OA_A(ie)); N.Lr_ear_lo = ff(N.OA_A_lo(ie)); N.Lr_ear_hi = ff(N.OA_A_hi(ie));
Rroom = room_const(P.room_V, P.room_S, P.room_T);
Rhall = room_const(P.hall_V, P.hall_S, P.hall_T);
N.Rroom = Rroom; N.Rhall = Rhall;
add = @(a, b) 10 * log10(10.^(a / 10) + 10.^(b / 10));
N.Lrev_room = N.LWA + 10 * log10(4 / Rroom);
N.Lrev_hall = N.LWA + 10 * log10(4 / Rhall);
N.Lr_room = add(N.Lr_ear, N.Lrev_room);
N.Lr_hall = add(N.Lr_ear, N.Lrev_hall);
N.Lr_room_lo = add(N.Lr_ear_lo, N.LWA_lo + 10 * log10(4 / Rroom));
N.Lr_room_hi = add(N.Lr_ear_hi, N.LWA_hi + 10 * log10(4 / Rroom));
d = [1 3 5];
for j = 1:3
    N.at(j).r = d(j);
    N.at(j).worst_A = N.OA_A(iw) - 20 * log10(d(j));
    N.at(j).worst_A_band = [N.OA_A_lo(iw), N.OA_A_hi(iw)] - 20 * log10(d(j));
    N.at(j).worst_Z = N.OA(iw) - 20 * log10(d(j));
    N.at(j).ear_A = N.OA_A(ie) - 20 * log10(d(j));
    N.at(j).ear_A_band = [N.OA_A_lo(ie), N.OA_A_hi(ie)] - 20 * log10(d(j));
    N.at(j).plane_A = N.OA_A(N.i_plane) - 20 * log10(d(j));
    N.at(j).room_A = add(N.at(j).ear_A, N.Lrev_room);
    N.at(j).hall_A = add(N.at(j).ear_A, N.Lrev_hall);
end

% ------------------------------------------------------------------ speech interference level, ISO 9921-1 5.6
% arithmetic mean of the octave levels 500 Hz to 4 kHz at the listener; each octave floored at a quiet-room
% background (est). Room: direct field toward the ear plus the diffuse field of each band's sound power.
W_b = sum(10.^(N.L_tot / 10) * 4e-10 / (P.rho * P.c0) .* wgt', 2);          % W per band, four rotors
N.LW_band = 10 * log10(W_b / 1e-12);
oct = {[400 500 630], [800 1000 1250], [1600 2000 2500], [3150 4000 5000]};
octL = @(Lb) cellfun(@(o) 10 * log10(sum(10.^(Lb(ismember(fnom, o)) / 10)) + 10^(P.L_bg_oct / 10)), oct)';
sil = @(Lb) mean(octL(Lb));
Ldir = @(rr) N.L_tot(:, ie) - 20 * log10(rr);
Lroom = @(rr, Rc) 10 * log10(10.^(Ldir(rr) / 10) + 10.^((N.LW_band + 10 * log10(4 / Rc)) / 10));
N.oct_ear_1m = octL(Ldir(1));
N.SIL = struct('ff_1m', sil(Ldir(1)), 'ff_3m', sil(Ldir(3)), 'room_3m', sil(Lroom(3, Rroom)), ...
               'hall_3m', sil(Lroom(3, Rhall)), 'background', sil(-Inf(size(fnom))));
N.SIL_LA8 = struct('ff_1m', N.at(1).ear_A - 8, 'ff_3m', N.at(2).ear_A - 8, 'room_3m', N.at(2).room_A - 8, ...
                   'hall_3m', N.at(2).hall_A - 8);

% ------------------------------------------------------------------ check of the Gutin implementation
% the 0.24 m rotor of Zawodny et al. 2016 at 5400 rpm, 2.10 N; torque from a figure of merit of 0.5 (est)
Ts = P.src_T; As = pi * P.src_R^2; Oms = P.src_rpm * pi / 30;
Qs = (Ts^1.5 / sqrt(2 * P.rho * As) / 0.5) / Oms;
bs = [45 22.5 0 -22.5 -45];
ps = pp_gutin(2, P.src_rpm, Ts, Qs, P.src_R, P.Re_frac, P.c0, P.src_r, 90 - bs, 1);
N.check = struct('beta', bs, 'gutin_dB', 20 * log10(ps / 2e-5), 'measured_dB', [41.3 46.6 49.4 50.1 47.6], 'Q', Qs);

% ------------------------------------------------------------------ comparators
N.tello_1m = P.tello_LAFmax + 20 * log10(P.tello_r);   % LAFmax brought to 1 m by spherical spreading
N.mini4_1m_C0 = P.mini4_LWA_C0 - 10 * log10(4 * pi);   % free field, 1 m, from the declared sound power
N.mini4_1m_C1 = P.mini4_LWA_C1 - 10 * log10(4 * pi);
end

% ====================================================================== helpers
function [rpm, Q, Pw] = at_thrust(rec, Tg)
% rotor speed, torque and shaft power at Tg grams, power law through the 24.25 g and 50 g points
T1 = 24.25; T2 = 50;
a = log(rec.v50.rpm / rec.hover.rpm) / log(T2 / T1);
b = log(rec.v50.Q / rec.hover.Q) / log(T2 / T1);
c = log(rec.v50.P / rec.hover.P) / log(T2 / T1);
rpm = rec.hover.rpm * (Tg / T1)^a;
Q = rec.hover.Q * (Tg / T1)^b;
Pw = rec.hover.P * (Tg / T1)^c;
end

function I = fold_tones(p, ft, fe)
% mean-square pressure of the tones falling in each band (rows of fe), per angle (columns of p)
I = zeros(size(fe, 1), size(p, 2));
for k = 1:size(fe, 1)
    sel = ft >= fe(k, 1) & ft < fe(k, 2);
    if any(sel), I(k, :) = sum(p(sel, :).^2, 1); end
end
end

function R = room_const(V, S, T)
% room constant from Sabine's absorption area
A = 0.161 * V / T;
alpha = A / S;
R = A / (1 - alpha);
end
