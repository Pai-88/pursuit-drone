function G = pp_guard_section(P)
%PP_GUARD_SECTION  Lip-duct guard section in (r, z), mm, as cad/frame_b/frame.py builds it.
%   A line-for-line port of sim/duct_cfd/guard_profiles.py section("lip", gap, rl=..., throat_above=...) with the
%   frame's parameters (cad/frame_b/params.json): z is up from the bed (underside of the plate), r from the motor
%   axis. Also returns the section cut through a diamond opening (the wall missing between the diamond band).

gap = P.gap_nom;
Rp = P.prop_d_mm / 2;
Ri = Rp + gap;
w = P.wall_mm; T = P.plate_t_mm; FL = P.flange_mm;
zp = T + P.motor_seat_h_mm + P.prop_above_seat_mm;
rl = P.lip_r_mm;
z1 = zp + P.throat_above_mm;
top = z1 + rl;
nose = 0.5;

pts = [Ri, 0; Ri, z1];
a = arcpts(Ri + rl, z1, rl, 180, 90); pts = [pts; a(2:end, :)];          % bellmouth up to the flat top
pts = [pts; Ri + rl + 0.3, top];
a = arcpts(Ri + rl + 0.3, top - nose, nose, 90, 0); pts = [pts; a(2:end, :)];   % rounded nose
r_n = Ri + rl + 0.3 + nose; z_n = top - nose;
z_c = z_n - (r_n - (Ri + w));                                            % 45 deg chamfer to the wall outside
pts = [pts; Ri + w, z_c; Ri + w, T; Ri + w + FL, T; Ri + w + FL, 0];

G.poly = pts;
G.Rp = Rp; G.Ri = Ri; G.Ro = Ri + w; G.zp = zp; G.z1 = z1; G.top = top; G.r_nose = r_n; G.z_nose = z_n;
G.z_chamfer = z_c; G.T = T; G.FL = FL; G.w = w;
G.throat_d = 2 * Ri; G.top_d = 2 * (Ri + rl); G.od = 2 * r_n;

% diamond band through the wall (frame.py diamond_cuts): 18 square diamonds, 45 deg sides
G.dia_lo = P.dia_lo_mm; G.dia_hi = zp - P.dia_below_prop_mm;
G.dia_half = min(P.dia_half_mm, (G.dia_hi - G.dia_lo) / 2);
G.dia_side = 2 * G.dia_half / sqrt(2);          % side of the square opening (its inscribed circle diameter)
G.dia_n = 18;
% section through a diamond's centre: the wall is open from dia_lo to dia_hi
k = find(pts(:, 1) == Ri + w & pts(:, 2) == z_c, 1);
upper = [Ri, G.dia_hi; pts(2:k, :); Ri + w, G.dia_hi];
lower = [Ri, 0; Ri, G.dia_lo; Ri + w, G.dia_lo; Ri + w, T; Ri + w + FL, T; Ri + w + FL, 0];
G.upper = upper; G.lower = lower;

% blade band, motor, pod, spokes and keel (frame.py, params.json)
G.band = [zp - P.prop_band_mm, zp + P.prop_band_mm];
G.bell = [P.bell_d_mm / 2, T, T + P.bell_h_mm];             % radius, bottom, top
G.pod_r = P.pod_d_mm / 2;
G.spoke = [P.pod_d_mm / 2 - 0.8, Ri + 0.3, P.fin_h_mm, P.fin_w_mm];
G.keel = [8.0, 0; 8.0, P.fin_h_mm; 11.0, P.keel_h_mm; Ri + 0.3, P.keel_h_mm; Ri + 0.3, 0];
end

function p = arcpts(cx, cz, r, a0, a1)
% 17 points of an arc from a0 to a1 (deg), as guard_profiles.arc(n=16)
a = deg2rad(a0 + (a1 - a0) * (0:16)' / 16);
p = [cx + r * cos(a), cz + r * sin(a)];
end
