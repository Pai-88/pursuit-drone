function U = ht_energy(M, T)
%HT_ENERGY  Heat stored in the network relative to 25 C, J (all copies counted).
%   U = sum over nodes of mult x C0 x [H(T) / cp(298.15 K)], H the integral of cp from ht_cp.
U = 0;
for k = 0:4
    m = M.ck == k;
    if ~any(m), continue; end
    if k == 0
        h = T(m) - 298.15;
    else
        [~, H] = ht_cp(k, T(m)); h = H / ht_cp(k, 298.15);
    end
    U = U + sum(M.mult(m) .* M.C0(m) .* h);
end
end
