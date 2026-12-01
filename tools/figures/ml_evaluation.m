% ML_EVALUATION  docs/media/ml_evaluation.png from docs/media/ml_evaluation.csv
%
%   ml/.venv/bin/python ml/plot_all.py   (writes the CSV)
%   matlab -batch "run('tools/figures/ml_evaluation.m')"
%
% Verification on identities never seen in training: score separation, ROC,
% DET (log axes) and the threshold sweep.

T = pf_read('ml_evaluation');
S = pf_style();
thr  = pf_meta(T, 'thr');
bw   = pf_meta(T, 'bin_width');
aucH = pf_meta(T, 'auc_heldout');
aucS = pf_meta(T, 'auc_seen');

f = pf_figure(10, 7.0);
L = [0.065 0.56]; B = [0.585 0.085]; W = 0.33; H = 0.37;

% score separation: counts per bin, as computed in plot_all.py
ax = pf_axes(f, [L(1) B(1) W H]);
[xd, cd] = pf_get(T, 'hist', 'different');
[xs, cs] = pf_get(T, 'hist', 'same');
edges = [xd; xd(end) + bw];
histogram(ax, 'BinEdges', edges', 'BinCounts', cd', 'FaceColor', S.mid, ...
          'FaceAlpha', 0.55, 'EdgeColor', 'w', 'LineWidth', 0.3);
histogram(ax, 'BinEdges', edges', 'BinCounts', cs', 'FaceColor', S.accent, ...
          'FaceAlpha', 0.55, 'EdgeColor', 'w', 'LineWidth', 0.3);
yl = [0 max([cd; cs]) * 1.25];
plot(ax, [thr thr], yl, '-', 'Color', S.ink, 'LineWidth', 0.8);
xlim(ax, [edges(1) edges(end)]); ylim(ax, yl); ax.YGrid = 'on';
xlabel(ax, 'cosine similarity'); ylabel(ax, 'pairs');
[~, i] = max(cd); pf_label(ax, xd(i) + bw / 2, cd(i), 'different person', S.dark, 'center', 'bottom', 0, 3);
[~, i] = max(cs); pf_label(ax, xs(i) + bw / 2, cs(i), 'same person', S.accent, 'center', 'bottom', 0, 3);
pf_label(ax, thr, yl(2), sprintf('threshold %.2f', thr), S.ink, 'left', 'top', 3, 0);

% ROC
ax = pf_axes(f, [L(2) B(1) W H]);
[fh, th] = pf_get(T, 'roc', 'heldout');
[fs, ts] = pf_get(T, 'roc', 'seen');
plot(ax, [0 1], [0 1], ':', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, fs, ts, '--', 'Color', S.dark, 'LineWidth', 1.1);
plot(ax, fh, th, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 1]); ylim(ax, [0 1.1]); yticks(ax, 0:0.2:1); ax.YGrid = 'on';
xlabel(ax, 'false accept rate'); ylabel(ax, 'true accept rate');
pf_label(ax, 0.30, pf_at(fh, th, 0.30), sprintf('held out, AUC %.3f', aucH), ...
         S.accent, 'left', 'top', 4, -4);
pf_label(ax, 0.02, 1.0, sprintf('seen in training, AUC %.3f', aucS), ...
         S.dark, 'left', 'bottom', 0, 2);
pf_label(ax, 0.75, 0.75, 'chance', S.mid, 'left', 'top', 4, -2);

% DET, log axes
ax = pf_axes(f, [L(1) B(2) W H]);
[fa, fr] = pf_get(T, 'det', 'heldout');
[ex, ey] = pf_get(T, 'det_eer', 'eer');
plot(ax, fa, fr, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, ex, ey, 'o', 'Color', S.ink, 'MarkerFaceColor', S.ink, 'MarkerSize', 4);
set(ax, 'XScale', 'log', 'YScale', 'log');
xlim(ax, [1e-4 1]); ylim(ax, [1e-4 1]); grid(ax, 'on'); ax.XMinorGrid = 'off'; ax.YMinorGrid = 'off';
xlabel(ax, 'false accept rate'); ylabel(ax, 'false reject rate');
pf_label(ax, ex, ey, sprintf('equal error rate %.2f', ex), S.ink, 'left', 'bottom', 5, 3);

% threshold sweep
ax = pf_axes(f, [L(2) B(2) W H]);
[x, fa] = pf_get(T, 'sweep', 'false_accept');
[~, fr] = pf_get(T, 'sweep', 'false_reject');
[~, ac] = pf_get(T, 'sweep', 'accuracy');
plot(ax, [thr thr], [0 1.05], ':', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, x, fa, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, x, fr, '--', 'Color', S.dark, 'LineWidth', 1.1);
plot(ax, x, ac, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [x(1) x(end)]); ylim(ax, [0 1.05]); ax.YGrid = 'on';
xlabel(ax, 'decision threshold (cosine similarity)'); ylabel(ax, 'rate (fraction)');
pf_endlabels(ax, [x(end) x(end) x(end)], [fa(end) fr(end) ac(end)], ...
    {'false accept', 'false reject', 'accuracy'}, {S.dark, S.dark, S.accent});

pf_export(f, 'ml_evaluation');
