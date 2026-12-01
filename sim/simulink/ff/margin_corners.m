function T = margin_corners(L, rstds)
%MARGIN_CORNERS  Worst margins of a law over the corners: latency 45, 58, 100, 150 ms, drag 0.05, 0.10, 0.15, mass 125, 131 g, rate lag
%   20, 40 ms, flow scale -10, 0, +10 %, range noise rstds (default 0.04 and 0.09 m).
if nargin < 2, rstds = [0.04 0.09]; end
T = [Inf Inf Inf Inf]; 
for lat = [.045 .0575 .1 .15], for dr = [.05 .1 .15], for m = [.125 .131], for tr = [.02 .04], for fe = [-.1 0 .1], for rs = rstds
    [pm, gm, al, ~, dl] = ff_margin(L, struct('lat', lat, 'drag', dr, 'm', m, 'tauR', tr, 'fe', fe, 'rstd', rs));
    T = min(T, [pm gm al dl]);
    if strcmp(L.law, 'cur') && fe ~= 0, break; end
end, end, end, end, end, end
end
