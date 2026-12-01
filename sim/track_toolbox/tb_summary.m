function T = tb_summary(tag)
%TB_SUMMARY  One row per configuration from out/mc/<tag>: errors pooled over all frames, mission scores over runs.
here = fileparts(mfilename('fullpath'));
d = fullfile(here, 'out', 'mc', tag);
q = load(fullfile(d, 'configs.mat'));
cfgs = q.cfgs;
fl = dir(fullfile(d, 's*.mat'));
fl = fl(~contains({fl.name}, 'tmp'));
R = [];
for i = 1:numel(fl)
    x = load(fullfile(d, fl(i).name));
    R = [R, x.R(:)]; %#ok<AGROW>
end
n = numel(cfgs);
v = @(j, f) [R(j, :).(f)];
T = table('Size', [n 28], 'VariableTypes', [repmat({'string'}, 1, 3), repmat({'double'}, 1, 25)], 'VariableNames', ...
    {'name', 'filter', 'range', 'L_ms', 'runs', 'r_rms', 'r_p95', 'r_bias', 'b_rms', 'b_p95', 'r_rms_clear', 'band', 'band_p05', ...
     'mis01', 'floor_viol', 'rmin_p05', 'rmin_min', 'r2min_p05', 'lag', 'exc', 'exc_p95', 'lost_x', 'lost_any', ...
     'swap_x', 'swap_cmd', 'tof_on_target', 'tof_on_room', 'wall'});
for j = 1:n
    T.name(j) = cfgs(j).name;  T.filter(j) = cfgs(j).tune.type;  T.range(j) = cfgs(j).range;
    T.L_ms(j) = 1000 * cfgs(j).L;
    T.runs(j) = size(R, 2);
    T.r_rms(j) = sqrt(sum(v(j, 'r_sse')) / sum(v(j, 'r_n')));
    T.b_rms(j) = sqrt(sum(v(j, 'b_sse')) / sum(v(j, 'b_n')));
    T.r_p95(j) = hp95(vertcat(R(j, :).r_hist), 0.01);
    T.b_p95(j) = hp95(vertcat(R(j, :).b_hist), 0.05);
    T.r_bias(j) = mean(v(j, 'r_bias'), 'omitnan');
    T.r_rms_clear(j) = mean(v(j, 'r_rms_clear'), 'omitnan');
    b = v(j, 'in_band');
    T.band(j) = mean(b);  T.band_p05(j) = prctile(b, 5);
    T.mis01(j) = mean(v(j, 'mis01'));
    rm = v(j, 'r_min');
    T.floor_viol(j) = mean(rm < 2.0);  T.rmin_p05(j) = prctile(rm, 5);  T.rmin_min(j) = min(rm);
    T.r2min_p05(j) = prctile(v(j, 'r2_min'), 5);
    T.lag(j) = median(v(j, 'walk_lag'), 'omitnan');
    e = v(j, 'walk_exc');
    T.exc(j) = mean(e);  T.exc_p95(j) = prctile(e, 95);
    T.lost_x(j) = mean(v(j, 'lost_x'));  T.lost_any(j) = mean(v(j, 'lost'));
    T.swap_x(j) = mean(v(j, 'swap_x'));  T.swap_cmd(j) = mean(v(j, 'swap_cmd'));
    T.tof_on_target(j) = mean(v(j, 'tof_on_target'), 'omitnan');
    T.tof_on_room(j) = mean(v(j, 'tof_on_room'), 'omitnan');
    T.wall(j) = mean(v(j, 'left_room'));
end
writetable(T, fullfile(here, 'out', sprintf('summary_%s.csv', tag)));
end

function p = hp95(H, w)
%HP95  95th percentile of the pooled absolute error from 1-sided histograms, to the bin.
c = cumsum(sum(H, 1));
p = w * find(c >= 0.95 * c(end), 1);
end
