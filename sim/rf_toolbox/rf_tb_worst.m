function W = rf_tb_worst()
%RF_TB_WORST  The worst heading over all 360 deg, not only nose, side and tail.
%   From the solved patterns: the azimuth of least realized gain (all polarisations, and vertical) at each distance's
%   elevation, re-evaluated exactly with the solver at that azimuth, and the budget there. Then the ray tracing at the
%   as-fitted wire's two worst headings, after a regression of the ray function against one stored row.
%   Writes results/rf_tb_worst.csv, rf_tb_ray_worst.csv and rf_tb_worst.mat.

S = rf_tb_inputs();
A = load(fullfile(S.resdir, 'rf_tb_antenna.mat')); R = A.R; meta = A.meta;
B = load(fullfile(S.resdir, 'rf_tb_link.mat')); L = B.L;
nd = numel(S.dist);
cs = {'route', 1; 'route', 0; 'up', 1};
T = {};
for c = 1:size(cs, 1)
    i = find(strcmp({R.case}, cs{c,1}) & [R.cell] == cs{c,2});
    r = R(i); ml = r.mismatch_db;
    M.stl = fullfile(S.modeldir, [r.name '.stl']); M.feed = r.feed;
    ant = rf_tb_load(M);
    impedance(ant, S.f0);
    for k = 1:nd
        e = meta.el_d(k);
        gt = interp2(r.azv, r.elv, r.D, r.azv, e*ones(size(r.azv)));
        gv = interp2(r.azv, r.elv, r.Dv, r.azv, e*ones(size(r.azv)));
        [~, it] = min(gt); [~, iv] = min(gv);
        azt = r.azv(it); azv = r.azv(iv);
        Gt = pattern(ant, S.f0, azt, e) - ml;
        Gv = pattern(ant, S.f0, azv, e, 'Polarization', 'V') - ml;
        for p = 1:2
            m = [S.ptx(p) + S.gtx(1) + Gt - L.PLf(k) - S.sens, ...
                 S.ptx(p) + S.gtx(1) + Gv - L.PLf(k) - S.sens, ...
                 S.ptx(p) + S.gtx(1) + Gv - L.PLf(k) - S.body_db - S.sens, ...
                 S.ptx(p) + S.gtx(2) + Gt - 3.01 - L.PLc(k) - S.body_db - S.sens];
            fd = [S.fade_los S.fade_los S.fade_los S.fade_nlos];
            az = [azt azv azv azt];
            for s = 1:4
                T = [T; {cs{c,1}, cs{c,2}, L.scn{s}, S.dist(k), S.ptx(p), az(s), Gt, Gv, m(s), fd(s), m(s) - fd(s)}]; %#ok<AGROW>
            end
        end
    end
end
W.table = cell2table(T, 'VariableNames', {'case', 'cell', 'scenario', 'dist_m', 'ptx_dbm', 'worst_az_deg', ...
    'worst_realized_dbi', 'worst_realized_v_dbi', 'margin_db', 'fade_db', 'left_db'});
writetable(W.table, fullfile(S.resdir, 'rf_tb_worst.csv'));
save(fullfile(S.resdir, 'rf_tb_worst.mat'), 'W');
q = W.table(strcmp(W.table.case, 'route') & W.table.cell == 1 & W.table.dist_m == 10 & W.table.ptx_dbm == 14, :);
disp(q);

% regression: the ray function against the stored 2 m, nose-on, plasterboard row
old = L.Ray(strcmp(L.Ray.case, 'route') & L.Ray.cell == 1 & strcmp(L.Ray.material, 'plasterboard') & ...
    strcmp(L.Ray.orientation, 'nose-on') & L.Ray.dist_m == 2, :);
chk = rf_tb_ray(S, R, 0, {'nose-on'}, {'route', 1, {'plasterboard'}}, 1);
fprintf('regression, median %.3f against stored %.3f dBm; 10th percentile %.3f against %.3f dBm\n', ...
    chk.prx_med_dbm, old.prx_med_dbm, chk.prx_p10_dbm, old.prx_p10_dbm);
assert(abs(chk.prx_med_dbm - old.prx_med_dbm) < 0.01 && abs(chk.prx_p10_dbm - old.prx_p10_dbm) < 0.01, 'ray function changed');

azw = [q.worst_az_deg(strcmp(q.scenario, 'obstructed_person')), q.worst_az_deg(strcmp(q.scenario, 'los_upright'))];
nm = {sprintf('az %d', azw(1)), sprintf('az %d', azw(2))};
W.ray = rf_tb_ray(S, R, azw, nm, {'route', 1, {'plasterboard', 'concrete'}}, 1:nd);
writetable(W.ray, fullfile(S.resdir, 'rf_tb_ray_worst.csv'));
save(fullfile(S.resdir, 'rf_tb_worst.mat'), 'W');
end
