% CHART_GUARD_STUDY  docs/record/fig/chart_guard_study.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_guard_study.m')"
%
% Endurance change against the plain 1.25 mm ring for every guard variant in sim/duct_cfd/aero_study_results.json:
% median with the 10th to 90th percentile range, sorted by median, and the probability that the variant beats the
% plain ring. A Monte Carlo estimate from a literature-calibrated model, not validated; nothing is built or measured.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_guard_study');
S = pf_style();

M = T(T.panel == "p50", :);
M = sortrows(M, 'y', 'descend');                         % best median at the top
n = height(M);
row = (n:-1:1)';
R = T(T.panel == "role", :);                             % chosen, baseline, open

f = pf_figure(5.2, 4.4);
ax = pf_axes(f, [0.468 0.165 0.415 0.775]);
xl = [-10 26];
yl = [0.4 n + 0.6];
xlim(ax, xl); ylim(ax, yl);
ax.XGrid = 'on';
ax.YAxis.Visible = 'off';
xticks(ax, -10:10:20);
xticklabels(ax, compose('%d', -10:10:20));               % plain hyphen for the minus sign
plot(ax, [0 0], yl, '-', 'Color', S.mid, 'LineWidth', 0.7);

colors = cell(n, 1);
pcol = 36;                                               % right edge of the probability column, pt past the axes
for i = 1:n
    key = M.series(i);
    p10 = T.y(T.panel == "p10" & T.series == key);
    p90 = T.y(T.panel == "p90" & T.series == key);
    pb  = T.y(T.panel == "p_better" & T.series == key);
    role = R.label(R.series == key);
    if isempty(role), role = ""; end
    switch role
        case "chosen"
            col = S.accent; bar = S.accent; face = S.accent; lw = 1.8; ms = 5.5;
        case "open"                                      % no guard: a reference, not a candidate
            col = S.mid; bar = S.light; face = 'w'; lw = 1.4; ms = 4.5;
        case "baseline"
            col = S.ink; bar = S.mid; face = 'w'; lw = 1.4; ms = 4.5;
        otherwise
            col = S.ink; bar = S.mid; face = S.dark; lw = 1.4; ms = 4.5;
    end
    colors{i} = col;
    plot(ax, [p10 p90], row([i i]), '-', 'Color', bar, 'LineWidth', lw);
    if role == "open", edge = S.mid; elseif role == "chosen", edge = S.accent; else, edge = S.dark; end
    plot(ax, M.y(i), row(i), 'o', 'Color', edge, 'MarkerFaceColor', face, 'MarkerSize', ms, 'LineWidth', 1.0);
    if role == "baseline"
        str = 'n/a';                                     % compared with itself
    else
        str = sprintf('%.2f', pb);
    end
    pf_label(ax, xl(2), row(i), str, col, 'right', 'middle', pcol, 0);
end
rec_rowlabels(ax, row, cellstr(M.label), colors);
pf_label(ax, xl(2), yl(2), 'chance of beating the plain ring', S.ink, 'right', 'bottom', pcol, 2);
xlabel(ax, {'endurance change against the plain ring (%)', ...
            'model estimate: median, 10th to 90th percentile'});

rec_export(f, 'chart_guard_study');
