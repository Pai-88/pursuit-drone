function r = ht_cpratio(kind, T)
%HT_CPRATIO  cp(T) / cp(298.15 K) for each node's material kind (ht_cp); 1 for kind 0.
r = ones(size(T));
for k = 1:4
    m = kind == k;
    if any(m)
        r(m) = ht_cp(k, T(m)) / ht_cp(k, 298.15);
    end
end
end
