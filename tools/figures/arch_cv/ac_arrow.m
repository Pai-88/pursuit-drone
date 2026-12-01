function ac_arrow(ax, P, col, lw, ls, head)
%AC_ARROW  Polyline through the rows of P (points) with a small filled head at the last point.
%   The last segment stops at the base of the head, so the line never shows through its tip.
S = pf_style();
if nargin < 3 || isempty(col), col = S.ink; end
if nargin < 4 || isempty(lw), lw = 0.7; end
if nargin < 5 || isempty(ls), ls = '-'; end
if nargin < 6 || isempty(head), head = [5 2.1]; end
d = P(end, :) - P(end - 1, :);
d = d / norm(d);
n = [-d(2) d(1)];
tip = P(end, :);
base = tip - head(1) * d;
Q = P; Q(end, :) = base;
plot(ax, Q(:, 1), Q(:, 2), ls, 'Color', col, 'LineWidth', lw);
H = [tip; base + head(2) * n; base - head(2) * n];
patch(ax, H(:, 1), H(:, 2), col, 'EdgeColor', 'none');
end
