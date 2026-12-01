% ML_ABLATIONS  docs/record/fig/ml_ablations.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_ablations.m')"
%
% ml/runs/ablations.json: verification accuracy on the 31 unseen people against the number of training photos
% (every person kept, photos per person reduced) and against the embedding width. Each filled point is one
% 25-epoch run with seed 0, so no spread between runs is measured. The hollow point is the 40-epoch run that the
% other charts use, which is the reason it sits higher.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_ablations');
S = pf_style();

ep  = pf_meta(T, 'epochs');
epF = pf_meta(T, 'full_epochs');
[nF, aF] = pf_get(T, 'full', 'acc');
embF = pf_meta(T, 'full_emb');

f = pf_figure(6.4, 2.9);
yl = [50 82];

% ------------------------------------------------------------------------------------------ data scaling --
ax = pf_axes(f, [0.085 0.225 0.37 0.725]);
[n, a] = pf_get(T, 'scaling', 'acc');
plot(ax, n, a, '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 4.5, 'MarkerFaceColor', S.accent);
plot(ax, nF, aF, 'o', 'Color', S.accent, 'MarkerFaceColor', 'w', 'MarkerSize', 5, 'LineWidth', 1.1);
xlim(ax, [0 4000]); ylim(ax, yl);
xticks(ax, 0:1000:4000); xticklabels(ax, {'0', '1,000', '2,000', '3,000', '4,000'});
yticks(ax, 50:10:80);
ax.YGrid = 'on';
xlabel(ax, {'', 'training photos (127 people)'});
ylabel(ax, 'pairs decided correctly (%)');
for i = 1:numel(n)
    if i == 1
        pf_label(ax, n(i), a(i), sprintf('%.1f', a(i)), S.accent, 'left', 'middle', 7, 0);
    elseif i == 2
        pf_label(ax, n(i), a(i), sprintf('%.1f', a(i)), S.accent, 'right', 'bottom', -5, 2);
    else
        pf_label(ax, n(i), a(i), sprintf('%.1f', a(i)), S.accent, 'center', 'top', 0, -6);
    end
end
pf_label(ax, nF, aF, sprintf('%.1f, %d epochs', aF, epF), S.accent, 'right', 'middle', -7, 0);
pf_label(ax, 0, yl(2), sprintf('%d epochs per run', ep), S.dark, 'left', 'top', 4, -2);

% --------------------------------------------------------------------------------------- embedding width --
ax = pf_axes(f, [0.585 0.225 0.37 0.725]);
[w, a] = pf_get(T, 'width', 'acc');
mb = str2double(T.label(T.panel == "width" & T.series == "acc"));
plot(ax, w, a, '-o', 'Color', S.accent, 'LineWidth', S.lw, 'MarkerSize', 4.5, 'MarkerFaceColor', S.accent);
plot(ax, embF, aF, 'o', 'Color', S.accent, 'MarkerFaceColor', 'w', 'MarkerSize', 5, 'LineWidth', 1.1);
set(ax, 'XScale', 'log');
xlim(ax, [w(1) / 1.4 w(end) * 1.4]); ylim(ax, yl);
xticks(ax, w');
xticklabels(ax, compose('%d', w'));
ax.XMinorTick = 'off';
yticks(ax, 50:10:80);
ax.YGrid = 'on';
xlabel(ax, {'', 'embedding width, with model size in MB'});
for i = 1:numel(w)
    pf_label(ax, w(i), a(i), sprintf('%.1f', a(i)), S.accent, 'center', 'top', 0, -6);
    pf_label(ax, w(i), yl(1), sprintf('%.2f', mb(i)), S.mid, 'center', 'top', 0, -15);
end
pf_label(ax, embF, aF, sprintf('%.1f, %d epochs', aF, epF), S.accent, 'right', 'bottom', -5, 3);

rec_export(f, 'ml_ablations');
