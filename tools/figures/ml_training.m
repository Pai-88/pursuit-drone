% ML_TRAINING  docs/media/ml_training.png from docs/media/ml_training.csv
%
%   ml/.venv/bin/python ml/plot_all.py   (writes the CSV)
%   matlab -batch "run('tools/figures/ml_training.m')"
%
% Loss, identity accuracy, learning-rate schedule and generalisation gap per
% epoch for the face-embedding training run.

T = pf_read('ml_training');
S = pf_style();
nId  = pf_meta(T, 'train_identities');
drop = pf_meta(T, 'drop_epoch');

f = pf_figure(10, 6.8);
L = [0.065 0.56]; B = [0.585 0.09]; W = 0.33; H = 0.37;

% loss
ax = pf_axes(f, [L(1) B(1) W H]);
[e, tr] = pf_get(T, 'loss', 'train'); [~, va] = pf_get(T, 'loss', 'validation');
plot(ax, e, va, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, e, tr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(e)]); ylim(ax, [1.5 6]); ax.YGrid = 'on';
xlabel(ax, 'epoch'); ylabel(ax, 'cross-entropy loss');
pf_endlabels(ax, [e(end) e(end)], [tr(end) va(end)], ...
    {'train', 'validation'}, {S.accent, S.dark});

% identity accuracy
ax = pf_axes(f, [L(2) B(1) W H]);
[e, tr] = pf_get(T, 'accuracy', 'train'); [~, va] = pf_get(T, 'accuracy', 'validation');
plot(ax, e, va, '-', 'Color', S.dark, 'LineWidth', S.lw);
plot(ax, e, tr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(e)]); ylim(ax, [0 0.8]); ax.YGrid = 'on';
xlabel(ax, 'epoch'); ylabel(ax, sprintf('identity accuracy, %d-way (fraction)', nId));
pf_endlabels(ax, [e(end) e(end)], [tr(end) va(end)], ...
    {'train', 'validation'}, {S.accent, S.dark});

% learning-rate schedule, with the epoch of the largest validation-loss drop
ax = pf_axes(f, [L(1) B(2) W H]);
[e, lr] = pf_get(T, 'lr', 'lr');
yl = [0 max(lr) * 1.12];
plot(ax, [drop drop], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
plot(ax, e, lr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(e)]); ylim(ax, yl); ax.YGrid = 'on';
xlabel(ax, 'epoch'); ylabel(ax, 'learning rate');
pf_label(ax, drop, yl(2), sprintf('largest validation drop, epoch %d', drop), ...
         S.mid, 'right', 'top', -3, 0);

% generalisation gap
ax = pf_axes(f, [L(2) B(2) W H]);
[e, g] = pf_get(T, 'gap', 'gap');
fill(ax, [e; flipud(e)], [g; zeros(size(g))], S.light, 'EdgeColor', 'none', ...
     'FaceAlpha', 0.5);
plot(ax, [0 max(e)], [0 0], '-', 'Color', S.mid, 'LineWidth', 0.6);
plot(ax, e, g, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 max(e)]); ylim(ax, [0 0.8]); ax.YGrid = 'on';
xlabel(ax, 'epoch'); ylabel(ax, 'train minus validation accuracy');

pf_export(f, 'ml_training');
