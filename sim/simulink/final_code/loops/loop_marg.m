function m = loop_marg(w, L)
%LOOP_MARG  old/lib/loop_margins plus the symmetric disk margin (alpha = 1 / max |S - 1/2|; dB and deg as pt_eval).
m = loop_margins(w, L);
S = 1 ./ (1 + L); al = min(1 / max(abs(S(:) - 0.5)), 1.999); m.alpha = al;
m.dgm = 20 * log10((2 + al) / (2 - al)); m.dpm = 2 * atand(al / 2);
if isnan(m.pm_deg), m.pm_deg = Inf; m.dm_s = Inf; end
k = m.all_pm > 0; m.dm_s = min([m.all_pm(k) * pi / 180 ./ m.all_wc(k), Inf]);
end
