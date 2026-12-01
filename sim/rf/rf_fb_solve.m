function R = rf_fb_solve(resume)
%   RF_FB_SOLVE(true) keeps the runs already in out_fb/rf_fb_solve_partial.mat whose mesh is unchanged (same name
%   and triangle count) and solves only the rest.
if nargin < 1, resume = false; end
%RF_FB_SOLVE  Method-of-moments solves of the ELRS receiver antenna in the final build (Antenna Toolbox).
%   Checks first: a half-wave strip dipole through this study's STL route against the toolbox's catalog dipole, and
%   the board-edge junction feed against the toolbox's own mesher (rf_fb_check). Then each antenna case with and without the
%   packs: impedance across the ELRS band, gain over the sphere (total and vertical polarisation), the worst gain over
%   360 deg of heading at the elevation of the radio for each study distance. Mesh convergence: the cases with packs
%   again at 1.5 x the mesh density. Writes out_fb/rf_fb_solve.mat and out_fb/rf_fb_gains.csv.

S = rf_fb_inputs();
f0 = S.f0; lam = physconst('LightSpeed')/f0;
mm = @(z) sprintf('%.1f %+.1fj', real(z), imag(z));

% ------------------------------------------------------------------------- checks ----
L = 0.47*lam; w = 0.6e-3;
ref = dipole('Length', L, 'Width', w);
Zr = impedance(ref, f0); Dr = pattern(ref, f0, 0, 0);
n = 40; zz = linspace(-L/2, L/2, n+1).';
P = [-w/2*ones(n+1,1), zeros(n+1,1), zz; w/2*ones(n+1,1), zeros(n+1,1), zz];
T = zeros(2*n,3);
for k = 1:n
    T(2*k-1,:) = [k, n+1+k, n+2+k]; T(2*k,:) = [k, n+2+k, k+1];
end
fn = fullfile(S.modeldir, 'check_dipole.stl'); stlwrite(triangulation(T, P), fn);
a1 = customAntennaStl('FileName', fn, 'Units', 'm', 'UseFileAsMesh', 1); createFeed(a1, [0 0 0], 1);
Z1 = impedance(a1, f0); D1 = pattern(a1, f0, 0, 0);
V.dipole = struct('Z_catalog', Zr, 'Z_mesh', Z1, 'D_catalog', Dr, 'D_mesh', D1);
fprintf('check dipole 0.47 lambda: catalog Z %s ohm, D %.2f dBi; this route Z %s ohm, D %.2f dBi\n', mm(Zr), Dr, mm(Z1), D1);

V.edgefeed = rf_fb_check();        % the board-edge junction feed against the toolbox's own mesher

