function C = da_class_c(X, P)
%DA_CLASS_C  Offline smoothers for logs and footage. Never in the control loop: they use future samples.
fs = X.fs;
ch = P.chip.(X.chip);
[bs, as] = butter(2, min(ch.hw_fc / (fs / 2), 0.99));
x = filter(bs, as, X.noise + X.truth);
tr = X.truth;
i0 = round(0.5 * fs) + 1; i1 = numel(x) - round(0.1 * fs);
score = @(y) rms(y(i0:i1) - tr(i0:i1));
C = struct('name', {}, 'err', {});
[b, a] = butter(4, 120 / (fs / 2));
C(end + 1) = struct('name', 'Zero-phase Butterworth, order 4, 120 Hz', 'err', score(filtfilt(b, a, x)));
lev = min(6, wmaxlev(numel(x), 'sym6'));
C(end + 1) = struct('name', 'Wavelet denoising, sym6, Bayes', 'err', score(wdenoise(x, lev, 'Wavelet', 'sym6', 'DenoisingMethod', 'Bayes')));
fl = 2 * round(0.010 * fs / 2) + 1;
C(end + 1) = struct('name', sprintf('Savitzky-Golay, order 3, %.0f ms', fl / fs * 1000), 'err', score(sgolayfilt(x, 3, fl)));
end
