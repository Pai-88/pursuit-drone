function S = da_stack(c, fs, hw_fc, throttle, f1, dyn_hz)
%DA_STACK  One Betaflight filter stack as second-order sections, coefficients as in common/filter.c.
%   S.g   gyro path up to the signal the P term reads, S.d the extra D-term sections, both [b0 b1 b2 1 a1 a2].
%   f1      1/rev of each motor, Hz.   dyn_hz   where the dynamic notches sit (default: firmware start positions).
if nargin < 6 || isempty(dyn_hz)
    n = c.dyn_notch_count;
    dyn_hz = (0.5:1:n - 0.5) * (c.dyn_notch_max_hz - c.dyn_notch_min_hz) / max(n, 1) + c.dyn_notch_min_hz;
end
if isfield(c, 'gyro_hardware_lpf') && strcmp(c.gyro_hardware_lpf, 'OPTION_1')
    if hw_fc == 258, hw_fc = 536; else, hw_fc = 2 * hw_fc; end     % ICM AAF 536 Hz; BMI270 OSR2 (est)
end
g = zeros(0, 6); names = {};
[b, a] = butter(2, min(hw_fc / (fs / 2), 0.99));
g = [g; b a]; names{end + 1} = 'sensor';
if c.gyro_lpf2_static_hz > 0
    s = lp(c.gyro_lpf2_type, c.gyro_lpf2_static_hz, fs);
    g = [g; s]; names(end + 1:end + size(s, 1)) = {'gyro LPF2'};
end
for h = 1:c.rpm_filter_harmonics
    wh = c.rpm_filter_weights(h) / 100;
    if wh <= 0, continue; end
    for m = 1:numel(f1)
        f0 = min(max(h * f1(m), c.rpm_filter_min_hz), 0.48 * fs);
        w = wh;
        margin = f0 - c.rpm_filter_min_hz;
        if margin < c.rpm_filter_fade_range_hz
            w = w * margin / c.rpm_filter_fade_range_hz;
        end
        g = [g; notch(f0, c.rpm_filter_q / 100, w, fs)]; %#ok<AGROW>
        names{end + 1} = sprintf('RPM m%d h%d', m, h); %#ok<AGROW>
    end
end
if c.gyro_notch1_hz > 0 && c.gyro_notch1_cutoff > 0
    g = [g; notch(c.gyro_notch1_hz, nq(c.gyro_notch1_hz, c.gyro_notch1_cutoff), 1, fs)];
    names{end + 1} = 'gyro notch 1';
end
if c.gyro_notch2_hz > 0 && c.gyro_notch2_cutoff > 0
    g = [g; notch(c.gyro_notch2_hz, nq(c.gyro_notch2_hz, c.gyro_notch2_cutoff), 1, fs)];
    names{end + 1} = 'gyro notch 2';
end
S.fc_g1 = dynfc(throttle, c.gyro_lpf1_dyn_min_hz, c.gyro_lpf1_dyn_max_hz, c.gyro_lpf1_dyn_expo, c.gyro_lpf1_static_hz);
if S.fc_g1 > 0
    s = lp(c.gyro_lpf1_type, S.fc_g1, fs);
    g = [g; s]; names(end + 1:end + size(s, 1)) = {'gyro LPF1'};
end
for k = 1:min(c.dyn_notch_count, numel(dyn_hz))
    g = [g; notch(dyn_hz(k), c.dyn_notch_q / 100, 1, fs)]; %#ok<AGROW>
    names{end + 1} = sprintf('dyn notch %d', k); %#ok<AGROW>
end
d = zeros(0, 6);
if c.dterm_notch_hz > 0 && c.dterm_notch_cutoff > 0
    d = [d; notch(c.dterm_notch_hz, nq(c.dterm_notch_hz, c.dterm_notch_cutoff), 1, fs)];
end
S.fc_d1 = dynfc(throttle, c.dterm_lpf1_dyn_min_hz, c.dterm_lpf1_dyn_max_hz, c.dterm_lpf1_dyn_expo, c.dterm_lpf1_static_hz);
if S.fc_d1 > 0, d = [d; lp(c.dterm_lpf1_type, S.fc_d1, fs)]; end
if c.dterm_lpf2_static_hz > 0, d = [d; lp(c.dterm_lpf2_type, c.dterm_lpf2_static_hz, fs)]; end
S.g = g; S.d = d; S.fs = fs; S.names = names;
end

function q = nq(f0, fc)
q = f0 * fc / (f0^2 - fc^2);               % filterGetNotchQ
end

function fc = dynfc(T, lo, hi, expo, static)
if lo > 0
    if expo > 0
        fc = (hi - lo) * (T * (1 - T) * expo / 10 + T) + lo;   % dynLpfCutoffFreq
    else
        fc = max(T * hi, lo);
    end
else
    fc = static;
end
end

function s = lp(type, fc, fs)
switch upper(type)
    case 'PT1', s = pts(fc, fs, 1, 1);
    case 'PT2', s = pts(fc, fs, 2, 1.553773974);
    case 'PT3', s = pts(fc, fs, 3, 1.961459177);
    case 'BIQUAD'                          % FILTER_SVF, a TPT Butterworth: same transfer function as the bilinear form
        [b, a] = butter(2, min(fc / (fs / 2), 0.95));
        s = [b a];
    otherwise, error('da_stack: unknown lowpass %s', type);
end
end

function s = pts(fc, fs, n, corr)
w = 2 * pi * fc * corr / fs;
k = w / (w + 1);
s = repmat([k 0 0 1 k - 1 0], n, 1);
end

function s = notch(f0, Q, w, fs)
g = tan(pi * f0 / fs);
q = 1 / Q;
d0 = 1 + q * g + g^2;
b = [1 + (1 - w) * q * g + g^2, 2 * g^2 - 2, 1 - (1 - w) * q * g + g^2] / d0;
a = [1, (2 * g^2 - 2) / d0, (1 - q * g + g^2) / d0];
s = [b a];
end
