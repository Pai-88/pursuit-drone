% ML_ROC_DET  docs/record/fig/ml_roc_det.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_roc_det.m')"
%
% The model trained here against pretrained ArcFace on the same 3,000 held-out pairs (1,500 same person, 1,500
% different people, 31 people neither model trained on). Left: ROC. Right: DET, both error rates on log axes; with
% 1,500 pairs of each kind no rate under 1 in 1,500 can be resolved, so that strip is shaded. Dots: each model at
% its operating threshold. ArcFace gets the same unaligned 62 x 47 crops, which understates it.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_roc_det');
S = pf_style();

aucT = pf_meta(T, 'auc_trained');
aucA = pf_meta(T, 'auc_arcface');
[tEerT, eerT] = pf_get(T, 'meta', 'eer_trained');
[tEerA, eerA] = pf_get(T, 'meta', 'eer_arcface');
nNeg = pf_meta(T, 'n_neg');
[oxT, oyT] = pf_get(T, 'op', 'trained');
[oxA, oyA] = pf_get(T, 'op', 'arcface');
thrT = str2double(T.label(T.panel == "op" & T.series == "trained"));
thrA = str2double(T.label(T.panel == "op" & T.series == "arcface"));

f = pf_figure(6.4, 3.0);

% ---------------------------------------------------------------------------------------------------- ROC --
ax = pf_axes(f, [0.085 0.155 0.36 0.80]);
[ft, tt] = pf_get(T, 'roc', 'trained');
[fa, ta] = pf_get(T, 'roc', 'arcface');
plot(ax, [0 1], [0 1], ':', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, [0; fa], [0; ta], '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, [0; ft], [0; tt], '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, oxA, 1 - oyA, 'o', 'Color', S.dark, 'MarkerFaceColor', S.dark, 'MarkerSize', 4.5);
plot(ax, oxT, 1 - oyT, 'o', 'Color', S.accent, 'MarkerFaceColor', S.accent, 'MarkerSize', 4.5);
xlim(ax, [0 1]); ylim(ax, [0 1]);
xticks(ax, 0:0.2:1); yticks(ax, 0:0.2:1);
ax.XGrid = 'on'; ax.YGrid = 'on';
xlabel(ax, 'false accept rate');
ylabel(ax, 'true accept rate');
pf_label(ax, 0.13, 0.50, {'trained here,', sprintf('AUC %.3f', aucT)}, S.accent, 'left', 'middle', 0, 0);
pf_label(ax, 0.025, 0.975, {'ArcFace,', sprintf('AUC %.3f', aucA)}, S.dark, 'left', 'top', 0, 0);
pf_label(ax, oxT, 1 - oyT, sprintf('%.3f', thrT), S.accent, 'left', 'top', 5, -3);
pf_label(ax, oxA, 1 - oyA, sprintf('%.2f', thrA), S.dark, 'left', 'middle', 6, 0);
pf_label(ax, 0.70, 0.62, 'chance', S.mid, 'left', 'top', 0, 0);

% ---------------------------------------------------------------------------------------------------- DET --
ax = pf_axes(f, [0.595 0.155 0.36 0.80]);
set(ax, 'XScale', 'log', 'YScale', 'log');
lo = 5e-4; fl = 1 / nNeg;
xlim(ax, [lo 1]); ylim(ax, [lo 1]);
fill(ax, [lo fl fl lo], [lo lo 1 1], S.grid, 'EdgeColor', 'none');
fill(ax, [fl 1 1 fl], [lo lo fl fl], S.grid, 'EdgeColor', 'none');
plot(ax, [lo 1], [lo 1], ':', 'Color', S.mid, 'LineWidth', 0.7);
[xt, yt] = pf_get(T, 'det', 'trained');
[xa, ya] = pf_get(T, 'det', 'arcface');
plot(ax, xa, ya, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, xt, yt, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, eerT, eerT, 'o', 'Color', S.accent, 'MarkerFaceColor', 'w', 'MarkerSize', 4.5, 'LineWidth', 1.0);
plot(ax, eerA, eerA, 'o', 'Color', S.dark, 'MarkerFaceColor', 'w', 'MarkerSize', 4.5, 'LineWidth', 1.0);
plot(ax, oxT, oyT, 'o', 'Color', S.accent, 'MarkerFaceColor', S.accent, 'MarkerSize', 4.5);
% ArcFace at the flight threshold made no false accept, so its point sits on the floor of what 1,500 pairs resolve
plot(ax, fl, oyA, '<', 'Color', S.dark, 'MarkerFaceColor', S.dark, 'MarkerSize', 4.5);
xticks(ax, [1e-3 1e-2 1e-1 1]); yticks(ax, [1e-3 1e-2 1e-1 1]);
xticklabels(ax, {'0.001', '0.01', '0.1', '1'}); yticklabels(ax, {'0.001', '0.01', '0.1', '1'});
ax.XMinorTick = 'off'; ax.YMinorTick = 'off';
ax.XGrid = 'on'; ax.YGrid = 'on'; ax.XMinorGrid = 'off'; ax.YMinorGrid = 'off';
xlabel(ax, 'false accept rate');
ylabel(ax, 'false reject rate');
pf_label(ax, 1.5e-3, 0.45, {'trained here,', sprintf('equal error %.3f', eerT)}, S.accent, 'left', 'middle', 0, 0);
pf_label(ax, 0.3, 0.004, {'ArcFace,', sprintf('equal error %.3f', eerA)}, S.dark, 'right', 'middle', 0, 0);
pf_label(ax, oxT, oyT, sprintf('%.3f', thrT), S.accent, 'right', 'top', -5, -3);
pf_label(ax, fl, oyA, sprintf('%.2f', thrA), S.dark, 'left', 'middle', 6, 0);
pf_label(ax, lo, lo, sprintf('under 1 in %s: not resolved', num2sep(nNeg)), S.mid, 'left', 'bottom', 3, 2);

rec_export(f, 'ml_roc_det');

function s = num2sep(v)
% Integer with a thousands comma.
s = char(string(round(v)));
for k = numel(s) - 3:-3:1
    s = [s(1:k) ',' s(k + 1:end)];
end
end
