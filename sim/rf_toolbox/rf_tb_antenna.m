function R = rf_tb_antenna()
%RF_TB_ANTENNA  Method-of-moments solve of the receiver antenna with and without the cell (Antenna Toolbox).
%   For each antenna case and cell state: input impedance and match across the ELRS band, the far-field pattern over
%   the sphere (total, vertical and horizontal polarisation) and the gain toward the pilot for the aircraft nose-on,
%   side-on (both sides) and tail-on at each study distance. Writes results/rf_tb_antenna.mat and rf_tb_gains.csv.

S = rf_tb_inputs();
cases = {'route', 'up', 'pigtail'};
az_o = [0 90 -90 180];                       % direction of the pilot in aircraft axes: nose, +y side, -y side, tail
onames = {'nose-on', 'side-on +y', 'side-on -y', 'tail-on'};
azv = -180:2:180; elv = -90:2:90;
fsw = linspace(2.30e9, 2.60e9, 16);
fb = [S.fband(1) S.f0 S.fband(2)];
el_d = asind((S.h_radio - S.h_air)./S.dist);  % elevation of the radio seen from the aircraft (calc)

R = struct('case', {}, 'cell', {});
n = 0;
for c = 1:numel(cases)
    for wc = [0 1]
        n = n + 1;
        name = sprintf('rx_%s_%s', cases{c}, ternary(wc, 'cell', 'nocell'));
        M = rf_tb_mesh(S, cases{c}, wc, 1, name);
        ant = rf_tb_load(M);
        t0 = tic;
        Z = impedance(ant, S.f0);
        ml = mismatch_db(Z, S.z0);
        Zsw = impedance(ant, fsw);
        Zb = impedance(ant, fb);
        [D, ~, ~] = pattern(ant, S.f0, azv, elv);
        [Dv, ~, ~] = pattern(ant, S.f0, azv, elv, 'Polarization', 'V');
        [Dh, ~, ~] = pattern(ant, S.f0, azv, elv, 'Polarization', 'H');
        G = nan(4, numel(S.dist)); Gv = G; Gh = G;
        for o = 1:4
            for k = 1:numel(S.dist)
                G(o,k)  = pattern(ant, S.f0, az_o(o), el_d(k));
                Gv(o,k) = pattern(ant, S.f0, az_o(o), el_d(k), 'Polarization', 'V');
                Gh(o,k) = pattern(ant, S.f0, az_o(o), el_d(k), 'Polarization', 'H');
            end
        end
        [pk, ipk] = max(D(:)); [ie, ia] = ind2sub(size(D), ipk);
        i0 = find(elv == 0);
        [hmin, ihmin] = min(D(i0,:));
        R(n).case = cases{c}; R(n).cell = wc; R(n).name = name;
        R(n).ntri = size(M.T,1); R(n).feed = M.feed; R(n).wire = M.wire; R(n).len = M.len;
        R(n).Z = Z; R(n).mismatch_db = ml;
        R(n).fsw = fsw; R(n).Zsw = Zsw; R(n).fb = fb; R(n).Zb = Zb;
        R(n).mismatch_band = arrayfun(@(z) mismatch_db(z, S.z0), Zb);
        R(n).azv = azv; R(n).elv = elv; R(n).D = D; R(n).Dv = Dv; R(n).Dh = Dh;
        R(n).G = G; R(n).Gv = Gv; R(n).Gh = Gh;
        R(n).peak = pk; R(n).peak_az = azv(ia); R(n).peak_el = elv(ie);
        R(n).hmin = hmin; R(n).hmin_az = azv(ihmin);
        R(n).t_solve = toc(t0);
        fprintf('%-24s %5d tris  Z = %6.1f %+6.1fj ohm  mismatch %.2f dB  peak %.2f dBi at az %d el %d  horizon min %.1f dBi at az %d (%.0f s)\n', ...
            name, R(n).ntri, real(Z), imag(Z), ml, pk, R(n).peak_az, R(n).peak_el, hmin, R(n).hmin_az, R(n).t_solve);
    end
end

meta.az_o = az_o; meta.onames = onames; meta.el_d = el_d; meta.dist = S.dist;
save(fullfile(S.resdir, 'rf_tb_antenna.mat'), 'R', 'meta');

fid = fopen(fullfile(S.resdir, 'rf_tb_gains.csv'), 'w');
fprintf(fid, 'case,cell,orientation,dist_m,el_deg,gain_dbi,gain_v_dbi,gain_h_dbi,mismatch_db,realized_dbi,realized_v_dbi\n');
for i = 1:numel(R)
    for o = 1:4
        for k = 1:numel(S.dist)
            fprintf(fid, '%s,%d,%s,%g,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f\n', R(i).case, R(i).cell, onames{o}, S.dist(k), el_d(k), ...
                R(i).G(o,k), R(i).Gv(o,k), R(i).Gh(o,k), R(i).mismatch_db, R(i).G(o,k) - R(i).mismatch_db, R(i).Gv(o,k) - R(i).mismatch_db);
        end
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
