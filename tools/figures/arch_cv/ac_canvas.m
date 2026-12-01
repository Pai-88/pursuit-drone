function [f, ax] = ac_canvas(W, H)
%AC_CANVAS  White figure W x H points with one invisible axes whose data units are points (origin bottom left).
%   Drawings placed in these units print at their own size: a 8.5 pt label is 8.5 pt in the PDF.
f = pf_figure(W / 72, H / 72);
ax = axes(f, 'Units', 'normalized', 'Position', [0 0 1 1]);
hold(ax, 'on');
axis(ax, 'off');
set(ax, 'XLim', [0 W], 'YLim', [0 H], 'DataAspectRatio', [1 1 1], 'Clipping', 'off');
end
