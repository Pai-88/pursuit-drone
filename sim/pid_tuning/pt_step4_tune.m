function pt_step4_tune()
%PT_STEP4_TUNE  Integer search on the exact corner bank.
%   Stage 1: the single tune that meets the limits on every corner with the highest worst-corner rate crossover.
%   Stage 2: the same, one tune per motor-lag band. Both with TPA off at hover and D max off (it cannot act in ANGLE mode).
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
lb = [8 30 0]; ub = [120 200 200];
bands = {'all', 10, 60; 'A', 10, 20; 'B', 20, 30; 'C', 30, 40; 'D', 40, 60};
Out = struct('band', {}, 'lo', {}, 'hi', {}, 'roll', {}, 'pitch', {});
for b = 1:size(bands, 1)
    lo = bands{b, 2}; hi = bands{b, 3};
    tm = round(B.tau * 1e3) >= lo & round(B.tau * 1e3) <= hi;
    x = zeros(2, 3);
    for ax = 1:2
        sel = struct('tau', tm, 'axis', ax);
        fun = @(q) score(S, B, q, ax, sel);
        best = -inf;
        for x0 = {[20 40 40], [28 50 45], [16 30 30], [35 60 55]}
            [q, J] = pt_descent(fun, x0{1}, lb, ub, [8 4 2 1]);
            if J > best, best = J; xq = q; end
        end
        x(ax, :) = xq;
        fprintf('band %-3s %-5s P %3d I %3d D %3d  score %.3f\n', bands{b, 1}, B.axes{ax}, xq, best);
    end
    t = mk(x(1, :), x(2, :));
    R = pt_eval(S, B, t, struct('tau', tm));
    fprintf('  band %s: n %d pass %d disk pass %d  worst %s  fc %.1f to %.1f Hz\n', bands{b, 1}, R.n, R.n_pass, R.n_pass_disk, mat2str(R.worst, 3), min(R.fc), max(R.fc));
    Out(b) = struct('band', bands{b, 1}, 'lo', lo, 'hi', hi, 'roll', x(1, :), 'pitch', x(2, :));
    save(fullfile(S.out, 'tune_stage.mat'), 'Out');
end
end

function J = score(S, B, x, ax, sel)
R = pt_eval(S, B, mk(x, x), sel);
Jm = min([min(R.J), min(R.Jd)]);
if Jm < 1.03
    J = -10 + Jm;                 % meet 45 deg and 6 dB, classical and disk, with a small margin for the rounding
else
    J = double(min(R.fc)) + 0.2 * min(Jm, 1.5);
end
end

function t = mk(r, p)
t = struct('name', 'tuned', 'roll', r, 'pitch', p, 'dmax', [r(3) p(3)], 'tpa_rate', 65, 'tpa_bp', 1800, 'level', 50);
end
