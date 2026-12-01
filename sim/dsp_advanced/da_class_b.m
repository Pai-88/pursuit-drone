function B = da_class_b(P, chipname, X, cD, Cset)
%DA_CLASS_B  Benchmarks that need custom firmware. Each replaces one part of the default stack and keeps the rest:
%   lowpass and Kalman designs replace gyro LPF1 and LPF2, tuned to the default phase delay at 80 Hz; the adaptive
%   cancellers replace the RPM notches. The Wiener filter at the default delay is the floor for a fixed causal filter.
fs = X.fs; ch = P.chip.(chipname);
SD = da_stack(cD, fs, ch.hw_fc, P.throttle, X.N.f1);
target = pdelay(SD.g, [], 80, fs);
[bs, as] = butter(2, min(ch.hw_fc / (fs / 2), 0.99));
sensor = [bs as];
raw = run_sos(sensor, X.noise);
rawT = run_sos(sensor, X.noise + X.truth);
cR = cD; cR.gyro_lpf1_dyn_min_hz = 0; cR.gyro_lpf1_static_hz = 0; cR.gyro_lpf2_static_hz = 0;
SR = da_stack(cR, fs, ch.hw_fc, P.throttle, X.N.f1);      % sensor, RPM and dynamic notches, D filters
B = struct('name', {}, 'yP', {}, 'yD', {}, 'err', {}, 'S', {}, 'cfg', {});
yR = da_td_run(P, cR, X, X.noise); yRT = da_td_run(P, cR, X, X.noise + X.truth);

% lowpass designs after the RPM notches, cutoff set for equal delay
designs = {'Butterworth order 4', @(w) butter(4, w); ...
           'Chebyshev II order 4, 40 dB', @(w) cheby2(4, 40, min(w * 2.2, 0.98)); ...
           'Elliptic order 4, 1 dB, 40 dB', @(w) ellip(4, 1, 40, w)};
for k = 1:size(designs, 1)
    mk = designs{k, 2};
    fun = @(lf) pdelay(SR.g, sos_of(mk, 10^lf / (fs / 2)), 80, fs) - target;
    lf = solve1(fun, log10(120), log10(0.45 * fs));
    s = sos_of(mk, 10^lf / (fs / 2));
    B(end + 1) = pack(sprintf('%s, %.0f Hz', designs{k, 1}, 10^lf), run_sos(s, yR.yP), run_sos(s, yRT.yP), SR, @(f) da_sosresp(s, f, fs), cR, X, fs); %#ok<AGROW>
end

% gyro Kalman filter, rate and rate-of-change states, after the RPM notches
F = [1 1 / fs; 0 1]; Hm = [1 0];
R = var(yR.yP(round(0.5 * fs):end));
kfun = @(lq) pdelay(SR.g, [], 80, fs, @(f) kf_resp(F, Hm, 10^lq, R, f, fs)) - target;
lq = solve1(kfun, 0, 14);
Q = [0 0; 0 10^lq];
[K, A] = kf_gain(F, Hm, Q, R);
% steady-state Kalman filter (gain from idare, Control System Toolbox) run as second-order sections
[bk, ak] = ss2tf(A, K, Hm * A, Hm * K);
sk = tf2sos(bk, ak);
yk = run_sos(sk, yR.yP); ykT = run_sos(sk, yRT.yP);
B(end + 1) = pack('Gyro Kalman filter, 2 states', yk, ykT, SR, @(f) kf_tf(A, K, Hm, f, fs), cR, X, fs);

% adaptive cancellers referenced to the motor rpm, cascaded per motor and harmonic, then the default lowpasses
cL = cD; cL.rpm_filter_harmonics = 0;
SL = da_stack(cL, fs, ch.hw_fc, P.throttle, X.N.f1);
Xn = X; Xn.nosensor = true;
ref = refs(X);
for method = 1:2
    e = raw; eT = rawT;
    for r = 1:size(ref, 2)
        if method == 1
            a1 = dsp.LMSFilter('Length', 2, 'Method', 'Normalized LMS', 'StepSize', 0.02);
            a2 = dsp.LMSFilter('Length', 2, 'Method', 'Normalized LMS', 'StepSize', 0.02);
        else
            a1 = dsp.RLSFilter('Length', 2, 'ForgettingFactor', 0.998);
            a2 = dsp.RLSFilter('Length', 2, 'ForgettingFactor', 0.998);
        end
        [~, e] = a1(ref(:, r), e);
        [~, eT] = a2(ref(:, r), eT);
    end
    nm = {'NLMS adaptive notch, rpm referenced', 'RLS adaptive notch, rpm referenced'};
    [Hx, fx] = tfestimate(raw, e, hann(4096), 2048, 4096, fs);
    hf = @(f) interp_tf(fx, Hx, f, 20);
    Yl = da_td_run(P, cL, Xn, e); YlT = da_td_run(P, cL, Xn, eT);
    B(end + 1) = pack(nm{method}, Yl.yP, YlT.yP, SL, hf, cL, X, fs); %#ok<AGROW>
