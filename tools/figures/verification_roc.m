% VERIFICATION_ROC  docs/media/verification_roc.png from docs/media/verification_roc.csv
%
%   vision/.venv/bin/python vision/tools/verify_eval.py   (writes the CSV;
%   needs the enrolled gallery, which is gitignored biometric data)
%   matlab -batch "run('tools/figures/verification_roc.m')"
%
% Face-verification score separation on the enrolled gallery, and the two
% error rates against the decision threshold, with the shipped thresholds.

T = pf_read('verification_roc');
S = pf_style();
bw   = pf_meta(T, 'bin_width');
mth  = pf_meta(T, 'match_thres');
vth  = pf_meta(T, 'veto_thres');
nS   = pf_meta(T, 'n_same');
nD   = pf_meta(T, 'n_different');

f = pf_figure(10, 4.2);

ax = pf_axes(f, [0.065 0.14 0.36 0.80]);
[xd, cd] = pf_get(T, 'hist', 'different');
[xs, cs] = pf_get(T, 'hist', 'same');
edges = [xd; xd(end) + bw];
histogram(ax, 'BinEdges', edges', 'BinCounts', cd', 'FaceColor', S.mid, ...
          'FaceAlpha', 0.55, 'EdgeColor', 'w', 'LineWidth', 0.3);
histogram(ax, 'BinEdges', edges', 'BinCounts', cs', 'FaceColor', S.accent, ...
          'FaceAlpha', 0.55, 'EdgeColor', 'w', 'LineWidth', 0.3);
yl = [0 max([cd; cs]) * 1.3];
plot(ax, [vth vth], yl, '--', 'Color', S.ink, 'LineWidth', 0.8);
plot(ax, [mth mth], yl, '-', 'Color', S.ink, 'LineWidth', 0.8);
xlim(ax, [edges(1) edges(end)]); ylim(ax, yl); ax.YGrid = 'on';
xlabel(ax, 'ArcFace cosine similarity'); ylabel(ax, 'pairs');
[~, i] = max(cd); pf_label(ax, xd(i) + bw / 2, cd(i), {'different person', sprintf('n = %d', nD)}, ...
                           S.dark, 'center', 'bottom', 0, 3);
[~, i] = max(cs); pf_label(ax, xs(i) + bw / 2, cs(i), {'same person', sprintf('n = %d', nS)}, ...
                           S.accent, 'center', 'bottom', 0, 3);
pf_label(ax, vth, yl(2), sprintf('veto %.2f', vth), S.ink, 'right', 'top', -3, 0);
pf_label(ax, mth, yl(2), sprintf('match %.2f', mth), S.ink, 'left', 'top', 3, 0);

ax = pf_axes(f, [0.53 0.14 0.34 0.80]);
[g, fa] = pf_get(T, 'rates', 'false_accept');
[~, fr] = pf_get(T, 'rates', 'false_reject');
plot(ax, [mth mth], [0 1.05], '-', 'Color', S.ink, 'LineWidth', 0.8);
plot(ax, g, fa, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, g, fr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [g(1) g(end)]); ylim(ax, [0 1.05]); ax.YGrid = 'on';
xlabel(ax, 'decision threshold (cosine similarity)'); ylabel(ax, 'error rate (fraction)');
pf_label(ax, mth, 1.05, sprintf('shipped %.2f', mth), S.ink, 'left', 'top', 3, 0);
pf_endlabels(ax, [g(end) g(end)], [fa(end) fr(end)], ...
    {'false accept', 'false reject'}, ...
    {S.dark, S.accent});

pf_export(f, 'verification_roc');
