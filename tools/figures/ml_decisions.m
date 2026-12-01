% ML_DECISIONS  docs/media/ml_decisions.png from docs/media/ml_decisions.csv
%
%   ml/.venv/bin/python ml/plot_all.py   (writes the CSV)
%   matlab -batch "run('tools/figures/ml_decisions.m')"
%
% What to do next: data scaling, embedding width (each point a training run
% from scratch), size against accuracy versus pretrained ArcFace, calibration.

T = pf_read('ml_decisions');
S = pf_style();

f = pf_figure(10, 7.0);
L = [0.065 0.56]; B = [0.585 0.085]; W = 0.33; H = 0.37;

% data scaling
ax = pf_axes(f, [L(1) B(1) W H]);
[n, a] = pf_get(T, 'scaling', 'acc_pct');
plot(ax, n, a, '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 4, ...
     'MarkerFaceColor', S.accent);
xlim(ax, [0 4000]); ylim(ax, [50 80]); ax.YGrid = 'on';
xlabel(ax, 'training images'); ylabel(ax, 'verification accuracy (%)');

% embedding width
ax = pf_axes(f, [L(2) B(1) W H]);
[w, a] = pf_get(T, 'width', 'acc_pct');
plot(ax, w, a, '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 4, ...
     'MarkerFaceColor', S.accent);
set(ax, 'XScale', 'log'); xticks(ax, w'); xticklabels(ax, string(w'));
xlim(ax, [w(1) / 1.3 w(end) * 1.3]); ylim(ax, [50 80]); ax.YGrid = 'on';
xlabel(ax, 'embedding dimension'); ylabel(ax, 'verification accuracy (%)');

% size against accuracy, same pairs and protocol
ax = pf_axes(f, [L(1) B(2) W H]);
[mbM, aM] = pf_get(T, 'size', 'mine');
[mbA, aA] = pf_get(T, 'size', 'arcface');
bar(ax, 1, aM, 0.5, 'FaceColor', S.accent, 'EdgeColor', 'none');
bar(ax, 2, aA, 0.5, 'FaceColor', S.mid, 'EdgeColor', 'none');
xlim(ax, [0.4 2.6]); ylim(ax, [0 110]); yticks(ax, 0:20:100); ax.YGrid = 'on';
xticks(ax, [1 2]);
xticklabels(ax, {sprintf('this model, %.1f MB', mbM), ...
                 sprintf('ArcFace pretrained, %.0f MB', mbA)});
ylabel(ax, 'verification accuracy (%)');
text(ax, 1, aM + 2, sprintf('%.1f', aM), 'HorizontalAlignment', 'center', ...
     'VerticalAlignment', 'bottom', 'Color', S.ink);
text(ax, 2, aA + 2, sprintf('%.1f', aA), 'HorizontalAlignment', 'center', ...
     'VerticalAlignment', 'bottom', 'Color', S.ink);

% calibration
ax = pf_axes(f, [L(2) B(2) W H]);
[cx, cy] = pf_get(T, 'calibration', 'observed');
plot(ax, [min(cx) max(cx)], [0 1], ':', 'Color', S.mid, 'LineWidth', 0.8);
plot(ax, cx, cy, '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 3.5, ...
     'MarkerFaceColor', S.accent);
xlim(ax, [-0.5 1]); ylim(ax, [0 1.05]); ax.YGrid = 'on';
xlabel(ax, 'mean cosine similarity in bin'); ylabel(ax, 'fraction of pairs that match');
pf_endlabels(ax, [cx(end) max(cx)], [cy(end) 1], {'observed', 'linear reference'}, ...
    {S.accent, S.mid});

pf_export(f, 'ml_decisions');
