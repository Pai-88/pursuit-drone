% TRAINING_CURVES  docs/media/training_curves.png from docs/media/training_curves.csv
%
%   ml/.venv/bin/python ml/plot_training.py   (writes the CSV)
%   matlab -batch "run('tools/figures/training_curves.m')"
%
% Loss and identity accuracy per epoch for the recorded training run.

T = pf_read('training_curves');
S = pf_style();
nId = pf_meta(T, 'train_identities');

f = pf_figure(7.5, 6.2);

ax = pf_axes(f, [0.11 0.56 0.69 0.40]);
[e, tr] = pf_get(T, 'loss', 'train'); [~, va] = pf_get(T, 'loss', 'validation');
plot(ax, e, va, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, e, tr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(e)]); ylim(ax, [1.5 6]); ax.YGrid = 'on';
ax.XTickLabel = [];
ylabel(ax, 'cross-entropy loss');
pf_endlabels(ax, [e(end) e(end)], [tr(end) va(end)], ...
    {'train', 'validation'}, {S.accent, S.dark});

ax = pf_axes(f, [0.11 0.09 0.69 0.40]);
[e, tr] = pf_get(T, 'accuracy', 'train'); [~, va] = pf_get(T, 'accuracy', 'validation');
plot(ax, e, va, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, e, tr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(e)]); ylim(ax, [0 0.8]); ax.YGrid = 'on';
xlabel(ax, 'epoch');
ylabel(ax, sprintf('identity accuracy, %d-way (fraction)', nId));
pf_endlabels(ax, [e(end) e(end)], [tr(end) va(end)], ...
    {'train', 'validation'}, {S.accent, S.dark});

pf_export(f, 'training_curves');
