% ML_TRAINING_CURVES  docs/record/fig/ml_training_curves.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_training_curves.m')"
%
% Loss and identity accuracy per epoch of the recorded face-embedding run (ml/runs/history.json): the photos it
% trained on against the 558 held-back photos of the same 127 people.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_training_curves');
S = pf_style();

nId   = pf_meta(T, 'train_identities');

f = pf_figure(6.4, 2.75);

% ------------------------------------------------------------------------------------------------- loss --
ax = pf_axes(f, [0.085 0.17 0.30 0.78]);
[e, tr] = pf_get(T, 'loss', 'train');
[~, va] = pf_get(T, 'loss', 'validation');
plot(ax, e, va, '-', 'Color', S.dark, 'LineWidth', 1.1);
plot(ax, e, tr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 40]); ylim(ax, [1.5 5]);
xticks(ax, 0:10:40); yticks(ax, 2:1:5);
ax.YGrid = 'on';
xlabel(ax, 'epoch');
ylabel(ax, 'cross-entropy loss');
pf_endlabels(ax, [e(end) e(end)], [tr(end) va(end)], {'training', 'validation'}, {S.accent, S.dark}, 9);

% ------------------------------------------------------------------------------------------- accuracy --
ax = pf_axes(f, [0.60 0.17 0.29 0.78]);
[e, tr] = pf_get(T, 'accuracy', 'train');
[~, va] = pf_get(T, 'accuracy', 'validation');
plot(ax, e, va, '-', 'Color', S.dark, 'LineWidth', 1.1);
plot(ax, e, tr, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, [0 40]); ylim(ax, [0 0.8]);
xticks(ax, 0:10:40); yticks(ax, 0:0.2:0.8);
ax.YGrid = 'on';
xlabel(ax, 'epoch');
ylabel(ax, sprintf('identity accuracy, %d people (fraction)', nId));
pf_endlabels(ax, [e(end) e(end)], [tr(end) va(end)], {'training', 'validation'}, {S.accent, S.dark}, 9);
rec_export(f, 'ml_training_curves');
