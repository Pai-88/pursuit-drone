function MC = ht_mc(p, U, F, n, KF, KB)
%HT_MC  Monte Carlo over the uncertain inputs of ht_params (table U).
%   MC = ht_mc(p, U, F, n, KF, KB)
%   Each input drawn from a triangular distribution (low, nominal, high), independently, seed
%   fixed (rng 20261122). For each draw: the flight to the landing threshold and 30 min powered
%   soak at 25 C (transient, ht_sim), and the bench case at steady state (ht_steady).
%   MC.X (n x inputs, table units), MC.F (n x numel(KF) peaks, C), MC.B (n x numel(KB), C),
%   MC.fail (draws that did not solve; their outputs are NaN).
rng(20261122);
nU = numel(U);
X = zeros(n, nU);
for k = 1:nU
    a = U(k).lo; c = U(k).nom; b = U(k).hi; u = rand(n, 1);
    Fc = (c - a) / max(b - a, eps);
    x = zeros(n, 1); m = u < Fc;
    x(m) = a + sqrt(u(m) * (b - a) * (c - a));
    x(~m) = b - sqrt((1 - u(~m)) * (b - a) * (b - c));
    X(:, k) = x;
end
MC.X = X; MC.F = nan(n, numel(KF)); MC.B = nan(n, numel(KB)); MC.fail = false(n, 1);
sc = ht_scenarios({'soak25'}); sb = ht_scenarios({'bench'});
t0 = tic;
for i = 1:n
    pk = p;
    for k = 1:nU, pk = ht_set(pk, U(k).name, X(i, k)); end
    try
        o = ht_sim(pk, sc, F, struct('dt_out', 5));
        MC.F(i, :) = cellfun(@(x) o.key.peak.(x), KF);
        M = ht_build(pk, 4); cal = ht_motor_cal(pk);
        S = ht_seg(sb.seg, M, pk, cal, F);
        [T, info] = ht_steady(M, pk, S, cal, 500, (298.15 + 20) * ones(M.N, 1));
        if info.res > 1e-6, error('ht_mc:steady', 'bench did not converge'); end
        C = T - 273.15; id = M.id;
        bt = struct('vtx', C(id.VTX), 'pcb', C(id.PCB), 'fet', C(M.gid{1}.F), 'esp', C(id.Xd), ...
                    'camera', C(id.Cam), 'cradle', C(id.Ck), 'cell', C(id.cell), 'bec', C(id.BEC));
        MC.B(i, :) = cellfun(@(x) bt.(x), KB);
    catch err
        MC.fail(i) = true;
        fprintf('draw %d failed: %s\n', i, err.message);
    end
    if mod(i, 100) == 0
        fprintf('Monte Carlo %d / %d, %.1f min\n', i, n, toc(t0) / 60);
    end
end
MC.KF = KF; MC.KB = KB; MC.names = {U.name};
end
