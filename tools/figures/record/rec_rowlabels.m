function rec_rowlabels(ax, row, labels, colors)
%REC_ROWLABELS  Row names to the left of the axes, one per row, each in its own colour.
%   Replaces the y tick labels where rows differ in colour. Set the axis limits before calling.
ax.YTick = [];
for i = 1:numel(row)
    pf_label(ax, ax.XLim(1), row(i), labels{i}, colors{i}, 'right', 'middle', -6, 0);
end
end
