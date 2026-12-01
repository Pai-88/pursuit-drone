function [x, y] = pf_get(T, panel, series)
%PF_GET  One series from a long-format table, as column vectors.
k = T.panel == panel & T.series == series;
if ~any(k)
    error('pf_get:missing', 'no rows for %s / %s', panel, series);
end
x = T.x(k); y = T.y(k);
end
