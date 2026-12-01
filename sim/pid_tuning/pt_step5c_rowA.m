function pt_step5c_rowA()
%PT_STEP5C_ROWA  The 10 to 20 ms roll row sat 0.7 deg under 45 on the worst-case disk margin: lowers P until it clears,
%   rechecking the exact corner bank.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
t = T.table{1};
M = pt_robust_model(S, B, t.lag_ms / 1e3, 2, 'a', 'roll');
w = 2 * pi * unique([logspace(log10(0.5), log10(900), 260), linspace(95, 160, 120)]);
wo = wcOptions('Display', 'off', 'Sensitivity', 'off');
tm = round(B.tau * 1e3) >= t.lag_ms(1) & round(B.tau * 1e3) <= t.lag_ms(2);
for P = t.roll(1):-1:18
    g = [P t.roll(2:3)];
    C = S.bf.PTERM * g(1) + S.bf.ITERM * g(2) * tf(1, [1 0]) + S.bf.DTERM * g(3) * tf([1 0], [1 / (2 * pi * 2000) 1]) * M.Hd;
    wd = wcdiskmargin(ufrd(M.G * M.Hg * C, w), 'siso', wo);
    dpm = 2 * atand(wd.LowerBound / 2); dgm = 20 * log10((2 + wd.LowerBound) / (2 - wd.LowerBound));
    t2 = t; t2.roll = g; t2.dmax(1) = g(3);
    R = pt_eval(S, B, t2, struct('tau', tm));
    fprintf('row A roll P %d I %d D %d: worst-case disk %.1f dB, %.1f deg; bank pass %d of %d, disk %d, fc %.1f Hz\n', g, dgm, dpm, R.n_pass, R.n, R.n_pass_disk, min(R.fc));
    if dpm >= 45 && R.n_pass == R.n && R.n_pass_disk == R.n
        t2.n = R.n; t2.n_pass = R.n_pass; t2.n_pass_disk = R.n_pass_disk; t2.worst = R.worst; t2.fc = [min(R.fc) max(R.fc)];
        T.table{1} = t2;
        break
    end
end
first = T.first; table = T.table; single = T.single;
list = [{first}, {single}, table];
save(fullfile(S.out, 'tunes.mat'), 'first', 'table', 'list', 'single');
fprintf('row A now roll %d/%d/%d\n', table{1}.roll);
end
