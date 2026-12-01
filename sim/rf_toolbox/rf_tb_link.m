function L = rf_tb_link(do_ray)
%RF_TB_LINK  ELRS link budget with the method-of-moments gains (Communications Toolbox propagation models).
%   Part 1: received power and margin at 2, 5, 10 and 20 m for each orientation, using the toolbox's free-space and
%   close-in path-loss models and the gains of RF_TB_ANTENNA. Writes results/rf_tb_budget.csv.
%   Part 2 (DO_RAY true): shooting-and-bouncing-rays tracing, 3 reflections, with the antenna objects on the sites so
%   that pattern and polarisation are applied ray by ray, in a 6 x 5 x 2.6 m room (2 and 5 m) and a 24 x 5 x 2.6 m
%   hall (10 and 20 m, which do not fit in the room). 25 aircraft positions 6 cm apart (about lambda/2) at each point
%   sample the small-scale fading, and each traced ray is re-phased to the 80 ELRS channels (delay from its length;
%   pattern and reflection coefficients held at 2.44 GHz), because the link hops and a null on one channel is not a
%   null on the next. Writes results/rf_tb_ray.csv.

if nargin < 1, do_ray = true; end
S = rf_tb_inputs();
rng(1);
A = load(fullfile(S.resdir, 'rf_tb_antenna.mat')); R = A.R; meta = A.meta;
nd = numel(S.dist); dh = S.h_radio - S.h_air;

% ------------------------------------------------------------- path loss ----
pf = propagationModel('freespace');
% rfprop.CloseIn adds the mean of 10 log10(sigma_lin^2 chi2_1), which is Sigma - 5.517 dB: it is a bias, not a spread.
% Sigma = 5.5171 makes that term zero, so the model returns FSPL(1 m) + 10 n log10(d), which is checked below.
pc = propagationModel('close-in', 'ReferenceDistance', 1, 'PathLossExponent', S.n_nlos, ...
    'Sigma', 5.5171, 'NumDataPoints', 2e6);
tx0 = txsite('cartesian', 'AntennaPosition', [0; 0; S.h_radio], 'TransmitterFrequency', S.f0);
PLf = zeros(1, nd); PLc = PLf;
for k = 1:nd
    rx0 = rxsite('cartesian', 'AntennaPosition', [sqrt(S.dist(k)^2 - dh^2); 0; S.h_air]);
    PLf(k) = pathloss(pf, rx0, tx0);
    PLc(k) = pathloss(pc, rx0, tx0);
end
PLchk = fspl(1, physconst('LightSpeed')/S.f0) + 10*S.n_nlos*log10(S.dist);
fprintf('path loss, free space (dB):      %s\n', sprintf('%.2f ', PLf));
fprintf('path loss, close-in n = %.1f (dB): %s  closed form %s\n', S.n_nlos, sprintf('%.2f ', PLc), sprintf('%.2f ', PLchk));
assert(max(abs(PLc - PLchk)) < 0.05, 'close-in model does not match its closed form');

% ---------------------------------------------------------------- budget ----
scn = {'los_matched', 'los_upright', 'los_upright_person', 'obstructed_person'};
nS = numel(scn);
Mg = nan(numel(R), nS, 4, nd, 2); Pr = Mg; Left = Mg;
fid = fopen(fullfile(S.resdir, 'rf_tb_budget.csv'), 'w');
fprintf(fid, 'case,cell,scenario,orientation,dist_m,ptx_dbm,gtx_dbi,grx_realized_dbi,path_loss_db,body_db,prx_dbm,sens_dbm,margin_db,fade_db,left_db\n');
for i = 1:numel(R)
    ml = R(i).mismatch_db;
    for s = 1:nS
        for o = 1:4
            for k = 1:nd
                switch scn{s}
                    case 'los_matched',        g = R(i).G(o,k) - ml;       gt = S.gtx(1); pl = PLf(k); b = 0;         fd = S.fade_los;
                    case 'los_upright',        g = R(i).Gv(o,k) - ml;      gt = S.gtx(1); pl = PLf(k); b = 0;         fd = S.fade_los;
                    case 'los_upright_person', g = R(i).Gv(o,k) - ml;      gt = S.gtx(1); pl = PLf(k); b = S.body_db; fd = S.fade_los;
                    case 'obstructed_person',  g = R(i).G(o,k) - 3.01 - ml; gt = S.gtx(2); pl = PLc(k); b = S.body_db; fd = S.fade_nlos;
                end
                for p = 1:2
                    rxp = S.ptx(p) + gt + g - pl - b;
                    Pr(i,s,o,k,p) = rxp; Mg(i,s,o,k,p) = rxp - S.sens; Left(i,s,o,k,p) = rxp - S.sens - fd;
                    fprintf(fid, '%s,%d,%s,%s,%g,%g,%g,%.2f,%.2f,%g,%.2f,%g,%.2f,%.1f,%.2f\n', R(i).case, R(i).cell, scn{s}, ...
                        meta.onames{o}, S.dist(k), S.ptx(p), gt, g, pl, b, rxp, S.sens, rxp - S.sens, fd, rxp - S.sens - fd);
                end
            end
        end
    end
end
fclose(fid);
L.scn = scn; L.Mg = Mg; L.Pr = Pr; L.Left = Left; L.PLf = PLf; L.PLc = PLc; L.dist = S.dist; L.onames = meta.onames;
L.caseid = arrayfun(@(r) sprintf('%s_%d', r.case, r.cell), R, 'UniformOutput', false);
save(fullfile(S.resdir, 'rf_tb_link.mat'), 'L');

if ~do_ray, return; end

% --------------------------------------------------------------- ray tracing ----
runs = {'route', 1, {'plasterboard', 'concrete'}; 'route', 0, {'plasterboard'}; 'up', 1, {'plasterboard'}};
Ray = rf_tb_ray(S, R, meta.az_o, meta.onames, runs, 1:nd);
writetable(Ray, fullfile(S.resdir, 'rf_tb_ray.csv'));
L.Ray = Ray;
save(fullfile(S.resdir, 'rf_tb_link.mat'), 'L');
end
