function ss_note(f, extra)
%SS_NOTE  The small provenance line every SIL figure carries, bottom left.
S = pf_style();
ss_fit(f);                                    % room for the note, labels inside the figure
str = 'simulation, estimated plant';
if nargin > 1 && ~isempty(extra), str = [str '; ' extra]; end
annotation(f, 'textbox', [0.012 0.0 0.97 0.035], 'String', str, 'EdgeColor', 'none', ...
    'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 1.5, 'VerticalAlignment', 'bottom', ...
    'HorizontalAlignment', 'left', 'Margin', 1, 'Interpreter', 'none');
end
