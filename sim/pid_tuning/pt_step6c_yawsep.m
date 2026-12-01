function pt_step6c_yawsep()
%PT_STEP6C_YAWSEP  Yaw-rate closed loop against the first-order lag (tauY) the bearing loop was designed with, at the
%   bearing crossover 0.45 Hz and its phase crossover 5.3 Hz (docs/record/notes/control.md), default and proposed I.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
Y = load(fullfile(S.out, 'yaw.mat')); Y = Y.Y;
addpath(fullfile(S.root, 'sim', 'simulink')); R0 = pursuit_params(); rmpath(fullfile(S.root, 'sim', 'simulink'));
fq = [0.45 2 5.3]'; s = 2i * pi * fq;
Tm = 1 ./ (R0.tauY * s + 1);
a = B.air(2); op = B.ops(2).a; ch = S.P.chip.ICM42688P; Ts = 1 / ch.fs; z = exp(-s * Ts);
f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
St = da_stack(S.cfg, ch.fs, ch.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, ch.fs));
Hg = da_sosresp(St.g, fq, ch.fs);
w0 = 25500 * sqrt((a.m_g / 4) / 27.55) * 2 * pi / 60; T0 = a.m_g / 4 * 9.80665e-3; Kr = 1.264e-7 * w0 / (2 * T0);
kp = 2 * pi * 100 * Ts; kp = kp / (kp + 1);
out = [];
for tau = [20 30 40 60] * 1e-3
    for g = {[45 80], Y.use}
        C = S.bf.PTERM * g{1}(1) * kp ./ (1 - (1 - kp) * z) + 2.5 * S.bf.ITERM * g{1}(2) * Ts ./ (1 - z);
        G = 4 * (5.56e-3 + Kr * s) / a.Izz ./ s * op.act ./ (tau * s + 1) * 180 / pi / 1000 .* exp(-s * (ch.hw_delay + Ts + S.P.t_esc));
        T = G .* C ./ (1 + G .* Hg .* C);
        out(end + 1, :) = [tau * 1e3 g{1} angle(T ./ Tm)' * 180 / pi 20 * log10(abs(T ./ Tm))']; %#ok<AGROW>
        fprintf('yaw lag %2.0f ms P %d I %d: phase against the model at 0.45/2/5.3 Hz %.1f %.1f %.1f deg, gain %+.1f %+.1f %+.1f dB\n', out(end, :));
    end
end
save(fullfile(S.out, 'yaw_sep.mat'), 'out', 'fq');
end
