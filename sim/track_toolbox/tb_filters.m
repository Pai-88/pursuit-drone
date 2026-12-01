function FS = tb_filters(P)
%TB_FILTERS  The filters the study compares. kf0 is target_kf.py with the values of config.py, run by the real code.
K = P.kf;
FS.kf0 = struct('type', 'kf', 'angle_std_px', K.angle_std_px, 'accel_ang', K.accel_ang, ...
                'accel_rng', K.accel_rng, 'gate', K.gate);
FS.ekf = struct('type', 'ekf', 'angle_std_px', 2.0, 'sig_a', 1.5);
FS.imm = struct('type', 'imm', 'angle_std_px', 2.0, 'sig_a', 0.8, 'sig_a_ct', 1.0, 'sig_w', 60, ...
                'p_cv', 0.97, 'p_ct', 0.90);
end
