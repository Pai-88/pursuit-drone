function tb_tune_run(nrun)
%TB_TUNE_RUN  Tuning sweep on 20 seeds kept apart from the evaluation seeds, 70 ms, the proposed range rule.
%   kf_range_accel stays at 7 or above: under 7 the repository's own margin test fails (config.py, review item 73).
P = tb_params();
L = 0.070;
c = tb_config('kf0', tb_filters_get(P, 'kf0'), 'gated', L);
cfgs = c([]);
for b = [30 45 60 90]
    for r = [7 10]
        t = struct('type', 'kf', 'angle_std_px', 6, 'accel_ang', b, 'accel_rng', r, 'gate', P.kf.gate);
        cfgs(end + 1) = tb_config(sprintf('kf_a6_b%g_r%g', b, r), t, 'gated', L); %#ok<AGROW>
    end
end
for a = [1.5 3 5]
    for q = [1.5 3 5]
        t = struct('type', 'ekf', 'angle_std_px', a, 'sig_a', q);
        cfgs(end + 1) = tb_config(sprintf('ekf_a%g_q%g', a, q), t, 'gated', L); %#ok<AGROW>
    end
end
for v = [1 2 3]
    for k = [3 5 8]
        t = struct('type', 'imm', 'angle_std_px', 2, 'sig_a', v, 'sig_a_ct', k, 'sig_w', 30, 'p_cv', 0.97, 'p_ct', 0.90);
        cfgs(end + 1) = tb_config(sprintf('imm_a2_v%g_c%g_w30', v, k), t, 'gated', L); %#ok<AGROW>
    end
end
tb_mc('tuneB', cfgs, P.tune_seeds, nrun);
end
