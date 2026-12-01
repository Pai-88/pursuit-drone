function [pm, gm, fpm, fgm] = da_margin(L, f)
%DA_MARGIN  Worst phase and gain margin of an open loop on a frequency grid, every crossing counted.
%   Delay margin is not used. L is the loop with negative feedback closed around it.
m = abs(L);
ph = unwrap(angle(L));
ic = find((m(1:end-1) - 1) .* (m(2:end) - 1) <= 0);
pm = inf; fpm = NaN;
for k = ic(:)'
    t = (1 - m(k)) / (m(k + 1) - m(k));
    p = ph(k) + t * (ph(k + 1) - ph(k));
    v = mod(p * 180 / pi + 180 + 180, 360) - 180;      % margin in -180..180
    if abs(v) < abs(pm), pm = v; fpm = f(k) + t * (f(k + 1) - f(k)); end
end
n = floor((ph + pi) / (2 * pi));
ig = find(diff(n) ~= 0);
gm = inf; fgm = NaN;
for k = ig(:)'
    target = (max(n(k), n(k + 1))) * 2 * pi - pi;
    t = (target - ph(k)) / (ph(k + 1) - ph(k));
    a = exp(log(m(k)) + t * (log(m(k + 1)) - log(m(k))));
    v = -20 * log10(a);
    if v < gm, gm = v; fgm = f(k) + t * (f(k + 1) - f(k)); end
end
end
