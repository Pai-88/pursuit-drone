function Ray = rf_tb_ray(S, R, az_run, names, runs, kd)
%RF_TB_RAY  Polarised ray tracing of the link for the given pilot azimuths (aircraft axes), antennas and distances.
%   Shooting and bouncing rays, 3 reflections, with the antenna objects on the sites so that pattern and polarisation
%   apply ray by ray, in a 6 x 5 x 2.6 m room (2 and 5 m) and a 24 x 5 x 2.6 m hall (10 and 20 m). 25 aircraft positions
%   6 cm apart at each point; each ray is re-phased to the 80 ELRS channels from its length, with pattern and
%   reflection coefficients held at 2.44 GHz. RUNS = {case, cell, {materials}; ...}. KD indexes S.dist.

dh = S.h_radio - S.h_air;
room = write_room(fullfile(S.modeldir, 'room_6x5x2p6.stl'), [6 5 2.6]);
hall = write_room(fullfile(S.modeldir, 'hall_24x5x2p6.stl'), [24 5 2.6]);
geom = struct('map', {room, room, hall, hall}, 'x0', {0.5, 0.5, 1.5, 1.5});
yaw = 180 - az_run;                           % nose direction in room axes when the pilot is at az_run in aircraft axes
[gx, gy] = meshgrid(-0.12:0.06:0.12);         % m, 25 aircraft positions
fch = (2400.4:1:2479.4)*1e6;                  % Hz (spec) the 80 ELRS channels, ExpressLRS 3.4.3 FHSS.cpp
c0 = physconst('LightSpeed');

txa = design(dipole, S.f0);                   % the radio: a vertical half-wave dipole, scaled to S.gtx(1) below
azg = -180:1:180; elg = -90:1:90;
Gt = pattern(txa, S.f0, azg, elg);
dGt = S.gtx(1) - max(Gt(:));
ptx_w = 10^((S.ptx(1) - 30)/10);
tx = txsite('cartesian', 'Antenna', txa, 'TransmitterFrequency', S.f0, 'TransmitterPower', ptx_w, ...
    'AntennaPosition', [geom(1).x0; 2.5; S.h_radio]);

