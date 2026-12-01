function [Z, R] = tb_zone_map()
%TB_ZONE_MAP  What the four zones under a centred person report, from the sensor model alone (no flight), two maps:
%   Z.person/wall/none at 3 m, against clothes and the gap to the wall behind; R.person/wall/none against clothes and the
%   range to the person, the wall 1.0 m behind them.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'out', 'mex'));
P = tb_params();  G = tb_tof_setup(P);
Rbc = tb_rot_bc(P.cam.tilt_deg);
[Rwb, ~] = tb_rot_wb(0, 0);
Rwc = Rwb * Rbc;
gaps = 0.2:0.1:2.5;
rhos = exp(linspace(log(0.10), log(0.70), 21));
zones = [2 3 6 7];                                 % rows 1 and 2, the two middle columns: the band of a centred person
s = RandStream('mt19937ar', 'Seed', 7);
nf = 200;
rw = mean(P.tof.rho_wall);  rf = mean(P.tof.rho_floor);
r90 = [P.tof.r90_inner_dark(1), P.tof.r90_corner_dark(1)];
pP = zeros(numel(rhos), numel(gaps));  pW = pP;  pN = pP;
for i = 1:numel(rhos)
    for j = 1:numel(gaps)
        xt = P.room.x(2) - gaps(j);
        xa = xt - 3;
        a = {[xa 2.5 -P.cam.height], Rwb, Rwc, [xt 2.5], 0, 1.75, 0, [0.5 0.5], 180, 1.7, zeros(2, 4), [0 0], [0 0], true, ...
             [xa 2.5 -(P.cam.height - P.tof.below_cam)], [rhos(i), 0.3, rw, rf], false, r90};
        c = [0 0 0];
        for f = 1:nf
            [~, ~, ~, ~, ~, zs, ~, zw] = tb_sense_mex(a{:}, rand(s, 16, 1), randn(s, 16, 1), false, ...
                P.cam.height - P.tof.below_cam, 0);
            for z = zones
                if zs(z) ~= 0, c(3) = c(3) + 1;
                elseif zw(z) == 1, c(1) = c(1) + 1;
                else, c(2) = c(2) + 1;
                end
            end
        end
        c = c / (nf * numel(zones));
        pP(i, j) = c(1);  pW(i, j) = c(2);  pN(i, j) = c(3);
    end
end
Z = struct('gaps', gaps, 'rhos', rhos, 'person', pP, 'wall', pW, 'none', pN, 'zones', zones);
ranges = 1.2:0.1:3.6;
qP = zeros(numel(rhos), numel(ranges));  qW = qP;  qN = qP;
for i = 1:numel(rhos)
    for j = 1:numel(ranges)
        xt = P.room.x(2) - 1.0;
        xa = xt - ranges(j);
        a = {[xa 2.5 -P.cam.height], Rwb, Rwc, [xt 2.5], 0, 1.75, 0, [0.5 0.5], 180, 1.7, zeros(2, 4), [0 0], [0 0], true, ...
             [xa 2.5 -(P.cam.height - P.tof.below_cam)], [rhos(i), 0.3, rw, rf], false, r90};
        c = [0 0 0];
        for f = 1:nf
            [~, ~, ~, ~, ~, zs, ~, zw] = tb_sense_mex(a{:}, rand(s, 16, 1), randn(s, 16, 1), false, ...
                P.cam.height - P.tof.below_cam, 0);
            for z = zones
                if zs(z) ~= 0, c(3) = c(3) + 1;
                elseif zw(z) == 1, c(1) = c(1) + 1;
                else, c(2) = c(2) + 1;
                end
            end
        end
        c = c / (nf * numel(zones));
        qP(i, j) = c(1);  qW(i, j) = c(2);  qN(i, j) = c(3);
    end
end
R = struct('ranges', ranges, 'rhos', rhos, 'person', qP, 'wall', qW, 'none', qN);
save(fullfile(here, 'out', 'zone_map.mat'), 'Z', 'R');
end
