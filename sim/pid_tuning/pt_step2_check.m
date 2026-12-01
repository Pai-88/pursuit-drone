function pt_step2_check()
%PT_STEP2_CHECK  Builds the corner bank and checks it against the filter study's published default results.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
t0 = tic; B = pt_bank(S, I.A); fprintf('bank: %d groups, %d corners, %.1f s, %.0f MB\n', B.ng, B.ncorner, toc(t0), (numel(B.G) + numel(B.Hg) + numel(B.Dop)) * 8 / 1e6);
for k = 1:numel(B.air)
    o = B.ops(k);
    fprintf('%-16s a: thr %.3f act %.3f | b: thr %.3f act %.3f | go: thr %.3f act %.3f\n', B.air(k).name, o.a.throttle, o.a.act, o.b.throttle, o.b.act, o.go.throttle, o.go.act);
end
fprintf('filter study ops: a %.3f %.3f  b %.3f %.3f  go %.3f %.3f\n', S.P.ops.a.throttle, S.P.ops.a.act, S.P.ops.b.throttle, S.P.ops.b.act, S.P.ops.go.throttle, S.P.ops.go.act);
def = pt_default_tune(S);
% the filter study's 1080 corners: P30B, nominal thrust, lags 10 20 30 40 60
sel = struct('tau', ismember(round(B.tau * 1e3), [10 20 30 40 60]), 'tg', B.tg == 1, 'air', [true false false false]);
t0 = tic; R = pt_eval(S, B, def, sel); dt = toc(t0);
fprintf('default on the 1080 corners: n %d, pass %d, rate PM %.2f, rate GM %.2f, att PM %.2f, att GM %.2f, stable %d (%.2f s)\n', R.n, R.n_pass, R.worst(1:4), nnz(R.stable), dt);
fprintf('filter study:                 n 1080, pass 286, rate PM 8.6, rate GM 5.8, att GM 0.9\n');
% direct check of a few corners against da_loop and da_margin
rng(1); pick = randperm(R.n, 12); err = zeros(12, 4);
for j = 1:12
    m = R.map(pick(j), :);
    ch = B.chips{m(1)}; ax = B.axes{m(2)}; cv = B.curves{m(6)};
    St = da_stack(S.cfg, S.P.chip.(ch).fs, S.P.chip.(ch).hw_fc, S.P.ops.(cv).throttle, 465 * [0.97 0.99 1.01 1.03], da_dyn_worst(S.cfg, S.P.chip.(ch).fs));
    o = da_loop(S.P, St, ch, ax, m(8), B.mcases{m(3)}, B.mscales(m(4)), m(7) == 2, cv, B.f);
    [a, b] = da_margin(o.L, B.f); [c, d] = da_margin(o.Lang, B.f);
    err(j, :) = abs([a b c d] - double(R.E(pick(j), 1:4)));
end
fprintf('largest difference to da_loop + da_margin over 12 random corners: %.4f deg, %.4f dB, %.4f deg, %.4f dB\n', max(err));
t0 = tic; Rf = pt_eval(S, B, def); fprintf('default on all %d corners: pass %d (%.1f %%), disk pass %d, stable %d, worst %s, %.1f s\n', Rf.n, Rf.n_pass, 100 * Rf.n_pass / Rf.n, Rf.n_pass_disk, nnz(Rf.stable), mat2str(Rf.worst, 3), toc(t0));
m = memory_mb(); fprintf('resident memory %.0f MB\n', m);
end

function m = memory_mb()
[~, r] = system(sprintf('ps -o rss= -p %d', feature('getpid')));
m = str2double(r) / 1024;
end
