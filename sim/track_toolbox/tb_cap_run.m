function tb_cap_run(nrun)
%TB_CAP_RUN  A follow-up to the evaluation: the crouch-onset failure it exposed, and one candidate fix, the box range
%   capped at 1.10 times the ground-plane range. Paired, on 200 seeds used for nothing else.
error('tb_cap_run: retired. The cap was rejected, and the rule it changed now lives only in vision/pursuit. Results: out/mc/capchk.');
P = tb_params(); %#ok<UNRCH>
[tk, ~, ~] = tb_picked();
k0 = tb_filters_get(P, 'kf0');
c = tb_config('x', k0, 'gated', 0.07);
cfgs = c([]);
cfgs(end + 1) = tb_config('kf0_gate_70', k0, 'gated', 0.070);
cfgs(end + 1) = tb_config('kf0_cap_70', k0, 'gated', 0.070, struct('cap', 1.10));
cfgs(end + 1) = tb_config('kfR_gate_70', tk, 'gated', 0.070);
cfgs(end + 1) = tb_config('kfR_cap_70', tk, 'gated', 0.070, struct('cap', 1.10));
cfgs(end + 1) = tb_config('kfR_cap_45', tk, 'gated', 0.045, struct('cap', 1.10));
cfgs(end + 1) = tb_config('kfR_cap_100', tk, 'gated', 0.100, struct('cap', 1.10));
tb_mc('capchk', cfgs, 4001:4200, nrun);
end
