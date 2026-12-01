function tb_flight_reg(nrun)
%TB_FLIGHT_REG  The port check: rules 1 to 3 in vision/pursuit, crouch-onset rule off, against the saved runs of the
%   runner's own copy of the rules (out/mc/eval70), same seeds. Every score common to both must match. out/flight_reg.txt.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'out', 'mex'));
c = load(fullfile(here, 'out', 'mc', 'eval70', 'configs.mat'));
names = string({c.cfgs.name});
keep = ["kf0_gated_70", "kfR_gated_70", "kf0_camrule_70", "kfR_camrule_70"];
idx = arrayfun(@(k) find(names == k), keep);
cfgs = arrayfun(@(i) tb_config(c.cfgs(i).name, c.cfgs(i).tune, c.cfgs(i).range, c.cfgs(i).L, struct('onset', 0)), idx);
seeds = [3001 3010 3025 3040 3060 3080 3100 3125 3150 3175 3190 3200];
tb_mc('flightreg2', cfgs, seeds, nrun);
nv = 0;  nd = 0;  bad = strings(0);
for s = seeds
    a = load(fullfile(here, 'out', 'mc', 'eval70', sprintf('s%04d.mat', s)));
    b = load(fullfile(here, 'out', 'mc', 'flightreg2', sprintf('s%04d.mat', s)));
    fa = fieldnames(a.R);
    for j = 1:numel(idx)
        for k = 1:numel(fa)
            x = a.R(idx(j)).(fa{k});
            if ~isfield(b.R(j), fa{k}) || (~isnumeric(x) && ~islogical(x)), continue; end
            nv = nv + 1;
            if ~isequaln(x, b.R(j).(fa{k}))
                nd = nd + 1;  bad(end + 1) = sprintf('%d %s %s', s, keep(j), fa{k}); %#ok<AGROW>
            end
        end
    end
end
fid = fopen(fullfile(here, 'out', 'flight_reg.txt'), 'w');
fprintf(fid, '%d seeds, %d configurations: compared %d scores, %d differ\n', numel(seeds), numel(idx), nv, nd);
fprintf(fid, '%s\n', bad(1:min(end, 30)));
fclose(fid);
end
