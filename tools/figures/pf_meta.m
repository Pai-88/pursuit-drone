function v = pf_meta(T, key)
%PF_META  A single constant stored as a panel == "meta" row.
k = T.panel == "meta" & T.series == key;
if ~any(k)
    error('pf_meta:missing', 'no meta value %s', key);
end
v = T.y(find(k, 1));
end
