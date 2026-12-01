function pt_step1_inputs()
%PT_STEP1_INPUTS  Toolbox check, inertia reconciliation and motor lag estimate.
maxNumCompThreads(2);
S = pt_setup();
v = ver;
want = {'Control System Toolbox', 'Robust Control Toolbox', 'Simulink', 'Simulink Control Design', 'DSP System Toolbox', 'Global Optimization Toolbox', 'Optimization Toolbox'};
for k = 1:numel(want)
    fprintf('%-30s %d\n', want{k}, any(strcmp({v.Name}, want{k})));
end
for f = {'systune', 'hinfstruct', 'robstab', 'wcgain', 'wcdiskmargin', 'diskmargin', 'ureal', 'slLinearizer'}
    fprintf('%-14s %s\n', f{1}, which(f{1}));
end
A = pt_inertia(S);
fprintf('check against dt_mass_props: %.2e %.2e\n', A.check);
for k = 1:numel(A.case)
    c = A.case(k);
    fprintf('%-16s %7.2f g  cg %6.2f %6.2f %6.2f  Ixx %.3e  Iyy %.3e  Izz %.3e\n', c.name, c.m_g, c.cg_mm, c.Ixx, c.Iyy, c.Izz);
end
g = A.case(1).groups;
for k = 1:numel(g), fprintf('  %-34s %6.2f g  Ixx %.3e  Iyy %.3e\n', g(k).name, g(k).g, g(k).Ixx, g(k).Iyy); end
fprintf('counted by the old estimate groups: %.3e %.3e; left out: %.3e %.3e; old values %.3e %.3e\n', A.counted, A.left_out, A.simulink);
M = pt_motor_lag();
fprintf('Kt %.4e  J %.3e %.3e %.3e  R %.3f %.3f %.3f\n', M.Kt, M.J, M.R);
for k = 1:numel(M.mass_g)
    fprintf('%7.2f g  %6.0f rpm  tau %.1f ms (%.1f to %.1f), electrical share %.2f\n', M.mass_g(k), M.w0_rpm(k), M.tau_nom(k) * 1e3, M.tau_lo(k) * 1e3, M.tau_hi(k) * 1e3, M.electrical_share(k));
end
save(fullfile(S.out, 'inputs.mat'), 'A', 'M');
end
