% ML_THRESHOLD  docs/record/fig/ml_threshold.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_threshold.m')"
%
% False accepts and false rejects of the flight face model (ArcFace) against the decision threshold, with the two
% flight thresholds: match 0.36 (a face this close confirms the person) and veto 0.15 (a readable face below it
% counts against them). Left: the enrolled gallery pairs of docs/media/verification_roc.csv; shaded, the band in
% which no gallery pair scored. Right: the 3,000 held-out public pairs (unaligned 62 x 47 crops). Single image
% pairs; flight averages the top 3 of the enrolled vectors.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_threshold');
S = pf_style();

mth = pf_meta(T, 'match_thres');
vth = pf_meta(T, 'veto_thres');
heads = {{'Enrolled gallery', sprintf('%d same-person, %d different-person pairs', pf_meta(T, 'n_same_gallery'), ...
          pf_meta(T, 'n_diff_gallery')), 'shaded: no pair scored there'}, ...
         {'Public photos of people never trained on', sprintf('%s same-person, %s different-person pairs', ...
          num2sep(pf_meta(T, 'n_same_lfw')), num2sep(pf_meta(T, 'n_diff_lfw'))), ...
          sprintf('highest different-person score %.3f', pf_meta(T, 'lfw_neg_max'))}};
keys = {'gallery', 'lfw'};
left = [0.085 0.55];

f = pf_figure(6.4, 3.25);
for p = 1:2
    ax = pf_axes(f, [left(p) 0.15 0.315 0.585]);
    xl = [-0.2 1.0]; yl = [0 1];
    if p == 1                                            % the band where no gallery pair scored
        lo = pf_meta(T, 'gal_neg_hi'); hi = pf_meta(T, 'gal_pos_lo');
        fill(ax, [lo hi hi lo], [0 0 1 1], S.grid, 'EdgeColor', 'none');
    end
    [x, fa] = pf_get(T, keys{p}, 'false_accept');
    [~, fr] = pf_get(T, keys{p}, 'false_reject');
    plot(ax, [vth vth], yl, '--', 'Color', S.ink, 'LineWidth', 0.7);
    plot(ax, [mth mth], yl, '-', 'Color', S.ink, 'LineWidth', 0.7);
    plot(ax, x, fa, '-', 'Color', S.dark, 'LineWidth', S.lw);
    plot(ax, x, fr, '-', 'Color', S.accent, 'LineWidth', S.lw);
    xlim(ax, xl); ylim(ax, yl);
    xticks(ax, -0.2:0.2:1.0); yticks(ax, 0:0.2:1);
    xticklabels(ax, compose('%.1f', -0.2:0.2:1.0));
    ax.YGrid = 'on';
    xlabel(ax, 'decision threshold (cosine similarity)');
    if p == 1, ylabel(ax, 'error rate (fraction of pairs)'); end
    pf_endlabels(ax, [x(end) x(end)], [fa(end) fr(end)], {'false accept', 'false reject'}, {S.dark, S.accent});
    % the two thresholds, named above the axes where no curve runs
    pf_label(ax, vth, yl(2), sprintf('veto %.2f', vth), S.ink, 'right', 'bottom', -2, 2);
    pf_label(ax, mth, yl(2), sprintf('match %.2f', mth), S.ink, 'left', 'bottom', 2, 2);
    hd = heads{p};
    old = ax.Units; ax.Units = 'points'; ph = ax.Position(4); ax.Units = old;
    above = @(pt) yl(2) + pt / ph * diff(yl);            % points above the top of the axes, in data units
    text(ax, xl(1), above(43), hd{1}, 'FontWeight', 'bold', 'Color', S.ink, 'VerticalAlignment', 'bottom', ...
         'FontName', S.font, 'FontSize', S.fs, 'Clipping', 'off');
    text(ax, xl(1), above(31), hd{2}, 'Color', S.dark, 'VerticalAlignment', 'bottom', ...
         'FontName', S.font, 'FontSize', S.fs, 'Clipping', 'off');
    text(ax, xl(1), above(19), hd{3}, 'Color', S.dark, 'VerticalAlignment', 'bottom', ...
         'FontName', S.font, 'FontSize', S.fs, 'Clipping', 'off');
end
% at the match threshold on the public pairs
frm = pf_meta(T, 'lfw_frr_match');
pf_label(ax, mth, frm, sprintf('%.1f %% rejected', 100 * frm), S.accent, 'left', 'top', 5, -4);

rec_export(f, 'ml_threshold');

function s = num2sep(v)
% Integer with a thousands comma.
s = char(string(round(v)));
for k = numel(s) - 3:-3:1
    s = [s(1:k) ',' s(k + 1:end)];
end
end
