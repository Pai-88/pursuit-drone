% CHART_TIP_CLEARANCE  docs/record/fig/chart_tip_clearance.pdf and .png
%
%   python3 tools/figures/record/prep_record.py                               (writes the CSV)
%   matlab -batch "run('tools/figures/record/chart_tip_clearance.m')"
%
% Tolerance stack of the radial gap between the prop tip and the lip-duct throat (cad/frame_b/out/checks.json):
% the nominal gap, each term removed in turn, the worst case with every term at once, the root sum square value,
% and the minimum allowed (cad/frame_b/params.json). A tolerance estimate: nothing is printed or measured.

addpath(fileparts(fileparts(mfilename('fullpath'))));    % tools/figures: the pf_ helpers
T = rec_read('chart_tip_clearance');
S = pf_style();

B = T(T.panel == "step", :);                             % each bar runs from x (mm) to y (mm)
n = height(B);
isResult = B.series == "worst" | B.series == "rss";
row = (n:-1:1)' + 0.45 * ~isResult;                      % a small gap above the two result rows
x0 = B.x; x1 = B.y;
allowed = pf_meta(T, 'allowed_mm');

f = pf_figure(5.2, 3.2);
ax = pf_axes(f, [0.385 0.165 0.50 0.74]);     % right margin holds the 0.850 mm label
xl = [0 0.9];
yl = [0.45 max(row) + 0.55];
hb = 0.58;                                               % bar height, rows
xlim(ax, xl); ylim(ax, yl);
xticks(ax, 0:0.2:0.8);
ax.XGrid = 'on';
for i = 1:n
    isTerm = x0(i) ~= 0;
    if B.series(i) == "worst"
        col = S.accent;
    elseif isTerm
        col = S.dark;                                    % clearance taken away by this term
    else
        col = S.mid;
    end
    rec_hbar(ax, row(i), min(x0(i), x1(i)), max(x0(i), x1(i)), hb, col);
    if i < n && ~isResult(i + 1)                         % carry the remaining clearance down to the next term
        plot(ax, [x1(i) x1(i)], [row(i) - hb / 2, row(i + 1) + hb / 2], '-', 'Color', S.mid, 'LineWidth', 0.5);
    end
    if isTerm && x0(i) == x1(i)                          % a term of zero: mark where the stack stands
        plot(ax, [x1(i) x1(i)], row(i) + hb / 2 * [-1 1], '-', 'Color', S.dark, 'LineWidth', 1.0);
    end
    if isTerm && x0(i) == x1(i)
        str = '0.000';
    elseif isTerm
        str = sprintf('-%.3f', x0(i) - x1(i));
    else
        str = sprintf('%.3f mm', x1(i));
    end
    pf_label(ax, max(x0(i), x1(i)), row(i), str, S.ink, 'left', 'middle', 4, 0);
end
plot(ax, [allowed allowed], yl, '--', 'Color', S.ink, 'LineWidth', 0.8);
pf_label(ax, allowed, yl(2), sprintf('minimum allowed, %.2f mm', allowed), S.ink, 'center', 'bottom', 0, 3);
rec_rowlabels(ax, row, cellstr(B.label), repmat({S.ink}, n, 1));
xlabel(ax, 'radial tip clearance, tolerance estimate (mm)');

rec_export(f, 'chart_tip_clearance');
