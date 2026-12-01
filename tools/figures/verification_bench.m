% VERIFICATION_BENCH  docs/media/verification_bench.png from docs/media/verification_bench.csv
%
%   ml/.venv/bin/python ml/plot_training.py   (writes the CSV)
%   matlab -batch "run('tools/figures/verification_bench.m')"
%
% ROC of the model trained here against pretrained ArcFace on the same
% held-out image pairs, and size against accuracy. ArcFace is scored on the
% same unaligned 62x47 crops, which understates it.

T = pf_read('verification_bench');
S = pf_style();
aucH = pf_meta(T, 'auc_heldout');
aucS = pf_meta(T, 'auc_seen');
aucA = pf_meta(T, 'auc_arcface');

f = pf_figure(10, 4.4);

ax = pf_axes(f, [0.065 0.13 0.38 0.82]);
[fh, th] = pf_get(T, 'roc', 'heldout');
[fs, ts] = pf_get(T, 'roc', 'seen');
plot(ax, [0 1], [0 1], ':', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, fs, ts, '--', 'Color', S.dark, 'LineWidth', 1.1);
hasA = any(T.panel == "roc" & T.series == "arcface");
if hasA
    [fa, ta] = pf_get(T, 'roc', 'arcface');
    plot(ax, fa, ta, '-', 'Color', S.mid, 'LineWidth', S.lw);
end
plot(ax, fh, th, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 1]); ylim(ax, [0 1.1]); yticks(ax, 0:0.2:1); ax.YGrid = 'on';
xlabel(ax, 'false accept rate'); ylabel(ax, 'true accept rate');
pf_label(ax, 0.30, pf_at(fh, th, 0.30), sprintf('held out, trained here, AUC %.3f', aucH), ...
         S.accent, 'left', 'top', 4, -4);
pf_label(ax, 0.02, 1.0, sprintf('seen in training, AUC %.3f', aucS), ...
         S.dark, 'left', 'bottom', 0, 2);
if hasA
    pf_label(ax, 0.06, pf_at(fa, ta, 0.06), sprintf('ArcFace, AUC %.3f', aucA), ...
             S.mid, 'left', 'top', 6, -10);
end
pf_label(ax, 0.75, 0.75, 'chance', S.mid, 'left', 'top', 4, -2);

ax = pf_axes(f, [0.58 0.13 0.38 0.82]);
[mbM, aM] = pf_get(T, 'size', 'mine');
[mbA, aA] = pf_get(T, 'size', 'arcface');
bar(ax, 1, aM, 0.5, 'FaceColor', S.accent, 'EdgeColor', 'none');
if isfinite(aA)
    bar(ax, 2, aA, 0.5, 'FaceColor', S.mid, 'EdgeColor', 'none');
end
xlim(ax, [0.4 2.6]); ylim(ax, [0 110]); yticks(ax, 0:20:100); ax.YGrid = 'on';
xticks(ax, [1 2]);
xticklabels(ax, {sprintf('trained here, %.1f MB', mbM), ...
                 sprintf('ArcFace pretrained, %.0f MB', mbA)});
ylabel(ax, 'verification accuracy (%)');
text(ax, 1, aM + 2, sprintf('%.1f', aM), 'HorizontalAlignment', 'center', ...
     'VerticalAlignment', 'bottom', 'Color', S.ink);
if isfinite(aA)
    text(ax, 2, aA + 2, sprintf('%.1f', aA), 'HorizontalAlignment', 'center', ...
         'VerticalAlignment', 'bottom', 'Color', S.ink);
end

pf_export(f, 'verification_bench');
