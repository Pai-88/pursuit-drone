function tb_recheck()
%TB_RECHECK  Reruns 12 saved evaluation seeds, all 13 configurations, on the vision code as it stands and compares every
%   stored result with the saved run. Files under vision/ were rewritten while the evaluation was running, so this
%   shows whether the saved results still describe the current code. Writes out/recheck.txt.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'out', 'mex'));
c = load(fullfile(here, 'out', 'mc', 'eval70', 'configs.mat'));
seeds = [3001 3010 3025 3040 3060 3080 3100 3125 3150 3175 3190 3200];
tb_mc('verify', c.cfgs, seeds, 4);
nd = 0;  nv = 0;
for s = seeds
    a = load(fullfile(here, 'out', 'mc', 'eval70', sprintf('s%04d.mat', s)));
    b = load(fullfile(here, 'out', 'mc', 'verify', sprintf('s%04d.mat', s)));
    fn = fieldnames(a.R);
    for i = 1:numel(a.R)
        for k = 1:numel(fn)
            x = a.R(i).(fn{k});  y = b.R(i).(fn{k});
            if ~isnumeric(x) && ~islogical(x), continue; end
            nv = nv + 1;
            nd = nd + ~isequaln(x, y);
        end
    end
end
fid = fopen(fullfile(here, 'out', 'recheck.txt'), 'w');
fprintf(fid, '%d seeds, %d configurations: compared %d stored values, %d differ\n', numel(seeds), numel(c.cfgs), nv, nd);
fclose(fid);
end
