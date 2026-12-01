function J = tb_report()
%TB_REPORT  Every number the notes quote, from the saved runs, to out/results.json. Paired comparisons use the same seeds.
here = fileparts(mfilename('fullpath'));
E = [tb_summary('eval70'); tb_summary('evalL')];
X = tb_summary('sens');
[~, ~, ~, names] = tb_picked();
J.picked = names;
J.runs_eval = sum(E.runs);
J.runs_sens = sum(X.runs);
J.table = table2struct(E);
J.sens = table2struct(X);
[R, n] = load_runs(fullfile(here, 'out', 'mc', 'eval70'));
J.seeds = size(R, 2);
pairs = ["kf0_gated_70", "kf0_asis_70"; "kf0_gated_70", "kf0_box_70"; "kfR_gated_70", "kf0_gated_70"; ...
         "kfR_gated_70", "kf0_asis_70"; "ekf_gated_70", "kfR_gated_70"; "imm_gated_70", "kfR_gated_70"; ...
         "imm_gated_70", "ekf_gated_70"; "kf0_gated_70", "kf0_camrule_70"; "kfR_gated_70", "kfR_camrule_70"];
for i = 1:size(pairs, 1)
    a = [R(n == pairs(i, 1), :).in_band];  b = [R(n == pairs(i, 2), :).in_band];
    d = 100 * (a - b);
    ci = bootci(2000, {@mean, d'}, 'Options', statset('UseParallel', false), 'Type', 'percentile');
    J.paired(i) = struct('a', pairs(i, 1), 'b', pairs(i, 2), 'band_diff_pct', mean(d), 'ci95', ci', ...
        'a_better_runs', sum(d > 0), 'b_better_runs', sum(d < 0));
end
% retuned against shipped filter: lock losses at a crossing, all three latencies, paired
[RL, nL] = load_runs(fullfile(here, 'out', 'mc', 'evalL'));
la = [];  lb = [];
for ms = ["45", "100"]
    la = [la, [RL(nL == "kf0_gated_" + ms, :).lost_x]]; %#ok<AGROW>
    lb = [lb, [RL(nL == "kfR_gated_" + ms, :).lost_x]]; %#ok<AGROW>
end
la = [la, [R(n == "kf0_gated_70", :).lost_x]];  lb = [lb, [R(n == "kfR_gated_70", :).lost_x]];
k1 = sum(la & ~lb);  k2 = sum(lb & ~la);
J.retune_lost = struct('runs', numel(la), 'shipped', sum(la), 'retuned', sum(lb), 'shipped_only', k1, 'retuned_only', k2, ...
    'mcnemar_p', min(1, 2 * binocdf(min(k1, k2), k1 + k2, 0.5)));

% the gated runs that still came under 2.0 m
g = R(n == "kf0_gated_70", :);
u = [g.r_min] < 2;
tl = [g.t_lost];
J.gate_floor = struct('under2', sum(u), 'of_which_lock_lost', sum(u & [g.lost]), ...
    'of_which_lost_22_to_29s', sum(u & tl >= 22 & tl <= 29), 'within1m_of_second', sum(u & [g.r2_min] < 1), 'any_run_within1m', sum([g.r2_min] < 1));

% what the zones in use saw, fusion as written
a = R(n == "kf0_asis_70", :);
J.asis_tof = struct('person', mean([a.tof_on_target], 'omitnan'), 'room', mean([a.tof_on_room], 'omitnan'), ...
    'second', mean([a.tof_on_other], 'omitnan'));

% the follow-up on 200 further seeds
J.cap = table2struct(tb_summary('capchk'));
z = load(fullfile(here, 'out', 'zone_map.mat'));
J.zone_3m_rho35 = struct('gap05', [interp2(z.Z.gaps, z.Z.rhos, z.Z.person, 0.5, 0.35), interp2(z.Z.gaps, z.Z.rhos, z.Z.wall, 0.5, 0.35)], ...
    'gap10', [interp2(z.Z.gaps, z.Z.rhos, z.Z.person, 1.0, 0.35), interp2(z.Z.gaps, z.Z.rhos, z.Z.wall, 1.0, 0.35)]);
for rho = [0.17 0.35 0.60]
    pv = interp2(z.R.ranges, z.R.rhos, z.R.person, z.R.ranges, rho * ones(size(z.R.ranges)));
    i50 = find(pv >= 0.5, 1, 'last');  i90 = find(pv >= 0.9, 1, 'last');
    J.zone_range(round(rho * 100)).rho = rho;
    if isempty(i50), J.zone_range(round(rho * 100)).r50 = NaN; else, J.zone_range(round(rho * 100)).r50 = z.R.ranges(i50); end
    if isempty(i90), J.zone_range(round(rho * 100)).r90 = NaN; else, J.zone_range(round(rho * 100)).r90 = z.R.ranges(i90); end
    J.zone_range(round(rho * 100)).at3m = interp1(z.R.ranges, pv, 3.0);
end
J.zone_range = J.zone_range(~arrayfun(@(x) isempty(x.rho), J.zone_range));
f = fopen(fullfile(here, 'out', 'results.json'), 'w');
fwrite(f, jsonencode(J, 'PrettyPrint', true));
fclose(f);
end

function [R, n] = load_runs(d)
q = load(fullfile(d, 'configs.mat'));
n = string({q.cfgs.name})';
fl = dir(fullfile(d, 's*.mat'));
R = [];
for i = 1:numel(fl)
    x = load(fullfile(d, fl(i).name));
    R = [R, x.R(:)]; %#ok<AGROW>
end
end