end

% causal Wiener filters after the RPM and dynamic notches, solved from a separate training record (seed 11) and
% scored on this one: minimum error, and at the default stack's delay (the floor for a fixed causal filter)
L = min(400, round(0.05 * fs));
dsamp = [0, round(target * fs)];
wn = {'Causal Wiener, minimum error', 'Causal Wiener at default delay (floor)'};
Xtr = da_noise_td(P, chipname, 'seed', 11);
Ytr = da_td_run(P, cR, Xtr, Xtr.noise + Xtr.truth);
for q = 1:2
    [w, Hw] = wiener_train(Ytr.yP, Xtr.truth, L, dsamp(q), fs);
    fir = dsp.FIRFilter('Numerator', w');
    yw = fir(yR.yP); reset(fir); ywT = fir(yRT.yP);
    B(end + 1) = pack(wn{q}, yw, ywT, SR, Hw, cR, X, fs, dsamp(q)); %#ok<AGROW>
end
for k = 1:numel(B)
    B(k).lag = da_phase(P, B(k).S, chipname);
    B(k).margins = da_margins_all(P, B(k).cfg, Cset(strcmp({Cset.chip}, chipname)), [], struct(chipname, B(k).S.Hfun));
end
end

function e = pack(name, yP, yT, S, hf, cfg, X, fs, dly)
if nargin < 9, dly = 0; end
Sd = S; Sd.Hfun = hf;
yD = run_sos(S.d, yP);
i0 = round(0.5 * fs) + 1;
e = struct('name', name, 'yP', yP, 'yD', yD, 'err', rms(yT(i0:end) - X.truth((i0:end) - dly)), 'S', Sd, 'cfg', cfg);
end

function y = run_sos(sos, x)
if isempty(sos), y = x; return; end
o = dsp.SOSFilter('Numerator', sos(:, 1:3), 'Denominator', sos(:, 4:6), 'Structure', 'Direct form II transposed');
y = o(x);
end

function s = sos_of(mk, w)
[b, a] = mk(w);
[z, p, k] = tf2zp(b, a);
s = zp2sos(z, p, k);
end

function d = pdelay(g, extra, f0, fs, hf)
f = (1:1:f0)';
H = da_sosresp(g, f, fs);
if ~isempty(extra), H = H .* da_sosresp(extra, f, fs); end
if nargin > 4, H = H .* hf(f); end
ph = unwrap(angle(H));
d = -ph(end) / (2 * pi * f0);
end

function x = solve1(fun, a, b)
fa = fun(a); fb = fun(b);
if sign(fa) == sign(fb)
    if abs(fa) < abs(fb), x = a; else, x = b; end
    return
end
x = fzero(fun, [a b], optimset('TolX', 1e-3));
end

function [K, A] = kf_gain(F, Hm, Q, R)
Pp = idare(F', Hm', Q + 1e-9 * eye(2), R, [], []);
K = Pp * Hm' / (Hm * Pp * Hm' + R);
A = (eye(2) - K * Hm) * F;
end

function H = kf_resp(F, Hm, q, R, f, fs)
[K, A] = kf_gain(F, Hm, [0 0; 0 q], R);
H = kf_tf(A, K, Hm, f, fs);
end

function H = kf_tf(A, K, Hm, f, fs)
z = exp(2i * pi * f(:) / fs);
H = zeros(size(z));
CA = Hm * A; D = Hm * K;
for i = 1:numel(z)
    H(i) = CA * ((z(i) * eye(2) - A) \ K) + D;
end
end

function ref = refs(X)
fs = X.fs; n = size(X.ftel, 1);
ref = zeros(n, 12); k = 0;
for m = 1:4
    th = 2 * pi * cumsum(X.ftel(:, m)) / fs;
    for h = 1:3
        k = k + 1;
        ref(:, k) = sin(h * th);
    end
end
end

function H = interp_tf(fx, Hx, f, fmin)
H = ones(size(f(:)));
i = f(:) >= fmin & f(:) <= fx(end);
H(i) = interp1(fx, Hx, f(i), 'linear');
end

function [w, Hw] = wiener_train(x, s, L, d, fs)
% Wiener-Hopf normal equations from measured correlations: target is the true rate d samples ago
i0 = round(0.5 * fs) + 1;
x = x(i0:end); s = s(i0:end);
r = xcorr(x, L - 1, 'biased');
r = r(L:end);
[c, lags] = xcorr(s, x, L + d, 'biased');
p = c(ismember(lags, (0:L - 1) - d));
w = (toeplitz(r) + 1e-6 * r(1) * eye(L)) \ p(:);
Hw = @(f) reshape(polyval(flipud(w), exp(-2i * pi * f(:) / fs)), [], 1);
end
