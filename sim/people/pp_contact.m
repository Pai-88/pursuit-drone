function C = pp_contact(P, v, kind, region, kguard)
%PP_CONTACT  Peak contact force, duration, pressure and head acceleration of the aircraft striking a body region.
%   C = pp_contact(P, v, kind, region)   v: relative speed (m/s, vector); kind: 'guard' (horizontal, the PLA guard
%   ring meets the body first) or 'foot' (vertical, one flat 4 mm foot first); region: name in P.body.
%   kguard (optional, N/mm) overrides the nominal guard stiffness.
%
%   Model (calc): two linear springs in series, the aircraft's (guard ring from the FE squeeze case, or one foot
%   from the FE landing case) and the body region's (ISO/TS 15066 effective spring constant), driven by the reduced
%   mass of the aircraft and the body region. Undamped, so the peaks are upper values for this spring pair:
%       F = v sqrt(mu k),  duration pi sqrt(mu / k),  k = 1 / (1/k_aircraft + 1/k_body).
%   The aircraft spring holds only up to its strength (est: FE stress at 10 N scaled to the across-layer strength
%   of printed PLA); above it the guard or the plate cracks. The rigid bound replaces the aircraft spring by a
%   rigid part (the motor and frame behind a broken guard): F = v sqrt(mu k_body).

if nargin < 5, kguard = P.k_guard; end
b = P.body(strcmp({P.body.name}, region));
mu = 1 / (1 / P.m + 1 / b.m);                       % kg
kb = b.k * 1e3;                                     % N/m
switch kind
    case 'guard'
        ka = kguard * 1e3;
        Fstr = 10 * [P.sig_pla_lo / P.sig_guard10_hi, P.sig_pla_hi / P.sig_guard10_lo];   % N, crack band
        A = [P.A_guard_lo_mm2, P.A_guard_hi_mm2] * 1e-6;                                  % m^2
        Aeye = P.A_lip_eye_mm2 * 1e-6;
    case 'foot'
        ka = P.k_foot * 1e3;
        Fstr = 10 * [P.sig_pla_lo, P.sig_pla_hi] / P.sig_foot10;
        A = pi / 4 * (P.foot_d_mm * 1e-3)^2 * [1 1];
        Aeye = A(1);
    otherwise
        error('pp_contact:kind', 'kind is guard or foot');
end
ks = 1 / (1 / ka + 1 / kb);
v = v(:)';
C.region = b.name; C.kind = kind; C.v = v; C.mu = mu; C.k_series = ks / 1e3; C.k_body = b.k; C.F_pain = b.F;
C.F_el = v * sqrt(mu * ks);                         % N, aircraft spring and body in series
C.T_el = pi * sqrt(mu / ks);                        % s
C.F_rigid = v * sqrt(mu * kb);                      % N, rigid bound
C.T_rigid = pi * sqrt(mu / kb);
C.F_strength = Fstr;
C.v_strength = Fstr / sqrt(mu * ks);                % speeds at which the aircraft spring reaches its strength
C.E_capacity = Fstr.^2 / (2 * ks);                  % J stored at the strength
C.KE = 0.5 * P.m * v.^2;                            % J, the aircraft's own kinetic energy (the FAA measure)
C.KE_rel = 0.5 * mu * v.^2;                         % J, energy of the relative motion
C.p_aircraft = P.m * v;                             % kg m/s
C.pressure_el = C.F_el(:) ./ A / 1e6;               % MPa, rows = speeds, columns = small and large patch
C.pressure_rigid = C.F_rigid(:) ./ A / 1e6;
C.energy_density = C.KE_rel(:) ./ (A * 1e4);        % J/cm^2
C.En_eye = C.KE_rel / Aeye;                         % J/m^2, normalised energy if this feature meets an eye
C.A = A; C.A_eye = Aeye;
% speeds at which the guard pushes the blade into its own wall (guard only)
if strcmp(kind, 'guard')
    C.F_strike = [P.F_strike_worst_lo, P.F_strike_nom_hi];
    C.v_strike = C.F_strike / sqrt(mu * ks);
end
% head acceleration and HIC15 of the rigid-bound pulse (head regions only)
C.HIC_rigid = NaN(size(v)); C.a_head_g = NaN(size(v));
if any(strcmp(region, {'skull and forehead', 'face'}))
    for i = 1:numel(v)
        [C.HIC_rigid(i), C.a_head_g(i)] = hic_halfsine(C.F_rigid(i), C.T_rigid, b.m, P.g);
    end
end
end

function [hic, apk] = hic_halfsine(Fpk, T, mh, g)
% HIC15 of a half-sine force pulse acting on a head of mass mh (acceleration in g, time in s)
t = linspace(0, T, 801);
a = Fpk * sin(pi * t / T) / mh / g;
apk = max(a);
ca = cumtrapz(t, a);
hic = 0;
for i = 1:numel(t) - 1
    j = i + 1:numel(t);
    dt = t(j) - t(i);
    j = j(dt <= 0.015); dt = t(j) - t(i);
    h = dt .* ((ca(j) - ca(i)) ./ dt).^2.5;
    hic = max([hic, h]);
end
end