T = {};
for rr = 1:size(runs, 1)
    i = find(strcmp({R.case}, runs{rr,1}) & [R.cell] == runs{rr,2});
    M.stl = fullfile(S.modeldir, [R(i).name '.stl']); M.feed = R(i).feed;
    ant = rf_tb_load(M);
    impedance(ant, S.f0);
    Gr = pattern(ant, S.f0, azg, elg);
    gam = (R(i).Zsw - S.z0)./(R(i).Zsw + S.z0);
    mlch = interp1(R(i).fsw, -10*log10(1 - abs(gam).^2), fch);   % receiver mismatch on each channel
    rx = rxsite('cartesian', 'Antenna', ant, 'AntennaPosition', [3; 2.5; S.h_air]);
    for mt = 1:numel(runs{rr,3})
        mat = runs{rr,3}{mt};
        pm = propagationModel('raytracing', 'CoordinateSystem', 'cartesian', 'Method', 'sbr', ...
            'MaxNumReflections', 3, 'SurfaceMaterial', mat);
        for o = 1:numel(az_run)
            for k = kd
                t0 = tic;
                tx.AntennaPosition = [geom(k).x0; 2.5; S.h_radio];
                xa = geom(k).x0 + sqrt(S.dist(k)^2 - dh^2);
                P0 = zeros(numel(gx), numel(fch)); Pb = P0; nr = zeros(numel(gx), 1); Pc0 = nr;
                rx.AntennaAngle = [yaw(o); 0];
                for q = 1:numel(gx)
                    rx.AntennaPosition = [xa + gx(q); 2.5 + gy(q); S.h_air];
                    c = raytrace(tx, rx, pm, 'Map', geom(k).map);
                    c = c{1};
                    nr(q) = numel(c);
                    aod = [c.AngleOfDeparture]; aoa = [c.AngleOfArrival];
                    gtr = interp2(azg, elg, Gt, aod(1,:), aod(2,:), 'linear');
                    azl = mod(aoa(1,:) - yaw(o) + 180, 360) - 180;
                    grr = interp2(azg, elg, Gr, azl, aoa(2,:), 'linear');
                    E = exp(1i*[c.PhaseShift])./10.^([c.PathLoss]/20).*10.^(gtr/20).*10.^(grr/20);
                    Eb = E; Eb([c.LineOfSight]) = Eb([c.LineOfSight])*10^(-S.body_db/20);   % a person on the direct ray only
                    ph = exp(1i*2*pi*(fch(:) - S.f0)*[c.PropagationDistance]/c0);           % channels x rays
                    P0(q,:) = 20*log10(abs(sum(ph.*E, 2))).' - mlch;
                    Pb(q,:) = 20*log10(abs(sum(ph.*Eb, 2))).' - mlch;
                    Pc0(q) = 20*log10(abs(sum(E)));
                    if q == 13 && o == 1 && k == kd(1)      % the hand sum against the toolbox's own sum, at 2.44 GHz
                        ss = sigstrength(rx, tx, pm, 'Map', geom(k).map);
                        fprintf('check %s cell %d %s: ray sum %.2f dBm, sigstrength %.2f dBm\n', runs{rr,1}, runs{rr,2}, mat, ...
                            S.ptx(1) + Pc0(q), ss);
                    end
                end
                off = S.ptx(1) + dGt;                        % 25 mW, radio antenna at S.gtx(1)
                A0 = P0(:) + off; Ab = Pb(:) + off;
                dg = S.gtx(2) - S.gtx(1);                    % the pessimistic radio antenna, for the channel count
                hop0 = 100*min(mean(P0 + off + dg > S.sens, 2));   % worst position: share of channels above sensitivity
                hopb = 100*min(mean(Pb + off + dg > S.sens, 2));
                row = {runs{rr,1}, runs{rr,2}, mat, names{o}, S.dist(k), median(nr), median(A0), prctile(A0, 10), min(A0), ...
                    median(Ab), prctile(Ab, 10), min(Ab), hop0, hopb};
                T = [T; row]; %#ok<AGROW>
                fprintf('%-6s cell %d %-12s %-10s %2g m: %3.0f rays, median %.1f, p10 %.1f, min %.1f dBm; person: median %.1f, p10 %.1f, min %.1f dBm; channels ok %.0f / %.0f %% (%.0f s)\n', ...
                    runs{rr,1}, runs{rr,2}, mat, names{o}, S.dist(k), median(nr), row{7}, row{8}, row{9}, row{10}, row{11}, row{12}, hop0, hopb, toc(t0));
            end
        end
    end
end
Ray = cell2table(T, 'VariableNames', {'case', 'cell', 'material', 'orientation', 'dist_m', 'rays', 'prx_med_dbm', ...
    'prx_p10_dbm', 'prx_min_dbm', 'prx_person_med_dbm', 'prx_person_p10_dbm', 'prx_person_min_dbm', ...
    'channels_ok_worst_pos_pct', 'channels_ok_person_worst_pos_pct'});
Ray.margin_p10_db = Ray.prx_p10_dbm - S.sens;
Ray.margin_person_p10_db = Ray.prx_person_p10_dbm - S.sens;
Ray.margin_min_db = Ray.prx_min_dbm - S.sens;
Ray.margin_person_min_db = Ray.prx_person_min_dbm - S.sens;
end

function fn = write_room(fn, sz)
% a closed box, x 0 to sz(1), y 0 to sz(2), z 0 to sz(3), in metres
a = sz(1); b = sz(2); h = sz(3);
V = [0 0 0; a 0 0; a b 0; 0 b 0; 0 0 h; a 0 h; a b h; 0 b h];
F = [1 3 2; 1 4 3; 5 6 7; 5 7 8; 1 2 6; 1 6 5; 2 3 7; 2 7 6; 3 4 8; 3 8 7; 4 1 5; 4 5 8];
stlwrite(triangulation(F, V), fn);
end
