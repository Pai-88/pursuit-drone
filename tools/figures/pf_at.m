function yv = pf_at(x, y, xq)
%PF_AT  y of the sample whose x is nearest xq (curves with repeated x).
[~, i] = min(abs(x - xq));
yv = y(i);
end
