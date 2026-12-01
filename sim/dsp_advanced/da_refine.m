function F = da_refine(P, O, maxEvals)
%DA_REFINE  Pattern search from the default stack on the time-domain noise, the score the final ranking uses.
%   Keeps the default filter types. A step counts only if no critical corner loses margin and no delay at 50, 80 or
%   100 Hz grows on the P or D path. Seeds 2 and 3 are held out to check a gain is not tied to one noise record.
ivar = [2 3 5 6 7 8 9 10 11 13 14 15 17 18 20];
x0 = [1 250 2 1 500 500 100 100 100 100 50 3 300 100 600 1 75 2 1 150 0 75 0.8 0 122 0.8 0 75 0.8];
lb = O.lb(ivar) ./ x0(ivar); ub = O.ub(ivar) ./ x0(ivar);
NS1 = {da_noise_model(P, 'ICM42688P')};
[~, ~, i0] = da_quick(P, da_cfg_default(), NS1, O.Cf(1), []);
[~, ref1] = da_td_J(P, da_cfg_default(), 1, []);
R1 = O.ref; R1.rmsP = R1.rmsP(1); R1.rmsD = R1.rmsD(1);
count = 0;
    function v = obj(u)
        count = count + 1;
        x = x0; x(ivar) = u(:)' .* x0(ivar);
        c = da_x2cfg(x);
        [~, g] = da_quick(P, c, NS1, O.Cf, R1);
        [~, ~, ik] = da_quick(P, c, NS1, O.Cf(1), []);
        dd = [ik.delayP - i0.delayP, ik.delayD - i0.delayD];
        bad = sum(max(g, 0)) + sum(max(dd, 0));
        if bad > 1e-6, v = 5 + bad; return; end
        v = da_td_J(P, c, 1, ref1);
    end
opts = optimoptions('patternsearch', 'MaxFunctionEvaluations', maxEvals, 'UseParallel', false, 'Display', 'off', ...
    'InitialMeshSize', 0.08, 'MeshTolerance', 2e-3, 'UseCompletePoll', false, 'PollMethod', 'GPSPositiveBasis2N', 'ScaleMesh', false);
[u, fv] = patternsearch(@obj, ones(1, numel(ivar)), [], [], [], [], lb, ub, [], opts);
x = x0; x(ivar) = u .* x0(ivar);
F.x = x; F.cfg = da_x2cfg(x); F.J_seed1 = fv; F.evals = count;
F.J_holdout = zeros(1, 2);
for s = 2:3
    [~, r] = da_td_J(P, da_cfg_default(), s, []);
    F.J_holdout(s - 1) = da_td_J(P, F.cfg, s, r);
end
[~, ~, ik] = da_quick(P, F.cfg, NS1, O.Cf(1), []);
F.ddelay = [ik.delayP - i0.delayP, ik.delayD - i0.delayD];
end
