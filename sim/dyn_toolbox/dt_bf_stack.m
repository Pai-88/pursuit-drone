function S = dt_bf_stack(cfg)
%DT_BF_STACK  Betaflight 2026.6.2 gyro and D-term filter stack as DSP System Toolbox filter objects.
%   S = dt_bf_stack(cfg) builds one dsp.SOSFilter per filter, in Betaflight's processing order, for the settings
%   in cfg (see dt_bf_defaults). S.gyro lists the gyro path up to the signal the P and D terms read, S.dterm the
%   extra D-term filters. Coefficients follow the firmware source:
%     PT1: k = w / (w + 1), w = 2 pi fc dt (common/filter.c pt1FilterGain)
%     notch: state-variable, g = tan(pi f dt), Q and weight as in common/filter.c svfNotch and rpmNotch
%     dynamic lowpass: fc = (max - min) (T (1 - T) expo / 10 + T) + min (flight/pid.c dynLpfCutoffFreq)
%   The sensor's own anti-alias filter is a second-order lowpass at the data-sheet bandwidth (est for its shape).
fsg = cfg.fs_gyro;
fsp = fsg / cfg.pid_denom;
S.cfg = cfg;
S.fs_gyro = fsg;
S.fs_pid = fsp;
S.gyro = struct('name', {}, 'group', {}, 'fs', {}, 'obj', {}, 'fc', {});
S.dterm = S.gyro;

% sensor
[b, a] = butter(2, min(cfg.hw_fc_hz / (fsg / 2), 0.99));
S.gyro(end + 1) = blk(sprintf('sensor filter %.0f Hz', cfg.hw_fc_hz), 'sensor', fsg, sos_of(b, a), cfg.hw_fc_hz);
S.sensor_delay_s = cfg.hw_delay_s;

% gyro lowpass 2, at the gyro sample rate
if cfg.gyro_lpf2_hz > 0
    S.gyro(end + 1) = blk(sprintf('gyro lowpass 2, PT1 %.0f Hz', cfg.gyro_lpf2_hz), 'gyro LPF2', fsg, ...
        pt1(cfg.gyro_lpf2_hz, fsg), cfg.gyro_lpf2_hz);
end

% RPM filter: one notch per motor and harmonic
for h = 1:cfg.rpm_harmonics
    for m = 1:numel(cfg.f1_hz)
        f0 = h * cfg.f1_hz(m);
        fc = min(max(f0, cfg.rpm_min_hz), 0.48 * fsp);
        margin = fc - cfg.rpm_min_hz;
        w = cfg.rpm_weights(h);
        if margin < cfg.rpm_fade_hz, w = w * margin / cfg.rpm_fade_hz; end
        S.gyro(end + 1) = blk(sprintf('RPM notch motor %d, %d/rev', m, h), 'RPM filter', fsp, ...
            notch(fc, cfg.rpm_q, w, fsp), fc);
    end
end

% static notches
for n = 1:size(cfg.static_notch, 1)
    f0 = cfg.static_notch(n, 1); fcut = cfg.static_notch(n, 2);
    Q = f0 * fcut / (f0^2 - fcut^2);
    S.gyro(end + 1) = blk(sprintf('static notch %.0f Hz', f0), 'static notch', fsp, notch(f0, Q, 1, fsp), f0);
end

% gyro lowpass 1, dynamic with throttle
fc1 = dyn_lpf(cfg.throttle, cfg.gyro_lpf1_dyn, cfg.gyro_lpf1_expo);
S.gyro(end + 1) = blk(sprintf('gyro lowpass 1, PT1 %.0f Hz', fc1), 'gyro LPF1', fsp, pt1(fc1, fsp), fc1);
S.gyro_lpf1_hz = fc1;

% dynamic notches
for n = 1:numel(cfg.dyn_notch_hz)
    S.gyro(end + 1) = blk(sprintf('dynamic notch %d, %.0f Hz', n, cfg.dyn_notch_hz(n)), 'dynamic notch', fsp, ...
        notch(cfg.dyn_notch_hz(n), cfg.dyn_q, 1, fsp), cfg.dyn_notch_hz(n));
end

% D-term filters
fd1 = dyn_lpf(cfg.throttle, cfg.dterm_lpf1_dyn, cfg.dterm_lpf1_expo);
S.dterm(end + 1) = blk(sprintf('D lowpass 1, PT1 %.0f Hz', fd1), 'D LPF1', fsp, pt1(fd1, fsp), fd1);
S.dterm_lpf1_hz = fd1;
if cfg.dterm_lpf2_hz > 0
    S.dterm(end + 1) = blk(sprintf('D lowpass 2, PT1 %.0f Hz', cfg.dterm_lpf2_hz), 'D LPF2', fsp, ...
        pt1(cfg.dterm_lpf2_hz, fsp), cfg.dterm_lpf2_hz);
end
end

function B = blk(name, group, fs, obj, fc)
B = struct('name', name, 'group', group, 'fs', fs, 'obj', obj, 'fc', fc);
end

function fc = dyn_lpf(T, range, expo)
fc = (range(2) - range(1)) * (T * (1 - T) * expo / 10 + T) + range(1);
end

function o = pt1(fc, fs)
w = 2 * pi * fc / fs;
k = w / (w + 1);
o = sos_of([k 0 0], [1 k - 1 0]);
end

function o = notch(f0, Q, weight, fs)
g = tan(pi * f0 / fs);
q = 1 / Q;
d0 = 1 + q * g + g^2;
b = [1 + (1 - weight) * q * g + g^2, 2 * g^2 - 2, 1 - (1 - weight) * q * g + g^2] / d0;
a = [1, (2 * g^2 - 2) / d0, (1 - q * g + g^2) / d0];
o = sos_of(b, a);
end

function o = sos_of(b, a)
b = [b(:)' zeros(1, 3 - numel(b))];
a = [a(:)' zeros(1, 3 - numel(a))];
o = dsp.SOSFilter('Structure', 'Direct form II transposed', 'Numerator', b, 'Denominator', a);
end
