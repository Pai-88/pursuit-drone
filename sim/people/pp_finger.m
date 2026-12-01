function F = pp_finger(P, G)
%PP_FINGER  Can a test finger reach a spinning blade through the lip-duct guard? Geometry from the CAD section.
%   Test finger: IEC 61032 test probe B, 12 mm diameter, 80 mm long, jointed, pushed with 10 N (IP2X).
%   Openings are also scored against ISO 13857:2019 Table 4 (reaching through regular openings, age 14 and over).

d = P.probe_d_mm;

% ------------------------------------------------------------------ from above: the inlet of the duct
F.top.bore = G.throat_d;                                   % narrowest diameter above the blade
F.top.inlet = G.top_d;                                     % at the top of the bellmouth
F.top.lip_to_blade = G.top - G.zp;                         % lip top to the blade plane
F.top.lip_to_band = G.top - G.band(2);                     % lip top to the blade envelope
F.top.side_clear = (G.throat_d - d) / 2;                   % room either side of a centred finger
F.top.reaches = d < G.throat_d;
F.top.iso_required = iso13857_round(G.throat_d);
F.top.iso_actual = F.top.lip_to_blade;

% ------------------------------------------------------------------ from below: between pod, spokes and wall
% three spokes 120 deg apart (the keel lies on one of them); largest circle clear of the pod, the wall and a spoke
a = deg2rad(60);                                           % half the sector between two spokes
rho_pw = (G.Ri - G.pod_r) / 2;                             % touching pod and wall
dctr = G.pod_r + rho_pw;
rho_sp = dctr * sin(a) - G.spoke(4) / 2;                   % distance from that centre to a spoke face
F.bot.circle_d = 2 * min(rho_pw, rho_sp);
F.bot.bed_to_band = G.band(1);                             % underside to the blade envelope
F.bot.keel_to_band = G.band(1) - P.keel_h_mm;              % top of the keel to the blade envelope
F.bot.spoke_to_band = G.band(1) - P.fin_h_mm;
F.bot.reaches = d < F.bot.circle_d;
F.bot.iso_required = iso13857_round(F.bot.circle_d);
F.bot.iso_actual = G.band(1);

% ------------------------------------------------------------------ from the side: the wall
F.side.wall_to_tip = G.Ro - G.Rp;                          % outside of the wall to the blade tip (nominal)
F.side.reaches = false;
F.side.push_close = P.probe_force * [P.gapclose_lo, P.gapclose_hi];          % mm the gap closes at 10 N
F.side.blade_hits_wall_nominal = P.probe_force * P.gapclose_hi >= P.gap_nom;
F.side.F_hit = [P.F_strike_worst_lo, P.F_strike_nom_lo];                     % N, worst-case and nominal gap

% ------------------------------------------------------------------ diamond openings below the blade
s = G.dia_side;                                            % side of the square opening, mm
F.dia.side = s; F.dia.diag = 2 * G.dia_half;
pen = @(R) R - sqrt(R^2 - (s / 2)^2);                       % depth a sphere of radius R sinks into the opening
F.dia.pen_R4 = pen(P.probe_tip_r_mm);
F.dia.pen_R6 = pen(d / 2);
F.dia.wall = G.w;
F.dia.finger_passes = F.dia.pen_R4 >= G.w;
% nearest blade point (bottom of the envelope at the tip) to the top corner of the opening on the outer face
F.dia.to_blade = hypot(G.Ro - G.Rp, G.band(1) - G.dia_hi);
F.dia.iso_required = 2;                                    % e <= 4 mm, square: 2 mm
% a 2.5 mm rod (test probe C) through the centre of a diamond, tilted upward as steeply as the opening allows.
% In the plane of the opening the tilted rod is an ellipse, semi-axes rho (across) and rho / cos(phi) (up), whose
% centre moves (w/2) tan(phi) up or down at the two faces; it fits the square-diamond |y| + |z| <= h while
% sqrt(rho^2 + (rho / cos(phi))^2) + (w/2) tan(phi) <= h.
zc = (G.dia_lo + G.dia_hi) / 2; h = G.dia_half;
rodfit = @(d, p) sqrt((d / 2)^2 + (d / 2 / cos(p))^2) + (G.w / 2) * tan(p) - h;
rodreach = @(d, p) G.Ri + G.w / 2 - (G.band(1) - zc - d / 2 / cos(p)) / tan(p);   % radius where its top meets the envelope
dr = P.rod_d_mm;
phi = fzero(@(p) rodfit(dr, p), [0.01, 1.4]);
F.rod.phi_deg = rad2deg(phi);
F.rod.r_at_band = rodreach(dr, phi);
F.rod.reaches = F.rod.r_at_band < G.Rp;
% thickest rod that still reaches the blade envelope inside the tip radius
dd = 0.1:0.05:2 * h / sqrt(2);
ok = false(size(dd));
for i = 1:numel(dd)
    if rodfit(dd(i), 0) < 0
        p = fzero(@(q) rodfit(dd(i), q), [0, 1.4]);
        ok(i) = rodreach(dd(i), p) < G.Rp;
    end
end
F.rod.max_d_reaching = max([0, dd(ok)]);
end

function s = iso13857_round(e)
% ISO 13857:2019 Table 4, round openings, persons aged 14 and over: required safety distance s_r (mm)
edges = [4 6 8 10 12 20 30 40 120];
sr = [2 5 5 20 80 120 120 120 850];
k = find(e <= edges, 1);
if isempty(k), s = Inf; else, s = sr(k); end
end
