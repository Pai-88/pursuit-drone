function pt_step6f_between()
%PT_STEP6F_BETWEEN  Final table rows at nine evenly spaced lags inside each band, on every other corner.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
Z = zeros(numel(T.table), 3);
for k = 1:numel(T.table)
    t = T.table{k};
    Bf = B; Bf.tau = linspace(t.lag_ms(1), t.lag_ms(2), 9) * 1e-3;
    R = pt_eval(S, Bf, t);
    Z(k, :) = [R.n R.n_pass R.n_pass_disk];
    fprintf('%s: %d of %d pass, %d meet the limits on disk margins, %d stable\n', t.name, R.n_pass, R.n, R.n_pass_disk, nnz(R.stable));
end
save(fullfile(S.out, 'between.mat'), 'Z');
end
