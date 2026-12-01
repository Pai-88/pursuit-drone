% ML_FAR  docs/record/fig/ml_far.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_far.m')"
%
% VIS-001, 2026-08-17 (vision/tools/far_eval.py and the VIS-001 report): 24,110 public faces (LFW and FairFace)
% run through the flight face code and scored against the owner's enrolled vectors with the flight statistic
% (mean of the top 3). Left: their scores, percent of faces per 0.025 bin. Right: no false accept was seen in any
% set, so the false-accept rate is shown as its 95 % upper bound (one-sided Clopper-Pearson for zero events;
% 3/n, the rule of three, agrees to two figures), labelled as one false accept in N comparisons.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_far');
S = pf_style();

mth = pf_meta(T, 'match_thres');
vth = pf_meta(T, 'veto_thres');
hiI = pf_meta(T, 'hi_impostor');
loG = pf_meta(T, 'lo_genuine');
nT  = pf_meta(T, 'n_total');
bw  = pf_meta(T, 'bin_width');

f = pf_figure(6.4, 2.9);

% ------------------------------------------------------------------------------------------- histogram --
ax = pf_axes(f, [0.085 0.16 0.40 0.79]);
[c, p] = pf_get(T, 'hist', 'impostors');
xl = [-0.2 0.7]; yl = [0 25];
for i = 1:numel(c)
    fill(ax, c(i) + bw / 2 * [-1 1 1 -1], [0 0 p(i) p(i)], S.mid, 'EdgeColor', 'w', 'LineWidth', 0.4);
end
plot(ax, [vth vth], yl, '--', 'Color', S.ink, 'LineWidth', 0.7);
plot(ax, [mth mth], yl, '-', 'Color', S.ink, 'LineWidth', 0.8);
plot(ax, [loG loG], yl, ':', 'Color', S.accent, 'LineWidth', 1.0);
plot(ax, hiI, 0.6, 'v', 'Color', S.dark, 'MarkerFaceColor', S.dark, 'MarkerSize', 4);
xlim(ax, xl); ylim(ax, yl);
xticks(ax, -0.2:0.2:0.6); xticklabels(ax, compose('%.1f', -0.2:0.2:0.6));
ax.XTickLabelRotation = 0;
ax.YGrid = 'on';
xlabel(ax, 'score against the enrolled vectors');
ylabel(ax, sprintf('impostor faces (%% of %s)', num2sep(nT)));
pf_label(ax, vth, yl(2), sprintf('veto %.2f', vth), S.ink, 'right', 'top', -3, 0);
pf_label(ax, mth, yl(2), {'match', sprintf('%.2f', mth)}, S.ink, 'left', 'top', 3, 0);
pf_label(ax, loG, 14, {'lowest', 'genuine', sprintf('score, %.3f', loG)}, S.accent, 'left', 'middle', 3, 0);
pf_label(ax, hiI, 0.6, {'highest', sprintf('%.3f', hiI)}, S.dark, 'center', 'bottom', 0, 6);

% ---------------------------------------------------------------------------------------- upper bounds --
ax = pf_axes(f, [0.57 0.16 0.33 0.79]);
keys = {'gallery', 'lfw', 'fairface', 'combined'};
names = {'enrolled gallery pairs', 'LFW faces', 'FairFace faces', 'VIS-001, both sets'};
row = [4 3 2 1];
set(ax, 'XScale', 'log');
xl = [1e-5 1];
xlim(ax, xl); ylim(ax, [0.4 4.75]);
xticks(ax, [1e-5 1e-4 1e-3 1e-2 1e-1 1]);
xticklabels(ax, {'10^{-5}', '10^{-4}', '10^{-3}', '10^{-2}', '10^{-1}', '1'});
ax.XMinorTick = 'off'; ax.XGrid = 'on'; ax.XMinorGrid = 'off';
ax.YAxis.Visible = 'off';
for k = 1:4
    [n, ub] = pf_get(T, 'bound', keys{k});
    if strcmp(keys{k}, 'combined'), col = S.accent; else, col = S.dark; end
    plot(ax, [xl(1) ub], [row(k) row(k)], '-', 'Color', col, 'LineWidth', 2.2);
    plot(ax, [ub ub], row(k) + [-0.14 0.14], '-', 'Color', col, 'LineWidth', 1.4);
    pf_label(ax, ub, row(k), sprintf('1 in %s', num2sep(sig3(1 / ub))), col, 'left', 'middle', 4, 0);
    pf_label(ax, xl(1), row(k) + 0.17, sprintf('%s: 0 of %s', names{k}, num2sep(n)), S.ink, ...
             'left', 'bottom', 0, 0);
end
xlabel(ax, 'false-accept rate per comparison, 95 % upper bound');

rec_export(f, 'ml_far');

function s = num2sep(v)
% Integer with a thousands comma.
s = char(string(round(v)));
for k = numel(s) - 3:-3:1
    s = [s(1:k) ',' s(k + 1:end)];
end
end

function r = sig3(v)
% Rounded to three significant figures.
e = floor(log10(v)) - 2;
r = round(v / 10^e) * 10^e;
end
