function t = tb_tune_full(t)
%TB_TUNE_FULL  Give every filter tuning the same fields, so configurations can sit in one struct array.
d = struct('type', '', 'angle_std_px', 0, 'accel_ang', 0, 'accel_rng', 0, 'gate', 0, 'sig_a', 0, 'sig_a_ct', 0, ...
           'sig_w', 0, 'p_cv', 0, 'p_ct', 0);
f = fieldnames(t);
for i = 1:numel(f), d.(f{i}) = t.(f{i}); end
t = d;
end