% -------------------------------------------------------------------------- cases ----
runs = {'up', 1, 1; 'lie', 1, 1; 'up', 0, 1; 'lie', 0, 1; 'mast', 1, 1; 'up', 1, 1.5; 'lie', 1, 1.5};
azv = -180:5:180; elv = -90:5:90; azf = -180:2:180;   % far field is the slow step: 5 deg sphere, 2 deg heading
R = struct([]);
Rp = struct([]); fpart = fullfile(S.resdir, 'rf_fb_solve_partial.mat');
if resume && isfile(fpart), q = load(fpart); Rp = q.R; end
for r = 1:size(runs,1)
    [wc, pk, rf] = runs{r,:};
    name = sprintf('fb_%s_%s_r%s', wc, ternary(pk, 'packs', 'nopacks'), strrep(num2str(rf), '.', 'p'));
    M = rf_fb_mesh(S, wc, pk, rf, name);
    if ~isempty(Rp)
        j = find(strcmp({Rp.name}, name) & [Rp.ntri] == size(M.T,1), 1);
        if ~isempty(j)
            if isempty(R), R = Rp(j); else, R(r) = Rp(j); end
            fprintf('%-26s %5d tris  kept from the partial file (same mesh)\n', name, R(r).ntri);
            continue;
        end
    end
    ant = customAntennaStl('FileName', M.stl, 'Units', 'm', 'UseFileAsMesh', 1);
    createFeed(ant, M.feed*1e-3, 1);
    t0 = tic;
    if rf == 1, fz = S.fband; else, fz = f0; end
    Z = impedance(ant, fz);
    Z0 = Z(fz == f0);
    ml = mismatch_db(Z0, S.z0);
    tz = toc(t0);
    if rf == 1
        D = pattern(ant, f0, azv, elv);
        Dv = pattern(ant, f0, azv, elv, 'Polarization', 'V');
    else
        D = NaN(numel(elv), numel(azv)); Dv = D;          % convergence runs: impedance and the heading cuts only
    end
    Gw = zeros(1, numel(S.dist)); Gwv = Gw; azw = Gw; azwv = Gw; Gnose = Gw; Gside = Gw; Gtail = Gw;
    for k = 1:numel(S.dist)
        g = pattern(ant, f0, azf, S.el_pilot(k)); g = g(:).';
        gv = pattern(ant, f0, azf, S.el_pilot(k), 'Polarization', 'V'); gv = gv(:).';
        [Gw(k), i1] = min(g); azw(k) = azf(i1);
        [Gwv(k), i2] = min(gv); azwv(k) = azf(i2);
        Gnose(k) = g(azf == 0); Gside(k) = min(g(azf == 90), g(azf == -90)); Gtail(k) = g(azf == 180);
    end
    [pkD, ipk] = max(D(:)); [ie, ia] = ind2sub(size(D), ipk);
    R(r).case = wc; R(r).packs = pk; R(r).refine = rf; R(r).name = name; %#ok<*AGROW>
    R(r).ntri = size(M.T,1); R(r).feed = M.feed; R(r).poly = M.poly; R(r).stl = M.stl;
    R(r).fz = fz; R(r).Z = Z; R(r).Z0 = Z0; R(r).mismatch_db = ml;
    R(r).mismatch_band = arrayfun(@(z) mismatch_db(z, S.z0), Z);
    R(r).azv = azv; R(r).elv = elv; R(r).D = D; R(r).Dv = Dv;
    R(r).peak = pkD; R(r).peak_az = azv(ia); R(r).peak_el = elv(ie);
    R(r).Gw = Gw; R(r).azw = azw; R(r).Gwv = Gwv; R(r).azwv = azwv;
    R(r).Gnose = Gnose; R(r).Gside = Gside; R(r).Gtail = Gtail;
    R(r).RGw = Gw - ml; R(r).RGwv = Gwv - ml;
    R(r).t = toc(t0); R(r).t_solve = tz;
    fprintf(['%-26s %5d tris  Z %s ohm  mismatch %.2f dB  peak %.2f dBi at az %d el %d  ' ...
        'worst at 10 m: %.2f dBi (az %d), vertical %.2f dBi (az %d)  (solve %.0f s, all %.0f s)\n'], name, R(r).ntri, mm(Z0), ml, ...
        pkD, R(r).peak_az, R(r).peak_el, Gw(3), azw(3), Gwv(3), azwv(3), tz, R(r).t);
    save(fullfile(S.resdir, 'rf_fb_solve_partial.mat'), 'R', 'V');
end
save(fullfile(S.resdir, 'rf_fb_solve.mat'), 'R', 'V', 'S');

fid = fopen(fullfile(S.resdir, 'rf_fb_gains.csv'), 'w');
fprintf(fid, 'case,packs,refine,ntri,f_ghz,z_re,z_im,mismatch_db,dist_m,el_deg,worst_gain_dbi,worst_az_deg,worst_v_dbi,worst_v_az_deg,realized_worst_dbi,realized_worst_v_dbi,nose_dbi,side_dbi,tail_dbi\n');
for r = 1:numel(R)
    for k = 1:numel(S.dist)
        fprintf(fid, '%s,%d,%g,%d,%.4f,%.2f,%.2f,%.2f,%g,%.2f,%.2f,%d,%.2f,%d,%.2f,%.2f,%.2f,%.2f,%.2f\n', R(r).case, R(r).packs, ...
            R(r).refine, R(r).ntri, f0/1e9, real(R(r).Z0), imag(R(r).Z0), R(r).mismatch_db, S.dist(k), S.el_pilot(k), ...
            R(r).Gw(k), R(r).azw(k), R(r).Gwv(k), R(r).azwv(k), R(r).RGw(k), R(r).RGwv(k), R(r).Gnose(k), R(r).Gside(k), R(r).Gtail(k));
    end
end
fclose(fid);
end

function s = ternary(c, a, b)
if c, s = a; else, s = b; end
end

function m = mismatch_db(Z, z0)
g = (Z - z0)./(Z + z0);
m = -10*log10(1 - abs(g).^2);
end
