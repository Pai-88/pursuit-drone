function pf_label(ax, x, y, str, color, halign, valign, dx_pt, dy_pt)
%PF_LABEL  Direct label at a data point, offset by (dx_pt, dy_pt) points.
%   Used where a series cannot be labelled at its end (ROC curves all end at
%   (1, 1), histograms have no end) and for marked points such as the EER.
S = pf_style();
if nargin < 6 || isempty(halign), halign = 'left'; end
if nargin < 7 || isempty(valign), valign = 'middle'; end
if nargin < 8, dx_pt = 0; end
if nargin < 9, dy_pt = 0; end
old = ax.Units; ax.Units = 'points'; p = ax.Position; ax.Units = old;
xl = ax.XLim; yl = ax.YLim;
if strcmp(ax.XScale, 'log')
    x = 10.^(log10(x) + dx_pt / p(3) * diff(log10(xl)));
else
    x = x + dx_pt / p(3) * diff(xl);
end
if strcmp(ax.YScale, 'log')
    y = 10.^(log10(y) + dy_pt / p(4) * diff(log10(yl)));
else
    y = y + dy_pt / p(4) * diff(yl);
end
text(ax, x, y, str, 'Color', color, 'HorizontalAlignment', halign, ...
     'VerticalAlignment', valign, 'FontName', S.font, 'FontSize', S.fs, ...
     'Clipping', 'off');
end
