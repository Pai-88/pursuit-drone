% ML_SPLIT  docs/record/fig/ml_split.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_split.m')"
%
% One trained model, scored three ways on 3,000 balanced pairs each: people it never saw (the identity split of
% the training script), new photos of people it trained on (an image split: the 558 photos held back from
% training), and photos of the training people, most of which it trained on (the "seen" pairs of eval.npz).
% Left: ROC, in the colour of each set on the right. Right: pairs decided correctly at each set's best
% threshold, and the area under its ROC.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_split');
S = pf_style();

keys = {'identity', 'image', 'trained_photos'};
cols = {S.accent, S.dark, S.mid};
styl = {'-', '-', '--'};
auc = zeros(1, 3); acc = zeros(1, 3); thr = zeros(1, 3);
for k = 1:3
    [~, auc(k)] = pf_get(T, 'auc', keys{k});
    [~, acc(k)] = pf_get(T, 'acc', keys{k});
    thr(k) = str2double(T.label(T.panel == "acc" & T.series == keys{k}));
end
people = [pf_meta(T, 'people_identity') pf_meta(T, 'people_image') pf_meta(T, 'people_trained')];
photos = [pf_meta(T, 'photos_identity') pf_meta(T, 'photos_image') pf_meta(T, 'photos_trained')];
names = {'people it never saw', 'new photos of known people', 'photos it trained on'};

f = pf_figure(6.4, 2.9);

% ---------------------------------------------------------------------------------------------------- ROC --
ax = pf_axes(f, [0.085 0.16 0.34 0.79]);
plot(ax, [0 1], [0 1], ':', 'Color', S.mid, 'LineWidth', 0.7);
for k = 3:-1:1
    [fx, ty] = pf_get(T, 'roc', keys{k});
    plot(ax, [0; fx], [0; ty], styl{k}, 'Color', cols{k}, 'LineWidth', S.lw);
end
xlim(ax, [0 1]); ylim(ax, [0 1]);
xticks(ax, 0:0.2:1); yticks(ax, 0:0.2:1);
ax.XGrid = 'on'; ax.YGrid = 'on';
xlabel(ax, 'false accept rate');
ylabel(ax, 'true accept rate');

% ----------------------------------------------------------------------------------------------- accuracy --
ax = pf_axes(f, [0.535 0.16 0.33 0.79]);
row = [3 2 1];
xlim(ax, [50 100]); ylim(ax, [0.4 3.7]);
xticks(ax, 50:10:100);
ax.XGrid = 'on';
ax.YAxis.Visible = 'off';
for k = 1:3
    rec_hbar(ax, row(k), 50, 100 * acc(k), 0.30, cols{k});
    pf_label(ax, 100 * acc(k), row(k), sprintf('%.1f %%', 100 * acc(k)), cols{k}, 'left', 'middle', 4, 0);
    pf_label(ax, 50, row(k) + 0.16, names{k}, S.ink, 'left', 'bottom', 0, 1);
    pf_label(ax, 50, row(k) - 0.16, sprintf('%d people, %s photos, AUC %.3f', people(k), num2sep(photos(k)), ...
             auc(k)), S.dark, 'left', 'top', 0, -1);
end
xlabel(ax, 'pairs decided correctly (%; chance is 50)');

rec_export(f, 'ml_split');

function s = num2sep(v)
% Integer with a thousands comma.
s = char(string(round(v)));
for k = numel(s) - 3:-3:1
    s = [s(1:k) ',' s(k + 1:end)];
end
end
