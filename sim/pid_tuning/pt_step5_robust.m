function pt_step5_robust(doSystune)
%PT_STEP5_ROBUST  systune cross-check and Robust Control Toolbox analysis of default and proposed gains.
%   systune: Betaflight P, I, D as tunable real parameters against TuningGoal.Margins (a disk-margin goal) on a plant
%   array spanning the uncertainty. robstab, wcgain and wcdiskmargin: on the uncertain model with the integer gains.
if nargin < 1, doSystune = true; end
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
results = struct('name', {}, 'band', {}, 'axis', {}, 'stabmargin', {}, 'peakS', {}, 'wcDGM', {}, 'wcDPM', {});
d0 = pt_default_tune(S); d0.lag_ms = [10 60];
tunes = [{d0}, T.list];
for ax = {'roll', 'pitch'}
    for it = 1:numel(tunes)
        t = tunes{it};
        range = t.lag_ms / 1e3;
        M = pt_robust_model(S, B, range, 2, 'a', ax{1});
        if strcmp(ax{1}, 'roll'), g = t.roll; else, g = t.pitch; end
        bp = (t.tpa_bp - 1000) / 1000;
        tpa = 1 - (t.tpa_rate / 100) / (1 - bp) * max(M.throttle - bp, 0);
        C = S.bf.PTERM * g(1) + S.bf.ITERM * g(2) * tf(1, [1 0]) + S.bf.DTERM * g(3) * tpa * tf([1 0], [1 / (2 * pi * 2000) 1]) * M.Hd;
        L = M.G * M.Hg * C;
        CL = feedback(1, L);
        opt = robOptions('Display', 'off', 'Sensitivity', 'off');
        [sm, ~] = robstab(CL, opt);
        wo = wcOptions('Display', 'off', 'Sensitivity', 'off');
        w = 2 * pi * unique([logspace(log10(0.5), log10(900), 260), linspace(95, 160, 120)]);    % dense over the modes
        Sf = ufrd(CL, w); Lf = ufrd(L, w);
        wg = wcgain(Sf, wo);
        wd = wcdiskmargin(Lf, 'siso', wo);
        alpha = [wd.LowerBound wd.UpperBound];
        dgm = 20 * log10((2 + alpha) ./ (2 - alpha)); dpm = 2 * atand(alpha / 2);
        results(end + 1) = struct('name', t.name, 'band', sprintf('%g to %g ms', t.lag_ms), 'axis', ax{1}, ...
            'stabmargin', sm.LowerBound, 'peakS', 20 * log10(wg.LowerBound), ...
            'wcDGM', dgm, 'wcDPM', dpm); %#ok<AGROW>
        fprintf('%-24s %-12s %-5s robstab %.2f  worst peak S %.1f dB  worst disk %.1f to %.1f dB, %.1f to %.1f deg\n', t.name, results(end).band, ax{1}, ...
            results(end).stabmargin, results(end).peakS, results(end).wcDGM, results(end).wcDPM);
    end
end
save(fullfile(S.out, 'robust.mat'), 'results');
if doSystune
    [Ks, info] = pt_systune(S, B);
    save(fullfile(S.out, 'systune.mat'), 'Ks', 'info');
end
end

function [K, info] = pt_systune(S, B)
% one fixed-structure tune for each lag band, from an array of plants at the band's extremes
bands = [10 20; 20 30; 30 40; 40 60; 10 60];
K = zeros(size(bands, 1), 3); info = zeros(size(bands, 1), 2);
for b = 1:size(bands, 1)
    M = pt_robust_model(S, B, bands(b, :) / 1e3, 2, 'a', 'roll');
    Garr = corners(M.G, bands(b, :) / 1e3);
    Kp = realp('Kp', 0.6); Ki = realp('Ki', 8); Kd = realp('Kd', 0.02);
    Kp.Minimum = 0.1; Ki.Minimum = 1; Kd.Minimum = 0; Kp.Maximum = 4; Ki.Maximum = 60; Kd.Maximum = 0.12;
    C = Kp + Ki * tf(1, [1 0]) + Kd * tf([1 0], [1 / (2 * pi * 2000) 1]) * M.Hd;
    C.u = 'e'; C.y = 'u';
    Gp = Garr; Gp.u = 'u'; Gp.y = 'y';
    Hg = M.Hg; Hg.u = 'y'; Hg.y = 'ym';
    Sum = sumblk('e = r - ym');
    CL0 = connect(C, Gp, Hg, Sum, 'r', 'y', 'u');
    goal = TuningGoal.Margins('u', 6, 45);
    floor = TuningGoal.MinLoopGain('u', tf(2 * pi * 4, [1 0]));
    opt = systuneOptions('RandomStart', 3, 'Display', 'off');
    [CLt, fS, fH] = systune(CL0, goal, floor, opt);
    v = getBlockValue(CLt);
    K(b, :) = [double(v.Kp) / S.bf.PTERM, double(v.Ki) / S.bf.ITERM, double(v.Kd) / S.bf.DTERM];
    info(b, :) = [fS fH];
    fprintf('systune band %g to %g ms: P %.1f I %.1f D %.1f  soft %.2f hard %.2f\n', bands(b, :), K(b, :), fS, fH);
end
end

function A = corners(G, tr)
U = G.Uncertainty;
kJ = U.kJ.Range; kT = U.kT.Range; k = 0;
for t = tr, for j = kJ, for g = kT, for w = [0.85 1 1.15]
    Gi = ss(usubs(G, 'tau', t, 'kJ', j, 'kT', g, 'kw', w));
    k = k + 1;
    if k == 1, A = Gi; else, A = stack(1, A, Gi); end
end, end, end, end
end
