function p = rec_hbar(ax, row, x0, x1, h, color)
%REC_HBAR  Horizontal bar from x0 to x1, centred on row, h rows tall.
p = fill(ax, [x0 x1 x1 x0], row + h / 2 * [-1 -1 1 1], color, 'EdgeColor', 'none');
end
