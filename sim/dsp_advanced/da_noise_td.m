function X = da_noise_td(P, chipname, varargin)
%DA_NOISE_TD  Time series of the gyro noise model, one axis, deg/s, at the gyro rate.
%   Scenario 'follow': hover with rpm swinging in follow manoeuvres. Scenario 'spinup': 1/rev swept 75 to 161 Hz.
%   Options rpm_err (fraction) and dropout (true) corrupt the rpm reference the filters see, not the vibration.
o = struct('T', 4, 'seed', 1, 'scenario', 'follow', 'line_scale', 1, 'frame_scale', 1, 'mcase', 'free', 'f1_scale', 1, ...
    'mscale', 1, 'rpm_err', 0, 'dropout', false, 'rpm_lpf_hz', 150, 'follow', 1);
for k = 1:2:numel(varargin), o.(varargin{k}) = varargin{k + 1}; end
N = da_noise_model(P, chipname, 'line_scale', o.line_scale, 'frame_scale', o.frame_scale, 'mcase', o.mcase, 'mscale', o.mscale, 'f1_scale', o.f1_scale);
fs = N.fs; n = round(o.T * fs); t = (0:n - 1)' / fs;
rs = RandStream('mt19937ar', 'Seed', o.seed);
white = N.nd * sqrt(fs / 2) * randn(rs, n, 1);
if strcmp(o.scenario, 'follow')
    ph0 = 2 * pi * rand(rs, 4, 1);
    common = o.follow * 0.05 * sin(2 * pi * 0.7 * t + ph0(1));
    ftrue = zeros(n, 4);
    for m = 1:4
        ftrue(:, m) = N.f1(m) * (1 + common + o.follow * (N.followdev - 0.05) * sin(2 * pi * 1.9 * t + ph0(m)));
    end
else
    fsw = 75 + (161 - 75) * t / o.T;
    ftrue = fsw .* [0.98 0.99 1.01 1.02];
end
line = zeros(n, 1);
for m = 1:4
    th = 2 * pi * cumsum(ftrue(:, m)) / fs + 2 * pi * rand(rs);
    for h = 1:3
        line = line + N.harm_amp(h) * sin(h * th + 2 * pi * rand(rs));
    end
end
frame = zeros(n, 1);
for k = 1:numel(N.mode_hz)
    w0 = 2 * pi * N.mode_hz(k) / fs;
    r = exp(-N.mode_zeta * w0);
    a = [1, -2 * r * cos(w0 * sqrt(1 - N.mode_zeta^2)), r^2];
    u = randn(rs, n + 4000, 1);
    v = filter(1, a, u);
    v = v(4001:end);
    frame = frame + N.mode_rms(k) * v / std(v);
end
if strcmp(o.scenario, 'spinup')      % the sweep drives the frame resonances in turn (est)
    drive = sin(2 * pi * cumsum(ftrue(:, 1)) / fs);
    res = zeros(n, 1);
    for k = 1:numel(N.mode_hz)
        w0 = 2 * pi * N.mode_hz(k) / fs;
        r = exp(-N.mode_zeta * w0);
        a = [1, -2 * r * cos(w0), r^2];
        v = filter(2 * N.mode_zeta * sum(a), a, drive);    % unit gain at resonance, independent of the sample rate
        res = res + sqrt(2) * N.mode_rms(k) * v;
    end
    frame = frame + res;
end
% true body motion for the estimation-error score: 30 deg/s rms, first order at 8 Hz (est)
wm = 2 * pi * 8 / fs; km = wm / (1 + wm);
tr = filter(km, [1 km - 1], randn(rs, n + 4000, 1));
tr = tr(4001:end); tr = 30 * (tr - mean(tr)) / std(tr);
% rpm reference seen by the firmware: 1 ms late, PT1, optional error and dropouts
d = max(1, round(1e-3 * fs));
ftel = [repmat(ftrue(1, :), d, 1); ftrue(1:end - d, :)];
wl = 2 * pi * o.rpm_lpf_hz / fs; kl = wl / (1 + wl);
ftel = filter(kl, [1 kl - 1], ftel - ftel(1, :)) + ftel(1, :);
ftel = ftel * (1 + o.rpm_err);
if o.dropout
    hold = mod(t, 1.0) > 0.75;           % telemetry lost for 250 ms in every second (est)
    for k = 2:n
        if hold(k), ftel(k, :) = ftel(k - 1, :); end
    end
end
X = struct('t', t, 'fs', fs, 'noise', white + line + frame, 'white', white, 'line', line, 'frame', frame, ...
    'truth', tr, 'ftrue', ftrue, 'ftel', ftel, 'chip', chipname, 'opts', o, 'N', N);
end
