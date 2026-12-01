% ML_CONFUSION  docs/record/fig/ml_confusion.pdf and .png
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                       (writes the CSV)
%   matlab -batch "run('tools/figures/record/ml_confusion.m')"
%
% Decisions at the operating threshold, counted on pairs of face photos. Left: the model trained here, on 3,000
% pairs of 31 people it never saw, at the threshold chosen on those pairs. Middle: pretrained ArcFace on the same
% 3,000 pairs at the flight threshold. Right: the flight face stage on the enrolled-gallery pairs of
% docs/media/verification_roc.csv at the flight threshold. Each cell: the count, and its share of its row; the
% number of pairs of each kind is at the right of each matrix.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('ml_confusion');
S = pf_style();

keys  = {'trained', 'arcface', 'gallery'};
heads = {{'Trained here', '31 people it never saw'}, ...
         {'Pretrained ArcFace', 'the same 3,000 pairs'}, ...
         {'Flight face stage', 'enrolled gallery'}};
fmt   = {'%.3f', '%.2f', '%.2f'};

W = 6.6; Hf = 2.35;
f = pf_figure(W, Hf);
left = [0.115 0.42 0.725];
w = 0.175; h = w * W / Hf;                               % square matrices on the page
b = 0.19;

for p = 1:3
    k = keys{p};
    [~, tp] = pf_get(T, k, 'tp'); [~, fn] = pf_get(T, k, 'fn');
    [~, fp] = pf_get(T, k, 'fp'); [~, tn] = pf_get(T, k, 'tn');
    [~, thr] = pf_get(T, k, 'thr');
    C = [tp fn; fp tn];                                  % rows: same, different; columns: accepted, rejected
    R = C ./ sum(C, 2);
    ok = logical([1 0; 0 1]);

    ax = axes(f, 'Position', [left(p) b w h]);
    hold(ax, 'on');
    axis(ax, 'off');
    xlim(ax, [0 2]); ylim(ax, [0 2]);
    for i = 1:2
        for j = 1:2
            x0 = j - 1; y0 = 2 - i;
            % white for none of the row, toward the accent (correct) or toward grey (error) for all of it
            if ok(i, j), c = S.accent; else, c = S.dark; end
            col = 1 - R(i, j) * (1 - c) * 0.85;
            fill(ax, x0 + [0 1 1 0], y0 + [0 0 1 1], col, 'EdgeColor', 'w', 'LineWidth', 1.5);
            if [0.2126 0.7152 0.0722] * col(:) < 0.55, tc = [1 1 1]; else, tc = S.ink; end
            text(ax, x0 + 0.5, y0 + 0.60, num2sep(C(i, j)), 'HorizontalAlignment', 'center', ...
                 'VerticalAlignment', 'middle', 'FontName', S.font, 'FontSize', S.fs + 2, ...
                 'FontWeight', 'bold', 'Color', tc);
            text(ax, x0 + 0.5, y0 + 0.30, sprintf('%.1f %%', 100 * R(i, j)), 'HorizontalAlignment', ...
                 'center', 'VerticalAlignment', 'middle', 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
                 'Color', tc);
        end
    end
    txt = @(x, y, s, ha, va, c, wt) text(ax, x, y, s, 'HorizontalAlignment', ha, 'VerticalAlignment', va, ...
        'FontName', S.font, 'FontSize', S.fs, 'Color', c, 'FontWeight', wt, 'Clipping', 'off');
    txt(0.5, 2.04, 'accepted', 'center', 'bottom', S.dark, 'normal');
    txt(1.5, 2.04, 'rejected', 'center', 'bottom', S.dark, 'normal');
    txt(2.07, 2.04, 'pairs', 'left', 'bottom', S.mid, 'normal');
    txt(2.07, 1.5, num2sep(sum(C(1, :))), 'left', 'middle', S.mid, 'normal');
    txt(2.07, 0.5, num2sep(sum(C(2, :))), 'left', 'middle', S.mid, 'normal');
    hd = heads{p};
    txt(0, 2.58, hd{1}, 'left', 'bottom', S.ink, 'bold');
    txt(0, 2.33, hd{2}, 'left', 'bottom', S.ink, 'normal');
    txt(0, -0.07, ['threshold ' sprintf(fmt{p}, thr)], 'left', 'top', S.dark, 'normal');
    txt(0, -0.31, sprintf('%.1f %% of pairs correct', 100 * (tp + tn) / sum(C(:))), 'left', 'top', ...
        S.dark, 'normal');
    if p == 1                                            % actual pair type, once, on the left
        txt(-0.08, 1.5, {'same', 'person'}, 'right', 'middle', S.dark, 'normal');
        txt(-0.08, 0.5, {'different', 'people'}, 'right', 'middle', S.dark, 'normal');
    end
end

rec_export(f, 'ml_confusion');

function s = num2sep(v)
% Integer with a thousands comma.
s = char(string(round(v)));
for k = numel(s) - 3:-3:1
    s = [s(1:k) ',' s(k + 1:end)];
end
end
