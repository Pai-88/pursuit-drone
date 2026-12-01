function el_limit(ax, y, str, xfrac, side)
%EL_LIMIT  Horizontal limit line across the axes with its label written on it.
%   y      level in data units
%   str    label
%   xfrac  where the label starts, as a fraction of the axis width (default 0.02)
%   side   'above' (default) or 'below' the line
if nargin < 4 || isempty(xfrac), xfrac = 0.02; end
if nargin < 5, side = 'above'; end
S = pf_style();
xl = ax.XLim;
plot(ax, xl, [y y], '--', 'Color', S.dark, 'LineWidth', 0.8);
if strcmp(ax.XScale, 'log')
    x = 10.^(log10(xl(1)) + xfrac * diff(log10(xl)));
else
    x = xl(1) + xfrac * diff(xl);
end
if strcmp(side, 'above'), va = 'bottom'; dy = 1.5; else, va = 'top'; dy = -2; end
pf_label(ax, x, y, str, S.dark, 'left', va, 0, dy);
end
