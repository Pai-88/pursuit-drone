function [T, info] = ht_steady(M, p, S, cal, Q, T0)
%HT_STEADY  Steady state of the network for one segment state, charge held at Q (mAh).
%   [T, info] = ht_steady(M, p, S, cal, Q, T0)   T in K. Newton iteration on the same right-hand
%   side as the transient (ht_rhs), finite-difference Jacobian; used as a check of the
%   transient runs and for the fast Monte Carlo of the bench case.
N = M.N;
if nargin < 6 || isempty(T0), T0 = S.Tamb + 20 * ones(N, 1); end
T = T0(:);
f = @(T) resid(T, M, p, S, cal, Q);
r = f(T); info.iter = 0;
for it = 1:60
    J = zeros(N);
    for k = 1:N
        d = 1e-3 * max(1, abs(T(k) - S.Tamb));
        Tp = T; Tp(k) = Tp(k) + d;
        J(:, k) = (f(Tp) - r) / d;
    end
    dT = -J \ r;
    lam = 1;
    while lam > 1 / 64
        Tn = T + lam * dT; rn = f(Tn);
        if norm(rn) < norm(r), break; end
        lam = lam / 2;
    end
    T = Tn; r = rn; info.iter = it;
    if max(abs(dT)) < 1e-7, break; end
end
info.res = max(abs(r));
end

function r = resid(T, M, p, S, cal, Q)
y = [T; Q; 0; 0];
dy = ht_rhs(0, y, M, p, S, cal);
r = dy(1:M.N) .* (M.C0 .* ht_cpratio(M.ck, T));      % W: net heat into each node
end
