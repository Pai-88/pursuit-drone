function pt_step6e_noise()
%PT_STEP6E_NOISE  Motor-command noise from the sim/dsp_advanced noise spectrum through the closed loop, both gyro chips.
%   Two packs, roll, curve a, nominal vibration. Spectrum form, so it covers the BMI270, which the Simulink model does not.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
P = S.P; a = B.air(2); op = B.ops(2).a;
lags = [20 30 40 60] * 1e-3;
out = zeros(numel(lags), 2, 3);
for ic = 1:2
    chip = B.chips{ic}; ch = P.chip.(chip);
    N = da_noise_model(P, chip);
    f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
    St = da_stack(S.cfg, ch.fs, ch.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, ch.fs));
    for il = 1:numel(lags)
        row = T.table{end};
        for k = 1:numel(T.table)
            if lags(il) * 1e3 >= T.table{k}.lag_ms(1) && lags(il) * 1e3 <= T.table{k}.lag_ms(2), row = T.table{k}; break; end
        end
        set_ = {pt_default_tune(S), T.first, row};
        for j = 1:3
            H = @(f) nu(S, P, St, ch, a, op, set_{j}, lags(il), f);
            v = trapz(N.f, abs(H(N.f)).^2 .* N.Sc);
            for q = 1:size(N.line_f, 1)
                v = v + N.line_p(q) * mean(abs(H(N.line_f(q, :)')).^2);
            end
            out(il, ic, j) = sqrt(v) / 1000 * (S.bf.out_lim - S.bf.idle) * 100;
        end
        fprintf('%-10s lag %2.0f ms: motor command noise, %% rms: default %.3f, first-hover %.3f (%+.1f dB), table row %.3f (%+.1f dB)\n', chip, lags(il) * 1e3, ...
            out(il, ic, 1), out(il, ic, 2), 20 * log10(out(il, ic, 2) / out(il, ic, 1)), out(il, ic, 3), 20 * log10(out(il, ic, 3) / out(il, ic, 1)));
    end
end
save(fullfile(S.out, 'noise_spectrum.mat'), 'out', 'lags');
end

function h = nu(S, P, St, ch, a, op, t, tau, f)
f = f(:); s = 2i * pi * f; Ts = 1 / ch.fs; z = exp(-s * Ts);
Hg = da_sosresp(St.g, f, St.fs); Hd = da_sosresp(St.d, f, St.fs);
M = P.modal.free.roll; el = s .* sum(M.r * 131.69 / a.m_g ./ (s.^2 + 2 * P.zeta * M.w .* s + M.w.^2), 2);
G = op.act * (4 * P.arm / a.Ixx ./ s + el) ./ (tau * s + 1) * 180 / pi / 1000 .* exp(-s * (ch.hw_delay + Ts + P.t_esc));
bp = (t.tpa_bp - 1000) / 1000; tpa = 1 - (t.tpa_rate / 100) / (1 - bp) * max(op.throttle - bp, 0);
C = S.bf.PTERM * t.roll(1) + S.bf.ITERM * t.roll(2) * Ts ./ (1 - z) + S.bf.DTERM * t.roll(3) * tpa * (1 - z) / Ts .* Hd;
h = C .* Hg ./ (1 + G .* Hg .* C);
end
