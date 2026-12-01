function h = ac_text(ax, x, y, str, fs, col, ha, va, varargin)
%AC_TEXT  Plain text at (x, y) points: Avenir, no TeX, given size, colour and alignment.
S = pf_style();
if nargin < 5 || isempty(fs), fs = S.fs; end
if nargin < 6 || isempty(col), col = S.ink; end
if nargin < 7 || isempty(ha), ha = 'center'; end
if nargin < 8 || isempty(va), va = 'middle'; end
h = text(ax, x, y, str, 'FontName', S.font, 'FontSize', fs, 'Color', col, 'HorizontalAlignment', ha, ...
         'VerticalAlignment', va, 'Interpreter', 'none', 'Clipping', 'off', varargin{:});
end
