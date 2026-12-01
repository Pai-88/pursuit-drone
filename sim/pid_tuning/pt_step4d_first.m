function pt_step4d_first()
%PT_STEP4D_FIRST  First-hover tune for a lag not yet measured: the plausible lag range, 20 to 60 ms, classical and disk
%   limits. Also the yaw setting with P left at the default and I lowered only as far as the limits need.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
tm = round(B.tau * 1e3) >= 20;
x = zeros(2, 3);
for ax = 1:2
    sel = struct('tau', tm, 'axis', ax);
    best = -inf;
    for x0 = {[22 30 45], [26 30 40]}
        [q, J] = pt_descent(@(v) score(S, B, v, sel), x0{1}, [8 30 0], [120 200 200], [2 1 0.01]);
        if J > best, best = J; xq = q; end
    end
    x(ax, :) = xq;
    fprintf('20 to 60 ms, %s: P %d I %d D %d, score %.3f\n', B.axes{ax}, xq, best);
end
first = mk('First-hover tune', x(1, :), x(2, :), [20 60]);
Bw = B; Bw.tau = [10 15 20 25 30 35 40 45 50 55 60 70 75] * 1e-3;
R = pt_eval(S, Bw, first);
for k = 1:numel(Bw.tau)
    q = abs(R.map(:, 8) - Bw.tau(k)) < 1e-6;
    fprintf('  lag %2.0f ms: pass %4d, disk %4d of %d, stable %d; PM %.1f GM %.1f attGM %.1f disk %.1f dB %.1f deg; fc %.1f to %.1f Hz\n', Bw.tau(k) * 1e3, ...
        nnz(R.pass(q)), nnz(R.pass_disk(q)), nnz(q), nnz(R.stable(q)), min(R.E(q, 1)), min(R.E(q, 2)), min(R.E(q, 4)), min(min(R.E(q, [5 7]))), min(min(R.E(q, [6 8]))), min(R.fc(q)), max(R.fc(q)));
end
Rb = pt_eval(S, B, first);
first.n_all = Rb.n; first.pass_all = Rb.n_pass; first.disk_all = Rb.n_pass_disk; first.worst_all = Rb.worst;
Rp = pt_eval(S, B, first, struct('tau', tm));
first.n = Rp.n; first.n_pass = Rp.n_pass; first.n_pass_disk = Rp.n_pass_disk; first.worst = Rp.worst; first.fc = [min(Rp.fc) max(Rp.fc)];
fprintf('first-hover tune: all corners %d of %d (disk %d); 20 to 60 ms %d of %d (disk %d), worst %s, fc %.1f to %.1f Hz\n', Rb.n_pass, Rb.n, Rb.n_pass_disk, Rp.n_pass, Rp.n, Rp.n_pass_disk, mat2str(Rp.worst, 3), first.fc);
single = T.single; table = T.table;
list = [{first}, {single}, table];
save(fullfile(S.out, 'tunes.mat'), 'first', 'table', 'list', 'single');
Y = pt_yaw2(S, B);
save(fullfile(S.out, 'yaw.mat'), 'Y');
end

function J = score(S, B, x, sel)
R = pt_eval(S, B, mk('b', x, x, [20 60]), sel);
Jm = min([min(R.J), min(R.Jd)]);
if Jm < 1.03, J = -10 + Jm; else, J = double(min(R.fc)) + 0.2 * min(Jm, 1.5); end
end

function t = mk(name, r, p, lag)
t = struct('name', name, 'roll', r, 'pitch', p, 'dmax', [r(3) p(3)], 'tpa_rate', 65, 'tpa_bp', 1800, 'level', 50, 'lag_ms', lag);
end

function Y = pt_yaw2(S, B)
Y = pt_yaw(S, B, 45, 80:-5:20);
end
