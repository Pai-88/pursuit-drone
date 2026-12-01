function N = da_noise_model(P, chipname, varargin)
%DA_NOISE_MODEL  Gyro noise at the sensor output, one axis, deg/s: spectrum form used for scoring and optimisation.
%   Sensor density: data sheet (spec). Rotor lines, spread, rpm motion and frame-mode levels are not measured: (est).
o = struct('line_scale', 1, 'frame_scale', 1, 'mcase', 'free', 'mscale', 1, 'f1_scale', 1);
for k = 1:2:numel(varargin), o.(varargin{k}) = varargin{k + 1}; end
chip = P.chip.(chipname);
fs = chip.fs;
N.fs = fs; N.chip = chipname; N.opts = o;
N.nd = chip.nd;
% rotors (est): hover 1/rev 465 Hz (392 to 565), motor to motor spread +/-3 %
N.f1 = 465 * [0.97 0.99 1.01 1.03] * o.f1_scale;
N.harm_amp = [6 4 2] * o.line_scale;       % deg/s peak per motor at 1, 2, 3 per rev (est)
N.spread = 0.015;                          % residual tracking error of the rpm reference, fraction (est)
N.followdev = 0.08;                        % rpm swing in follow manoeuvres, fraction (est)
M = P.modes.(o.mcase);
fm = M.f_hz(7:14)' * o.mscale;
sg = [1 1 -1 -1]';
w = zeros(1, 8);
for k = 1:8
    w(k) = abs(M.board(4, k + 6) * sum(sg .* squeeze(M.seat(:, 3, k + 6))));
end
w = max(w / max(w), 0.05);
N.mode_hz = fm;
N.mode_rms = 2.0 * o.frame_scale * w / norm(w);   % deg/s rms, split by FE modal gain (est total 2 deg/s)
N.mode_zeta = P.zeta;
% grid: linear to Nyquist with extra points round the modes
base = linspace(1, fs / 2, 2600);
ext = zeros(0, 1);
for k = 1:8, ext = [ext; (fm(k) * linspace(0.9, 1.1, 41))']; end %#ok<AGROW>
N.f = unique([base(:); ext; 10; 50; 80; 100]);
N.f = N.f(N.f < fs / 2);
% continuous PSD: white plus resonances, one sided, deg^2/s^2/Hz
Sc = N.nd^2 * ones(size(N.f));
for k = 1:8
    w0 = 2 * pi * fm(k);
    s = 2i * pi * N.f;
    R = abs(w0^2 ./ (s.^2 + 2 * N.mode_zeta * w0 * s + w0^2)).^2;
    pw = trapz(N.f, R);
    Sc = Sc + N.mode_rms(k)^2 * R / pw;
end
N.Sc = Sc;
% spectral lines: each motor, each harmonic, a small set of tracking offsets
offs = N.spread * [-1 -0.33 0.33 1];
nl = numel(N.f1) * 3;
N.line_f = zeros(nl, numel(offs));
N.line_p = zeros(nl, 1);
n = 0;
for m = 1:numel(N.f1)
    for h = 1:3
        n = n + 1;
        N.line_f(n, :) = h * N.f1(m) * (1 + offs);
        N.line_p(n) = N.harm_amp(h)^2 / 2;
    end
end
N.line_f = min(N.line_f, 0.495 * fs);
end
