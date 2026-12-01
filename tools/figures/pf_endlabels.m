function pf_endlabels(ax, x, y, labels, colors, gap_pt)
%PF_ENDLABELS  Label each series in its own colour at its line end.
%   x, y     end points in data units, one per series
%   labels   cell array of strings
%   colors   cell array of RGB triples
%   gap_pt   minimum vertical spacing between labels in points (default 10)
%   Labels that would overlap are spread apart vertically about their mean
%   position, keeping their order. Set the axis limits before calling.
if nargin < 6, gap_pt = 10; end
S = pf_style();
n = numel(x);
old = ax.Units; ax.Units = 'points'; h = ax.Position(4); ax.Units = old;
yl = ax.YLim;
isLog = strcmp(ax.YScale, 'log');
if isLog, f = @log10; g = @(v) 10.^v; else, f = @(v) v; g = @(v) v; end
lo = f(yl(1)); hi = f(yl(2));
ypt = (f(y(:)) - lo) / (hi - lo) * h;      % data -> points from axis bottom
[ys, order] = sort(ypt);
want = ys;
for i = 2:n
    ys(i) = max(ys(i), ys(i-1) + gap_pt);
end
ys = ys - (mean(ys) - mean(want)) * (n > 1);  % keep the group centred
for i = 2:n
    ys(i) = max(ys(i), ys(i-1) + gap_pt);
end
ypos = zeros(n, 1); ypos(order) = ys;
for i = 1:n
    yd = g(lo + ypos(i) / h * (hi - lo));
    text(ax, x(i), yd, ['  ' labels{i}], 'Color', colors{i}, ...
         'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
         'FontName', S.font, 'FontSize', S.fs, 'Clipping', 'off');
end
end
