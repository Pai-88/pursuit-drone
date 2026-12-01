function el_note(f, str, y0)
%EL_NOTE  Grey footnote under the axes (figure-normalised bottom edge y0, default 0.005).
if nargin < 3, y0 = 0.005; end
S = pf_style();
annotation(f, 'textbox', [0.10 y0 0.88 0.06], 'String', str, 'EdgeColor', 'none', ...
    'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
    'VerticalAlignment', 'bottom', 'Margin', 0, 'Interpreter', 'none');
end
