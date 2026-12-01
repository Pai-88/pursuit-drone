function g = th_geometry(p)
%TH_GEOMETRY  Cell, canopy and saddle geometry for the thermal network.
%   g = th_geometry(p)   p from th_params; lengths in metres.
%
%   Read only from cad/frame_b/params.json and cad/frame_b/out/checks_canopy.json,
%   so the model follows the CAD. The section is rebuilt the way canopy.py does:
%   straight flanks from the skirt to the shoulder, a roof at canopy_roof_deg
%   tangent to the strap clearance circle, a rounded ridge.
%
%   The 0.6 mm wall spreads heat sideways over about 1.3 mm only
%   (sqrt(k t / h) with k = 0.13, t = 0.6 mm, h = 45), so one isothermal shell
%   node would overstate the cooling. The shell is cut into strips along the
%   section perimeter instead; each strip faces the cell across its own air gap.
%   Both sides of the canopy are identical and are lumped strip by strip.

persistent P K
if isempty(P)
    root = th_root();
    P = jsondecode(fileread(fullfile(root, 'cad', 'frame_b', 'params.json')));
    K = jsondecode(fileread(fullfile(root, 'cad', 'frame_b', 'out', 'checks_canopy.json')));
end
mm = 1e-3;

rc  = P.batt_w / 2 * mm;                         % cell radius
Lc  = P.cell_l * mm;                             % cell length
clr = p.canopy_clear_mm * mm;                    % flank clearance
Wi  = rc + clr;                                  % inner half width at the flanks
tw  = P.canopy_wall * mm;
th  = deg2rad(P.canopy_roof_deg);
zseat = (P.plate_t + P.standoff_h + P.aio_stack_h) * mm;   % cell underside
z0  = zseat + rc;                                % cell axis height
zsk = P.canopy_skirt_z * mm;                     % skirt plane
zap = z0 + (Wi + P.strap_t * mm) / cos(th);      % sharp inner apex
zsh = zap - Wi * tan(th);                        % shoulder
Rap = P.canopy_apex_r_in * mm;                   % ridge fillet
zcap = zap - Rap / cos(th);
xfil = Rap * sin(th);                            % fillet ends here

gf   = @(z) Wi - sqrt(rc^2 - (z - z0).^2);                         % flank gap
zin  = @(x) (abs(x) <= xfil) .* (zcap + sqrt(max(Rap^2 - x.^2, 0))) ...
          + (abs(x) >  xfil) .* (zap - abs(x) * tan(th));          % inner roof height
gr   = @(x) hypot(x, zin(x) - z0) - rc;                            % roof gap
dsdx = @(x) (abs(x) <= xfil) .* (Rap ./ sqrt(max(Rap^2 - x.^2, eps))) ...
          + (abs(x) >  xfil) .* (1 / cos(th));                     % wall length per x
corr = @(gg) (rc + gg / 2) ./ (rc + gg);          % mean-area factor for a curved gap
vis  = @(gg) rc ./ (rc + gg);                     % cell-side area per wall area

% ------------------------------------------------------- open flank windows --
% The strap notch (strap_w + 0.6 wide) is open from the skirt to notch_top_z on
% both flanks; the strap fills the top 2 mm of it (est). A design change can
% lengthen the open part (p.window_len_mm).
wn = (P.strap_w + 0.6) * mm;
if ~isnan(p.window_len_mm), wn = p.window_len_mm * mm; end
znotch = K.strap.notch_top_z * mm;
zcross = znotch - 2.0 * mm;

% ---------------------------------------------------------------- the strips --
nf = p.n_flank; nr = p.n_roof;
wroof = p.roof_open_len_mm * mm;                 % roof windows (design change), not the ridge
nridge = max(1, round(nr / 4));                  % strips under the 4 mm LED strip
zf = linspace(zsk, zsh, nf + 1);
xr = linspace(Wi, 0, nr + 1);
ns = nf + nr;
w = zeros(ns, 1); Sc = w; Sr = w; Le = w; gmean = w; gmin = w;
for j = 1:nf
    a = zf(j); b = zf(j + 1);
    w(j)  = b - a;
    Sc(j) = integral(@(z) corr(gf(z)) ./ gf(z), a, b);
    Sr(j) = integral(@(z) vis(gf(z)), a, b);
    gmean(j) = w(j) / integral(@(z) 1 ./ gf(z), a, b);
    gmin(j)  = min(gf(linspace(a, b, 41)));
    Le(j) = Lc - wn * ((a + b) / 2 < znotch);
