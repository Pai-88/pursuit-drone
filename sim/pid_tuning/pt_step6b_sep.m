function pt_step6b_sep()
%PT_STEP6B_SEP  Separation of the height, follow and bearing loops (docs/record/notes/control.md, sim/simulink, read only)
%   from the attitude loop: attitude bandwidth, and the phase the attitude loop adds at the outer crossovers against
%   the attitude model those loops were designed with (level gain, rate loop as a lag tauR, sim/simulink/pursuit_params).
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
addpath(fullfile(S.root, 'sim', 'simulink')); R0 = pursuit_params(); rmpath(fullfile(S.root, 'sim', 'simulink'));
fq = [0.21 0.25 0.45 0.70 1.03];       % Hz: range, position hold, bearing crossovers; range phase crossover; height crossover
s = 2i * pi * fq(:);
Lm = R0.level_gain ./ (s .* (R0.tauR * s + 1));
Tm = Lm ./ (1 + Lm);
lags = [20 30 40 60] * 1e-3;
tunes = {pt_default_tune(S), T.first};
out = [];
for il = 1:numel(lags)
    row = T.table{end};
    for k = 1:numel(T.table)
        if lags(il) * 1e3 >= T.table{k}.lag_ms(1) && lags(il) * 1e3 <= T.table{k}.lag_ms(2), row = T.table{k}; break; end
    end
    set_ = [tunes, {row}];
    for j = 1:3
        [~, Tc] = pt_lti(S, B, set_{j}, lags(il));
        assert(isstable(Tc), 'attitude loop not stable');
        h = squeeze(freqresp(Tc, 2 * pi * fq(:)));
        bw = bandwidth(Tc) / (2 * pi);
        dph = angle(h ./ Tm) * 180 / pi;
        dg = 20 * log10(abs(h ./ Tm));
        out(end + 1, :) = [lags(il) * 1e3 j bw dph(:)' dg(:)']; %#ok<AGROW>
        nm = {'default', 'first', 'table'};
        fprintf('lag %2.0f ms, %-9s attitude bandwidth %.2f Hz; phase against the outer-loop model at 0.21/0.25/0.45/0.70/1.03 Hz: %.1f %.1f %.1f %.1f %.1f deg; gain at 0.70 Hz %+.2f dB\n', ...
            lags(il) * 1e3, nm{j}, bw, dph, dg(4));
    end
end
save(fullfile(S.out, 'separation.mat'), 'out', 'fq');
end
