function d = da_dyn_worst(cfg, fs)
%DA_DYN_WORST  Worst case for phase: dynamic notches at the bottom of their range, one spectrum bin apart.
n = cfg.dyn_notch_count;
if n == 0, d = []; return; end
res = fs / max(1, floor(fs / 2 / cfg.dyn_notch_max_hz)) / 72;
d = cfg.dyn_notch_min_hz + (0:n - 1) * res;
end
