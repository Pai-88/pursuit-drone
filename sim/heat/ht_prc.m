function q = ht_prc(v, pct)
%HT_PRC  Percentiles of the finite values of v (linear interpolation between order statistics,
%   the same definition as MATLAB's prctile: the i-th sorted value sits at 100 (i - 0.5) / n).
v = sort(v(isfinite(v(:))));
n = numel(v);
if n == 0, q = nan(size(pct)); return; end
if n == 1, q = v * ones(size(pct)); return; end
x = 100 * ((1:n)' - 0.5) / n;
q = interp1(x, v, min(max(pct, x(1)), x(end)));
end
