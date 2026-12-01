function pt_step3_explore()
%PT_STEP3_EXPLORE  For each motor lag and axis, the best P, I, D on the integer scales, no TPA at hover, D max off.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
lb = [8 20 0]; ub = [120 200 200];
T = zeros(numel(B.tau), 2, 8);
for it = 1:numel(B.tau)
    for ax = 1:2
        sel = struct('tau', B.tau == B.tau(it), 'axis', ax);
        fun = @(x) score(S, B, x, ax, sel);
        best = -inf;
        for x0 = {[30 60 25], [20 40 40], [45 80 60]}
            [x, J] = pt_descent(fun, x0{1}, lb, ub, [8 4 2 1]);
            if J > best, best = J; xb = x; end
        end
        R = pt_eval(S, B, mk(xb, ax), sel);
        T(it, ax, :) = [xb best R.worst(1:2) R.worst(4) 100 * R.n_pass / R.n];
        fprintf('lag %2.0f ms %-5s  P %3d I %3d D %3d  J %.3f  worst PM %.1f GM %.1f attGM %.1f  pass %.1f %%\n', B.tau(it) * 1e3, B.axes{ax}, xb, best, R.worst(1:2), R.worst(4), 100 * R.n_pass / R.n);
    end
end
save(fullfile(S.out, 'explore.mat'), 'T');
end

function J = score(S, B, x, ax, sel)
R = pt_eval(S, B, mk(x, ax), sel);
J = min(R.J);
end

function t = mk(x, ax)
t = struct('roll', x, 'pitch', x, 'dmax', [x(3) x(3)], 'tpa_rate', 65, 'tpa_bp', 1800, 'level', 50);
end
