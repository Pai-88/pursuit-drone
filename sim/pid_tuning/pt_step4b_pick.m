function pt_step4b_pick()
%PT_STEP4B_PICK  Largest passing set for one tune, the lag-indexed table, and the first-hover tune.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
O = load(fullfile(S.out, 'tune_stage.mat'));
Out = O.Out;
def = pt_default_tune(S);
Rd = pt_eval(S, B, def);
report('Default', Rd, B);

% refine every band to single integer steps (the first pass stopped at about one eighth of each gain)
for k = 1:numel(Out)
    tm = round(B.tau * 1e3) >= Out(k).lo & round(B.tau * 1e3) <= Out(k).hi;
    for ax = 1:2
        sel = struct('tau', tm, 'axis', ax);
        [q, J] = pt_descent(@(v) band_score(S, B, v, sel), Out(k).(B.axes{ax}), [8 30 0], [120 200 200], 0.01);
        Out(k).(B.axes{ax}) = q;
        fprintf('refined band %s %s: P %d I %d D %d, score %.3f\n', Out(k).band, B.axes{ax}, q, J);
    end
end
save(fullfile(S.out, 'tune_refined.mat'), 'Out');

% one tune for every lag: the largest set that meets 45 deg and 6 dB (classical), every corner stable
lb = [8 30 0]; ub = [120 200 200];
x = zeros(2, 3);
for ax = 1:2
    sel = struct('axis', ax);
    best = -inf;
    for x0 = {Out(1).(B.axes{ax}), [32 30 40]}
        [q, J] = pt_descent(@(v) count_score(S, B, v, sel), x0{1}, lb, ub, [4 2 1 0.01]);
        if J > best, best = J; xq = q; end
    end
    x(ax, :) = xq;
    fprintf('single tune, largest passing set, %s: P %d I %d D %d, score %.4f\n', B.axes{ax}, xq, best);
end
single = mk('One tune for all lags', x(1, :), x(2, :), [10 60]);
Rs = pt_eval(S, B, single);
report(single.name, Rs, B);

% the table: one row per lag band, each checked on its own band and with its neighbours' edges
table = {};
for k = 2:numel(Out)
    t = mk(sprintf('Lag %g to %g ms', Out(k).lo, Out(k).hi), Out(k).roll, Out(k).pitch, [Out(k).lo Out(k).hi]);
    tm = round(B.tau * 1e3) >= Out(k).lo & round(B.tau * 1e3) <= Out(k).hi;
    Rb = pt_eval(S, B, t, struct('tau', tm));
    t.n = Rb.n; t.n_pass = Rb.n_pass; t.n_pass_disk = Rb.n_pass_disk; t.worst = Rb.worst; t.fc = [min(Rb.fc) max(Rb.fc)];
    Bf = B; Bf.tau = linspace(Out(k).lo, Out(k).hi, 9) * 1e-3;       % lags between the grid points
    Rm = pt_eval(S, Bf, t);
    t.n_fine = Rm.n; t.pass_fine = Rm.n_pass; t.disk_fine = Rm.n_pass_disk;
    fprintf('   between grid points: %d of %d pass, %d disk\n', Rm.n_pass, Rm.n, Rm.n_pass_disk);
    Rall = pt_eval(S, B, t);
    t.stable_all = nnz(Rall.stable); t.n_all = Rall.n;
    table{end + 1} = t; %#ok<AGROW>
    fprintf('%-18s P/I/D roll %d/%d/%d pitch %d/%d/%d: band pass %d of %d (disk %d), worst PM %.1f GM %.1f attGM %.1f, disk %.1f dB %.1f deg, fc %.1f to %.1f Hz; stable at all lags %d of %d\n', ...
        t.name, t.roll, t.pitch, t.n_pass, t.n, t.n_pass_disk, t.worst(1), t.worst(2), t.worst(4), t.worst(5), t.worst(6), t.fc, t.stable_all, t.n_all);
end
% first-hover tune, lag not yet measured: the best worst corner over the whole lag range
first = mk('First-hover tune', Out(1).roll, Out(1).pitch, [10 60]);
Rf = pt_eval(S, B, first);
report(first.name, Rf, B);
list = [{first}, {single}, table];
save(fullfile(S.out, 'tunes.mat'), 'first', 'table', 'list', 'single');
save(fullfile(S.out, 'evals.mat'), 'Rd', 'Rs', 'Rf');
end

function J = count_score(S, B, x, sel)
R = pt_eval(S, B, mk('c', x, x, [10 60]), sel);
if nnz(R.stable) < R.n, J = -1 + nnz(R.stable) / R.n; return; end
J = R.n_pass / R.n + 0.05 * min(1, min(R.J));   % most corners passing, then the best worst corner
end

function J = band_score(S, B, x, sel)
R = pt_eval(S, B, mk('b', x, x, [10 60]), sel);
Jm = min([min(R.J), min(R.Jd)]);
if Jm < 1.03, J = -10 + Jm; else, J = double(min(R.fc)) + 0.2 * min(Jm, 1.5); end
end

function t = mk(name, r, p, lag)
t = struct('name', name, 'roll', r, 'pitch', p, 'dmax', [r(3) p(3)], 'tpa_rate', 65, 'tpa_bp', 1800, 'level', 50, 'lag_ms', lag);
end

function report(name, R, B)
fprintf('%s: %d of %d pass (%.1f %%), disk %d, stable %d; worst rate PM %.1f GM %.1f, attitude GM %.1f, disk rate %.1f dB %.1f deg, disk attitude %.1f dB %.1f deg\n', ...
    name, R.n_pass, R.n, 100 * R.n_pass / R.n, R.n_pass_disk, nnz(R.stable), R.worst(1), R.worst(2), R.worst(4), R.worst(5), R.worst(6), R.worst(7), R.worst(8));
for k = 1:numel(B.tau)
    q = abs(R.map(:, 8) - B.tau(k)) < 1e-6;
    fprintf('   lag %2.0f ms: pass %5d of %5d, stable %5d, worst PM %5.1f, GM %5.1f, att GM %5.1f\n', B.tau(k) * 1e3, nnz(R.pass(q)), nnz(q), nnz(R.stable(q)), min(R.E(q, 1)), min(R.E(q, 2)), min(R.E(q, 4)));
end
end
