function J = tb_flight_report()
%TB_FLIGHT_REPORT  The flight-code runs against the saved runs of the study's own copy of the rule, paired by seed.
%   Writes out/flight.json.
here = fileparts(mfilename('fullpath'));
[E70, n70, s70] = load_tag(fullfile(here, 'out', 'mc', 'eval70'));
[EL, nL, sL] = load_tag(fullfile(here, 'out', 'mc', 'evalL'));
[F, nF, sF] = load_tag(fullfile(here, 'out', 'mc', 'flight'));
assert(isequal(s70, sF) && isequal(sL, sF), 'seed sets differ');
J.rows = [];  J.paired = [];
for L = [45 70 100]
    if L == 70, B = E70; nB = n70; else, B = EL; nB = nL; end
    asis = B(nB == sprintf('kf0_asis_%d', L), :);
    g0 = B(nB == sprintf('kf0_gated_%d', L), :);
    gR = B(nB == sprintf('kfR_gated_%d', L), :);
    f = F(nF == sprintf('flight_%d', L), :);
    J.rows = [J.rows, row('as written', L, asis), row('gate in the runner, shipped tuning', L, g0), ...
              row('gate in the runner, retuned', L, gR), row('flight code', L, f)];
    J.paired = [J.paired, pair(L, 'retuned runner', gR, f), pair(L, 'shipped runner', g0, f)];
end
% the 10 walks of the report: shipped tuning, gate, 70 ms, under 2.0 m
g = E70(n70 == "kf0_gated_70", :);  f = F(nF == "flight_70", :);
k = find([g.r_min] < 2);
J.ten = struct('seed', num2cell(sF(k)), 'before_rmin', num2cell([g(k).r_min]), 'after_rmin', num2cell([f(k).r_min]), ...
    'before_r2', num2cell([g(k).r2_min]), 'after_r2', num2cell([f(k).r2_min]), 'before_fwd', num2cell(nan(size(k))), ...
    'after_fwd', num2cell([f(k).fwd_onset]), 'after_mis01', num2cell(double([f(k).mis01])), 'after_lost', num2cell(double([f(k).lost])));
J.ten_after_under2 = sum([f(k).r_min] < 2);
J.new_under2_70 = sF([f.r_min] < 2 & [g.r_min] >= 2);
J.onset = struct();
for L = [45 70 100]
    f = F(nF == sprintf('flight_%d', L), :);
    J.onset.(sprintf('L%d', L)) = struct('fwd_p50', prctile([f.fwd_onset], 50), 'fwd_p95', prctile([f.fwd_onset], 95), ...
        'fwd_max', max([f.fwd_onset]), 'walks_with_forward_over_1deg', sum([f.fwd_onset] > 1), ...
        'hold_lag_p50', median([f.onset_lag], 'omitnan'), 'hold_lag_p95', prctile([f.onset_lag], 95), ...
        'no_hold', sum(isnan([f.onset_lag])), 'hold_off_crouch', mean([f.onset_off_crouch]));
end
% held-out follow-up seeds and the design seeds
[A, nA] = load_tag(fullfile(here, 'out', 'mc', 'margchk'));
[B, ~] = load_tag(fullfile(here, 'out', 'mc', 'flight4k'));
a = A(nA == "kfR_m35_70", :);
J.followup = [row('gate in the runner, retuned', 70, a), row('flight code', 70, B)];
J.followup_paired = pair(70, 'retuned runner', a, B);
[D, nD] = load_tag(fullfile(here, 'out', 'mc', 'onsetH'));
[C, ~] = load_tag(fullfile(here, 'out', 'mc', 'flight5k'));
J.design = [row('rule off', 70, D(nD == "v0", :)), row('flight code', 70, C)];
fid = fopen(fullfile(here, 'out', 'flight.json'), 'w');
fprintf(fid, '%s', jsonencode(J, 'PrettyPrint', true));
fclose(fid);
end

function r = row(name, L, x)
r = struct('name', name, 'L_ms', L, 'walks', numel(x), 'band', 100 * mean([x.in_band]), 'mis01', sum([x.mis01]), ...
    'under2', sum([x.r_min] < 2), 'lost_x', sum([x.lost_x]), 'lost_any', sum([x.lost]), 'swap_x', sum([x.swap_x]), ...
    'rmin_p05', prctile([x.r_min], 5), 'rmin_min', min([x.r_min]), 'r2_p05', prctile([x.r2_min], 5), ...
    'r2_min', min([x.r2_min]), 'r2_under1', sum([x.r2_min] < 1), 'lag', median([x.walk_lag], 'omitnan'));
end

function p = pair(L, name, a, b)
mc = @(u, v) min(1, 2 * binocdf(min(sum(u & ~v), sum(v & ~u)), sum(u ~= v), 0.5));
ua = [a.r_min] < 2;  ub = [b.r_min] < 2;  ma = [a.mis01];  mb = [b.mis01];  la = [a.lost_x];  lb = [b.lost_x];
d = 100 * ([b.in_band] - [a.in_band]);
rng(7);  bs = zeros(5000, 1);  n = numel(d);
for i = 1:5000, bs(i) = mean(d(randi(n, n, 1))); end
p = struct('L_ms', L, 'against', name, 'band_diff', mean(d), 'band_ci', prctile(bs, [2.5 97.5]), ...
    'under2_only_before', sum(ua & ~ub), 'under2_only_after', sum(ub & ~ua), 'p_under2', mc(ua, ub), ...
    'mis_only_before', sum(ma & ~mb), 'mis_only_after', sum(mb & ~ma), 'p_mis', mc(ma, mb), ...
    'lost_only_before', sum(la & ~lb), 'lost_only_after', sum(lb & ~la), 'p_lost', mc(la, lb));
end

function [R, names, seeds] = load_tag(d)
fl = dir(fullfile(d, 's*.mat'));
fl = fl(~contains({fl.name}, 'tmp'));
[~, o] = sort({fl.name});  fl = fl(o);
R = [];  seeds = zeros(1, numel(fl));
for i = 1:numel(fl)
    x = load(fullfile(d, fl(i).name));
    R = [R, x.R(:)]; %#ok<AGROW>
    seeds(i) = sscanf(fl(i).name, 's%d.mat');
end
q = load(fullfile(d, 'configs.mat'));
names = string({q.cfgs.name});
end
