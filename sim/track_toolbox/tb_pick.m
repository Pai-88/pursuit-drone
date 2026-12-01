function best = tb_pick(T, prefix)
%TB_PICK  The tuning chosen from a sweep, by a rule fixed before the evaluation seeds were run: the highest mean time in
%   band; within 0.005 of it, the fewest runs under the 2.0 m floor, then the lowest range RMS.
i = find(startsWith(T.name, prefix));
b = T.band(i);
k = i(b >= max(b) - 0.005);
[~, o] = sortrows([T.floor_viol(k), T.r_rms(k)]);
best = T.name(k(o(1)));
end
