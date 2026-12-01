function R = da_margins_all(P, cfg, C, f1, hfun)
%DA_MARGINS_ALL  Worst rate-loop and attitude-loop margins of a class A stack over a corner list.
%   The dynamic notches sit at the bottom of their range, the worst place for phase. R.each = [PM GM PMatt GMatt].
if nargin < 4 || isempty(f1), f1 = 465 * [0.97 0.99 1.01 1.03]; end
if nargin < 5, hfun = struct(); end
n = numel(C);
E = zeros(n, 4);
stacks = struct();
for k = 1:n
    c = C(k);
    key = [c.chip '_' c.curve];
    if ~isfield(stacks, key)
        ch = P.chip.(c.chip);
        stacks.(key) = da_stack(cfg, ch.fs, ch.hw_fc, P.ops.(c.curve).throttle, f1, da_dyn_worst(cfg, ch.fs));
        if isfield(hfun, c.chip), stacks.(key).Hfun = hfun.(c.chip); end
    end
    fg = logspace(log10(0.5), log10(min(900, 0.49 * stacks.(key).fs)), 900)';
    o = da_loop(P, stacks.(key), c.chip, c.axis, c.tau, c.mcase, c.mscale, c.dboost, c.curve, fg);
    [E(k, 1), E(k, 2)] = da_margin(o.L, fg);
    [E(k, 3), E(k, 4)] = da_margin(o.Lang, fg);
end
R.each = E;
[R.pm_rate, i1] = min(E(:, 1)); R.gm_rate = min(E(:, 2)); R.pm_ang = min(E(:, 3)); [R.gm_ang, i2] = min(E(:, 4));
R.pm_rate_at = lbl(C(i1)); R.gm_ang_at = lbl(C(i2));
R.pass = E(:, 1) >= 45 & E(:, 2) >= 6 & E(:, 3) >= 45 & E(:, 4) >= 6;
R.n_pass = sum(R.pass); R.n = n;
end

function s = lbl(c)
s = sprintf('%s %s lag %.0f ms D%s %s x%.2f curve %s', c.chip, c.axis, c.tau * 1000, char('b' + c.dboost), c.mcase, c.mscale, c.curve);
end
