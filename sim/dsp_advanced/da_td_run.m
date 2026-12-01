function Y = da_td_run(P, c, X, u)
%DA_TD_RUN  Class A stack in the time domain with DSP System Toolbox filters.
%   The RPM notches follow X.ftel every millisecond; the dynamic notches follow a 72-bin spectrum of their own
%   input, peak picked and smoothed as in flight/dyn_notch_filter.c. u is the input (default X.noise).
if nargin < 4, u = X.noise; end
fs = X.fs; n = numel(u);
ch = P.chip.(X.chip);
c0 = c; c0.rpm_filter_harmonics = 0; c0.dyn_notch_count = 0;
S = da_stack(c0, fs, ch.hw_fc, P.throttle, X.N.f1, []);
if isfield(X, 'nosensor') && X.nosensor        % a logged gyro has already passed the sensor filter
    keep = ~strcmp(S.names, 'sensor');
    S.g = S.g(keep, :); S.names = S.names(keep);
end
isA = ismember(S.names, {'sensor', 'gyro LPF2'});
x = run_sos(S.g(isA, :), u);
% RPM notches
nh = c.rpm_filter_harmonics;
active = find(c.rpm_filter_weights(1:nh) > 0);
blk = max(1, round(fs * 1e-3));
nb = floor(n / blk);
if ~isempty(active)
    rpm = dsp.SOSFilter('CoefficientSource', 'Input port', 'Structure', 'Direct form II transposed');
    y = zeros(n, 1);
    for b = 1:nb
        i = (b - 1) * blk + (1:blk);
        [num, den] = rpm_coeffs(c, X.ftel(i(1), :), active, fs);
        y(i) = rpm(x(i), num, den);
    end
    if nb * blk < n, y(nb * blk + 1:n) = x(nb * blk + 1:n); end
    x = y;
end
if any(~isA), x = run_sos(S.g(~isA, :), x); end
% dynamic notches
if c.dyn_notch_count > 0
    x = run_dyn(c, x, fs, blk);
end
Y.yP = x;
Y.yD = run_sos(S.d, x);
end

function y = run_sos(sos, x)
if isempty(sos), y = x; return; end
o = dsp.SOSFilter('Numerator', sos(:, 1:3), 'Denominator', sos(:, 4:6), 'Structure', 'Direct form II transposed');
y = o(x);
end

function [num, den] = rpm_coeffs(c, f1, active, fs)
na = numel(active) * numel(f1);
num = zeros(na, 3); den = zeros(na, 3);
k = 0;
Q = c.rpm_filter_q / 100;
for h = active(:)'
    for m = 1:numel(f1)
        k = k + 1;
        f0 = min(max(h * f1(m), c.rpm_filter_min_hz), 0.48 * fs);
        w = c.rpm_filter_weights(h) / 100;
        mg = f0 - c.rpm_filter_min_hz;
        if mg < c.rpm_filter_fade_range_hz, w = w * mg / c.rpm_filter_fade_range_hz; end
        g = tan(pi * f0 / fs); q = 1 / Q; d0 = 1 + q * g + g^2;
        num(k, :) = [1 + (1 - w) * q * g + g^2, 2 * g^2 - 2, 1 - (1 - w) * q * g + g^2] / d0;
        den(k, :) = [1, (2 * g^2 - 2) / d0, (1 - q * g + g^2) / d0];
    end
end
end

function y = run_dyn(c, x, fs, blk)
n = numel(x); cnt = c.dyn_notch_count;
lo = c.dyn_notch_min_hz; hi = min(max(lo, c.dyn_notch_max_hz), fs / 2);
sc = max(1, floor(fs / 2 / hi));
fsd = fs / sc; res = fsd / 72;
bin0 = max(1, round(lo / res)); bin1 = min(35, round(hi / res));
cf = (0.5:cnt - 0.5) * (hi - lo) / cnt + lo;
Q = c.dyn_notch_q / 100;
o = dsp.SOSFilter('CoefficientSource', 'Input port', 'Structure', 'Direct form II transposed');
win = hann(72, 'periodic');
upd = max(1, round(0.010 * fs / blk));          % retune every 10 ms
dtu = upd * blk / fs;
y = zeros(n, 1);
nb = floor(n / blk);
[num, den] = notch_set(cf, Q, fs);
for b = 1:nb
    i = (b - 1) * blk + (1:blk);
    if mod(b, upd) == 0 && i(end) >= 72 * sc
        seg = x(i(end) - 72 * sc + 1:i(end));
        seg = mean(reshape(seg, sc, 72), 1)';
        A = abs(fft((seg - mean(seg)) .* win)).^2;
        A = A(1:37);                            % bins 0..36, index = bin + 1
        rng = (bin0:bin1) + 1;
        thr = mean(A(rng));
        pk = rng(A(rng) > A(rng - 1) & A(rng) >= A(min(rng + 1, 37)) & A(rng) > thr);
        [~, ord] = sort(A(pk), 'descend');
        pk = pk(ord(1:min(cnt, numel(ord))));
        pk = sort(pk);
        for p = 1:numel(pk)
            y0 = A(pk(p) - 1); y1 = A(pk(p)); y2 = A(min(pk(p) + 1, 37));
            den2 = 2 * (y0 - 2 * y1 + y2);
            mb = pk(p) - 1;
            if den2 ~= 0, mb = mb + (y0 - y2) / den2; end
            fc = min(max(mb * res, lo), hi);
            [~, near] = min(abs(cf - fc));
            mult = min(max(A(pk(p)) / thr, 1), 10);
            wg = 2 * pi * 4 * mult * dtu; k = wg / (wg + 1);
            cf(near) = cf(near) + k * (fc - cf(near));
        end
        [num, den] = notch_set(cf, Q, fs);
    end
    y(i) = o(x(i), num, den);
end
if nb * blk < n, y(nb * blk + 1:n) = x(nb * blk + 1:n); end
end

function [num, den] = notch_set(cf, Q, fs)
g = tan(pi * cf(:) / fs); q = 1 / Q; d0 = 1 + q * g + g.^2;
num = [(1 + g.^2) ./ d0, (2 * g.^2 - 2) ./ d0, (1 + g.^2) ./ d0];
den = [ones(size(g)), (2 * g.^2 - 2) ./ d0, (1 - q * g + g.^2) ./ d0];
end
