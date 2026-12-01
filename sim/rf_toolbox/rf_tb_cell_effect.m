function T = rf_tb_cell_effect()
%RF_TB_CELL_EFFECT  What the cell does to the realized gain over all 360 deg of heading, from the solved patterns.
%   At the elevation of the radio seen from 10 m. Writes results/rf_tb_cell_effect.csv.

S = rf_tb_inputs();
A = load(fullfile(S.resdir, 'rf_tb_antenna.mat')); R = A.R; meta = A.meta;
el = meta.el_d(S.dist == 10);
cs = {'route', 'up', 'pigtail'};
rows = cell(numel(cs), 9);
for c = 1:numel(cs)
    a = R(strcmp({R.case}, cs{c}) & [R.cell] == 0);
    b = R(strcmp({R.case}, cs{c}) & [R.cell] == 1);
    az = a.azv;
    g0 = interp2(a.azv, a.elv, a.D, az, el*ones(size(az))) - a.mismatch_db;
    g1 = interp2(b.azv, b.elv, b.D, az, el*ones(size(az))) - b.mismatch_db;
    k = az > -180;                            % -180 and 180 are the same heading
    [dmin, id] = min(g1(k) - g0(k)); azk = az(k);
    [m0, i0] = min(g0(k)); [m1, i1] = min(g1(k));
    avg = 10*log10(mean(10.^(g1(k)/10))/mean(10.^(g0(k)/10)));
    rows(c,:) = {cs{c}, m0, azk(i0), m1, azk(i1), max(g1(k)) - m1, dmin, azk(id), avg};
    fprintf('%-8s worst gain no cell %.2f dBi at %d deg, with cell %.2f dBi at %d deg; spread with cell %.1f dB; largest drop %.2f dB at %d deg; mean over heading %.2f dB\n', rows{c,:});
end
T = cell2table(rows, 'VariableNames', {'case', 'worst_nocell_dbi', 'worst_nocell_az', 'worst_cell_dbi', 'worst_cell_az', ...
    'spread_cell_db', 'largest_drop_db', 'largest_drop_az', 'mean_change_db'});
writetable(T, fullfile(S.resdir, 'rf_tb_cell_effect.csv'));
end
