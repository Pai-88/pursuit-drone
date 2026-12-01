function hz = da_dyn_place(c, N, S0)
%DA_DYN_PLACE  Where the dynamic notches settle: the strongest residual peaks inside their range.
%   S0 is the stack without dynamic notches. Candidates are the frame modes and the rotor lines.
n = c.dyn_notch_count;
hz = [];
if n == 0, return; end
lo = c.dyn_notch_min_hz; hi = min(c.dyn_notch_max_hz, N.fs / 2);
fl = mean(N.line_f, 2);
cand = [N.mode_hz(:); fl(:)];
pw = [N.mode_rms(:).^2; N.line_p(:)];
keep = cand >= lo & cand <= hi;
cand = cand(keep); pw = pw(keep);
if isempty(cand)
    hz = lo + (0.5:n - 0.5) * (hi - lo) / n;
    return
end
r = pw .* abs(da_sosresp(S0.g, cand, N.fs)).^2;
[~, i] = sort(r, 'descend');
hz = cand(i(1:min(n, numel(i))))';
if numel(hz) < n
    hz = [hz, lo + (0.5:(n - numel(hz)) - 0.5) * (hi - lo) / (n - numel(hz))];
end
% the firmware finds peaks on a 72-bin spectrum, so a notch does not land exactly on the line (est: 0.35 bin off)
res = N.fs / max(1, floor(N.fs / 2 / hi)) / 72;
hz = min(max(hz + 0.35 * res, lo), hi);
end
