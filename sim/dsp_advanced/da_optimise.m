function O = da_optimise(P, popn, gens, maxsec)
%DA_OPTIMISE  Serial gamultiobj over the stock Betaflight filter settings: noise against delay.
%   The 45 deg / 6 dB limits cannot be met by any filter with the stock PID gains (see da_run_study, stage 1), so
%   the search keeps the critical corners at or above the default stack's margin and reports the limits separately.
here = fileparts(mfilename('fullpath'));
ck = fullfile(here, 'out', 'opt_ckpt.mat');
NS = da_cases(P);
Cf = fast_corners(P);
d = da_cfg_default();
[~, ~, r] = da_quick(P, d, NS, Cf, []);
ref = r;
x0 = default_x();
%        1    2    3    4    5    6     7  8  9  10  11  12    13  14   15    16   17   18   19   20  21  22  23    24  25  26    27  28  29
lb = [0.51  120   1 0.51  150  250    0  0  0  30   0 -0.49  50  20  200 0.51  40    1 0.51  60   0  40 0.60    0  40 0.60    0  40 0.60];
ub = [4.49 1000   2 4.49 1000 3000  100 100 100 200 200 7.49 1000 250 1000 4.49 400   2 4.49 1000  1 170 0.97   1 170 0.97   1 170 0.97];
init = x0;
if isfile(ck)
    s = load(ck, 'pop');
    if size(s.pop, 2) == numel(x0), init = [x0; s.pop]; end
end
rs = RandStream('mt19937ar', 'Seed', 7); RandStream.setGlobalStream(rs);
cache = struct('x', [], 'J', [], 'g', []);
    function [J, g] = both(x)
        if isempty(cache.x) || ~isequal(cache.x, x)
            [Jv, gv] = da_quick(P, da_x2cfg(x), NS, Cf, ref);
            cache.x = x; cache.J = Jv; cache.g = gv;
        end
        J = cache.J; g = cache.g;
    end
    function J = fit(x), [J, ~] = both(x); end
    function [g, h] = con(x), [~, g] = both(x); h = []; end
    function [state, options, changed] = out(options, state, flag)
        changed = false;
        if strcmp(flag, 'iter') && mod(state.Generation, 3) == 0
            pop = state.Population; save(ck, 'pop');
            fprintf('gen %d, evals %d, best noise %.2f dB\n', state.Generation, state.FunEval, min(state.Score(:, 1)));
        end
    end
opts = optimoptions('gamultiobj', 'PopulationSize', popn, 'MaxGenerations', gens, 'MaxTime', maxsec, ...
    'UseParallel', false, 'UseVectorized', false, 'Display', 'off', 'InitialPopulationMatrix', init, ...
    'ParetoFraction', 0.5, 'OutputFcn', @out, 'FunctionTolerance', 1e-4);
tic;
[X, F, flag, output] = gamultiobj(@fit, numel(x0), [], [], [], [], lb, ub, @con, opts);
O = struct('X', X, 'F', F, 'flag', flag, 'evals', output.funccount, 'gens', output.generations, 'sec', toc, ...
    'ref', ref, 'lb', lb, 'ub', ub);
O.Cf = Cf;
% how far can any class A setting lift the worst rate-loop phase margin
    function v = negpm(x)
        [~, ~, inf1] = da_quick(P, da_x2cfg(x), NS, Cf, []);
        v = -min(inf1.pm);
    end
so = optimoptions('surrogateopt', 'MaxFunctionEvaluations', 150, 'UseParallel', false, 'Display', 'off', ...
    'PlotFcn', [], 'InitialPoints', x0);
[xb, fb] = surrogateopt(@negpm, lb, ub, so);
O.max_rate_pm_x = xb; O.max_rate_pm_fast = -fb;
end

function Cf = fast_corners(P)
% the corners where the default stack is closest to each limit, per chip
C = da_corners(P);
R = da_margins_all(P, da_cfg_default(), C);
idx = [];
for ch = P.chips
    in = find(strcmp({C.chip}, ch{1}));
    for col = [1 2 4]
        [~, o] = sort(R.each(in, col));
        idx = [idx; in(o(1:2))]; %#ok<AGROW>
    end
end
Cf = C(unique(idx));
end

function x = default_x()
x = [1 250 2 1 500 500 100 100 100 100 50 3 300 100 600 1 75 2 1 150 0 75 0.8 0 122 0.8 0 75 0.8];
end