end
for j = 1:nr
    a = xr(j + 1); b = xr(j);                    % a < b
    i = nf + j;
    w(i)  = integral(dsdx, a, b);
    Sc(i) = integral(@(x) corr(gr(x)) ./ gr(x) .* dsdx(x), a, b);
    Sr(i) = integral(@(x) vis(gr(x)) .* dsdx(x), a, b);
    gmean(i) = w(i) / integral(@(x) dsdx(x) ./ gr(x), a, b);
    gmin(i)  = min(gr(linspace(a, b, 41)));
    Le(i) = Lc - wroof * (j <= nr - nridge);
end
g.ns = ns; g.nf = nf; g.nr = nr;
g.w = w; g.gmean = gmean; g.gmin = gmin; g.Le = Le;
g.A     = 2 * w .* Le;             % wall area of each strip, both sides, m2
g.Scond = 2 * Le .* Sc;            % conduction shape factor, m: G = k_air * Scond
g.Arad  = 2 * Le .* Sr;            % cell-side area for radiation, m2
g.dcc   = (w(1:end-1) + w(2:end)) / 2;                       % strip centre spacing
g.Llat  = 2 * min(Le(1:end-1), Le(2:end));                   % lateral path width
g.tw = tw;
[~, g.i_equator] = min(gmin);                                % hottest flank strip
[~, kt] = min(gmin(nf+1:end)); g.i_tangent = nf + kt;        % roof strip nearest the cell
g.i_ridge = ns - nridge + 1:ns;                              % strips under the LED strip
g.A_roofwin = 2 * wroof * sum(Sr(nf + 1:ns - nridge));       % cell area seen through roof windows

% ------------------------------------------------------------ ends and domes --
Y1   = (P.cell_len_caps / 2 + P.canopy_end_clear) * mm;      % straight body half length
Pin  = 2 * ((zsh - zsk) + Wi / cos(th));                     % inner perimeter
Ld   = P.canopy_dome_len * mm;
g.A_d   = Pin * (2 * Y1 - Lc) + 2 * 0.75 * Pin * Ld;         % wall beyond the cell ends
g.A_end = 2 * pi * rc^2;                                     % the two cell end faces
gapend  = @(r) (Y1 - Lc / 2) + (Ld - P.canopy_dome_tip_wall * mm) ...
               * sqrt(max(1 - (r / Wi).^2, 0));              % end face to dome
g.g_end = rc^2 / integral(@(r) 2 * r ./ gapend(r), 0, rc);   % area-weighted harmonic mean
g.A_shell = sum(2 * w * Lc) + g.A_d;                         % for the mass split
g.m_canopy = K.mass_g.canopy_total_g * 1e-3;                 % kg (CAD)

% --------------------------------------------------- cell surface in the open --
arcwin = rc * (asin((zcross - z0) / rc) - asin((zsk - z0) / rc));
g.A_notch = 2 * arcwin * wn + g.A_roofwin;                   % cell surface seen through the windows
arcbot = 2 * rc * acos((z0 - zsk) / rc);                     % cell arc below the skirt plane
g.A_cbot = arcbot * Lc;
ao = P.aio_outline * mm;
g.A_cb = arcbot * ao;              g.g_cb = 3.0 * mm;        % cell underside to the board (est gap)
g.A_cf = arcbot * (Lc - ao);       g.g_cf = zseat - P.plate_t * mm + 0.45 * mm;   % to the plate
g.A_lat = 2 * pi * rc * Lc;                                  % whole lateral area
g.A_c_open = g.A_lat - g.A_cbot + g.A_end;                   % cell area with no canopy fitted

% --------------------------------------------------------------------- saddles --
% frame.py: two walls 14.0 x 1.2 mm at y = +-latch_y, cut to the cell radius,
% wrapping saddle_wrap up the cell.
sw = 14.0 * mm; st = 1.2 * mm;
half = min(acos((rc - P.saddle_wrap * mm) / rc), asin(sw / 2 / rc));
g.A_saddle = 2 * (2 * half * rc) * st;                       % both contact arcs
g.sad_Ax = sw * st; g.sad_P = 2 * (sw + st); g.sad_L = zseat - P.plate_t * mm;
g.m_saddle = 2 * sw * st * 5 * mm * P.rho * 1e3;             % top 5 mm of both walls, kg

% ------------------------------------------------------------------ frame core --
g.A_brd   = ao^2;                                            % flight board face
g.g_bf    = P.standoff_h * mm;                               % board underside to plate
g.A_f_top = P.core_x * P.core_y * mm^2 - ao^2;               % plate top outside the board
g.A_f_ext = 0.75 * P.core_x * P.core_y * mm^2;               % plate underside less cut-outs (est)
g.m_frame = 4.0e-3;                                          % kg of PLA in the core plate (est)
g.V_air   = 18e-6;                                           % m3 of air under the canopy (est)

g.rc = rc; g.Lc = Lc; g.Wi = Wi; g.z0 = z0; g.zsk = zsk; g.zsh = zsh; g.zap = zap;
g.wn = wn; g.Pin = Pin;
end
