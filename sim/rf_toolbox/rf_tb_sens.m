function T = rf_tb_sens()
%RF_TB_SENS  How far the study's answer moves with the inputs nobody has measured yet (Antenna Toolbox solves).
%   One input changed at a time on the fitted wire, each with and without the cell. Frequency stands in for detuning
%   by the PLA frame and the wire's enamel, which the model leaves out: a dielectric nearby lowers the resonance by a
%   few per cent, so +/- 3 % brackets it (est). Writes results/rf_tb_sens.csv.

S0 = rf_tb_inputs();
S0.modeldir = tempname; mkdir(S0.modeldir);
az = [0 90 -90 180]; el = asind((S0.h_radio - S0.h_air)/10);
v = {'baseline', '', 0; ...
     'wire 0.2 mm', 'wire_d', 0.20; 'wire 0.5 mm', 'wire_d', 0.50; ...
     'wire 29 mm', 'wire_len', 29; 'wire 33 mm', 'wire_len', 33; ...
     'board 27.5 mm', 'board_l', 27.5; 'board 31.5 mm', 'board_l', 31.5; ...
     'pad x 9.5 mm', 'pad_x', 9.5; ...
     'frequency -3 %', 'f', 0.97*S0.f0; 'frequency +3 %', 'f', 1.03*S0.f0};
n = size(v, 1);
rows = cell(n, 9);
for i = 1:n
    S = S0; f = S0.f0;
    if strcmp(v{i,2}, 'f'), f = v{i,3}; elseif ~isempty(v{i,2}), S.(v{i,2}) = v{i,3}; end
    g = zeros(2, 4); gv = g; ml = zeros(1, 2);
    for wc = 0:1
        M = rf_tb_mesh(S, 'route', wc, 1, sprintf('s%d_%d', i, wc));
        ant = rf_tb_load(M);
        Z = impedance(ant, f);
        ml(wc+1) = -10*log10(1 - abs((Z - S.z0)/(Z + S.z0))^2);
        for o = 1:4
            g(wc+1, o)  = pattern(ant, f, az(o), el) - ml(wc+1);
            gv(wc+1, o) = pattern(ant, f, az(o), el, 'Polarization', 'V') - ml(wc+1);
        end
    end
    dG = g(2,:) - g(1,:);
    rows(i,:) = {v{i,1}, ml(1), ml(2), min(g(2,:)), min(gv(2,:)), dG(1), dG(2), dG(3), dG(4)};
    fprintf('%-16s mismatch %.2f / %.2f dB; with the cell: worst realized %.2f dBi, worst vertical %.2f dBi; cell effect nose %+.2f, +y %+.2f, -y %+.2f, tail %+.2f dB\n', rows{i,:});
end
T = cell2table(rows, 'VariableNames', {'change', 'mismatch_nocell_db', 'mismatch_cell_db', 'worst_realized_dbi', ...
    'worst_realized_v_dbi', 'cell_effect_nose_db', 'cell_effect_py_db', 'cell_effect_my_db', 'cell_effect_tail_db'});
writetable(T, fullfile(S0.resdir, 'rf_tb_sens.csv'));
rmdir(S0.modeldir, 's');
end
