function ss_vmark(ax, x, str, where, color)
%SS_VMARK  Dotted vertical guide at x with a small label at the top ('top') or bottom ('bottom') of the axes.
S = pf_style();
if nargin < 4 || isempty(where), where = 'top'; end
if nargin < 5, color = S.mid; end
yl = ax.YLim;
plot(ax, [x x], yl, ':', 'Color', color, 'LineWidth', 0.8);
if isempty(str), return; end
if strcmp(where, 'top'), y = yl(2); va = 'top'; else, y = yl(1); va = 'bottom'; end
text(ax, x, y, ['  ' str], 'Color', color, 'VerticalAlignment', va, 'FontSize', S.fs - 0.5, ...
     'FontName', S.font, 'Clipping', 'off');
end
