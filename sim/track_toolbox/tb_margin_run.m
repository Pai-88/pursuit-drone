function tb_margin_run(nrun)
%TB_MARGIN_RUN  The camera gate's margin, 0.20 m against the study's 0.35 m, on the retuned filter at the three latencies.
%   The sensitivity set (60 seeds) favoured 0.20 m, so the choice is checked here on 200 seeds that did not suggest it.
%   Rule fixed before the run: take 0.20 m only if MIS-01 at 70 ms is higher (exact McNemar p < 0.05) and it does not put
%   significantly more runs under 2.0 m. Otherwise keep 0.35 m.
[tk, ~, ~] = tb_picked();
c = tb_config('x', tk, 'gated', 0.07);
cfgs = c([]);
for m = [0.35 0.20]
    for l = [0.045 0.070 0.100]
        cfgs(end + 1) = tb_config(sprintf('kfR_m%02d_%d', round(100 * m), round(1000 * l)), tk, 'gated', l, ...
            struct('margin', m)); %#ok<AGROW>
    end
end
tb_mc('margchk', cfgs, 4001:4200, nrun);
tb_summary('margchk');

% paired counts, written to out/margin.json
here = fileparts(mfilename('fullpath'));
[R, names] = load_tag(fullfile(here, 'out', 'mc', 'margchk'));
out.margin = struct('L_ms', {}, 'mis20', {}, 'mis35', {}, 'only20', {}, 'only35', {}, 'p_mis', {}, 'under20', {}, 'under35', {}, 'p_under', {});
for L = [45 70 100]
    a = R(names == sprintf('kfR_m20_%d', L), :);  b = R(names == sprintf('kfR_m35_%d', L), :);
    ma = [a.mis01];  mb = [b.mis01];  ua = [a.r_min] < 2;  ub = [b.r_min] < 2;
    out.margin(end + 1) = struct('L_ms', L, 'mis20', sum(ma), 'mis35', sum(mb), 'only20', sum(ma & ~mb), ...
        'only35', sum(mb & ~ma), 'p_mis', mcnemar(ma, mb), 'under20', sum(ua), 'under35', sum(ub), 'p_under', mcnemar(ua, ub));
end
% the gate against the camera rule with no ToF, on the evaluation seeds
[R, names] = load_tag(fullfile(here, 'out', 'mc', 'eval70'));
out.gate_vs_camera = struct('filter', {}, 'mis_gate', {}, 'mis_cam', {}, 'p_mis', {}, 'under_gate', {}, 'under_cam', {}, 'p_under', {});
for f = ["kf0", "kfR"]
    a = R(names == f + "_gated_70", :);  b = R(names == f + "_camrule_70", :);
    ma = [a.mis01];  mb = [b.mis01];  ua = [a.r_min] < 2;  ub = [b.r_min] < 2;
    out.gate_vs_camera(end + 1) = struct('filter', f, 'mis_gate', sum(ma), 'mis_cam', sum(mb), 'p_mis', mcnemar(ma, mb), ...
        'under_gate', sum(ua), 'under_cam', sum(ub), 'p_under', mcnemar(ua, ub));
end
fid = fopen(fullfile(here, 'out', 'margin.json'), 'w');
fprintf(fid, '%s', jsonencode(out, 'PrettyPrint', true));
fclose(fid);
end

function [R, names] = load_tag(d)
fl = dir(fullfile(d, 's*.mat'));
fl = fl(~contains({fl.name}, 'tmp'));
R = [];
for i = 1:numel(fl)
    x = load(fullfile(d, fl(i).name));
    R = [R, x.R(:)]; %#ok<AGROW>
end
q = load(fullfile(d, 'configs.mat'));
names = string({q.cfgs.name});
end

function p = mcnemar(a, b)
%MCNEMAR  Exact two-sided test on the discordant pairs.
p = min(1, 2 * binocdf(min(sum(a & ~b), sum(b & ~a)), sum(a ~= b), 0.5));
end
