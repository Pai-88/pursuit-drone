function pt_step6d_poles()
%PT_STEP6D_POLES  Checks the Nyquist stability flag of pt_eval against closed-loop poles (da_stable) on sampled corners,
%   including the default gains' unstable corners, and says where those are.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
def = pt_default_tune(S);
Rd = pt_eval(S, B, def);
bad = find(~Rd.stable);
m = Rd.map(bad, :);
fprintf('default unstable corners: %d; lags %s ms; aircraft %s; curves %s; thrust gain %s; axes %s\n', numel(bad), mat2str(unique(m(:, 8))' * 1e3), ...
    strjoin({B.air(unique(m(:, 5))).name}, ', '), strjoin(B.curves(unique(m(:, 6))), ', '), mat2str(unique(m(:, 9))'), strjoin(B.axes(unique(m(:, 2))), ', '));
rng(3);
agree = 0; n = 0; nbad = 0;
pick = [bad(randperm(numel(bad), min(12, numel(bad)))); randperm(Rd.n, 12)'];
for k = pick'
    r = poles(S, B, def, Rd.map(k, :));
    n = n + 1; agree = agree + ((r.rate && r.attitude) == Rd.stable(k)); nbad = nbad + ~(r.rate && r.attitude);
end
fprintf('default: flag agrees with the poles on %d of %d corners (%d unstable by poles)\n', agree, n, nbad);
for t = [{T.first}, {T.single}, T.table]
    R = pt_eval(S, B, t{1});
    [~, o] = sort(R.J);
    pick = [o(1:6); randperm(R.n, 6)'];
    a = 0;
    for k = pick'
        r = poles(S, B, t{1}, R.map(k, :));
        a = a + ((r.rate && r.attitude) == R.stable(k));
    end
    fprintf('%s: flag agrees with the poles on %d of %d corners, including its 6 worst\n', t{1}.name, a, numel(pick));
end
end

function r = poles(S, B, t, m)
P = S.P;
ch = B.chips{m(1)}; ax = B.axes{m(2)}; mc = B.mcases{m(3)}; cv = B.curves{m(6)}; a = B.air(m(5));
op = B.ops(m(5)).(cv);
P.Jxx = a.Ixx; P.Jyy = a.Iyy;
P.ops.(cv).act = op.act * m(9); P.ops.(cv).throttle = op.throttle;
P.modal.(mc).(ax).r = P.modal.(mc).(ax).r * 131.69 / a.m_g;
P.pid_roll = t.roll; P.pid_pitch = t.pitch; P.dmax_roll = max(t.roll(3), t.dmax(1)); P.dmax_pitch = max(t.pitch(3), t.dmax(2));
bp = (t.tpa_bp - 1000) / 1000; rate = t.tpa_rate;
P.tpa = @(T) 1 - (rate / 100) / (1 - bp) * max(T - bp, 0);
P.level_gain = t.level / 10;
f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
St = da_stack(S.cfg, P.chip.(ch).fs, P.chip.(ch).hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, P.chip.(ch).fs));
q = struct('axis', ax, 'tau', m(8), 'dboost', m(7) == 2, 'mcase', mc, 'mscale', B.mscales(m(4)), 'curve', cv);
r = da_stable(P, St, ch, q);
end
