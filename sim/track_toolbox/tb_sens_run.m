function tb_sens_run(nrun)
%TB_SENS_RUN  How far the range-fusion finding depends on the estimated inputs: the code as it stands and the proposed
%   rule, 70 ms, 60 seeds, one input changed at a time.
P = tb_params();
k0 = tb_filters_get(P, 'kf0');
cases = {'base', struct();
         'light clothes, 0.60', struct('rho1', 0.60);
         'grey clothes, 0.17', struct('rho1', 0.17);
         'dull wall, 0.30', struct('rhow', 0.30);
         'minimum-spec sensor', struct('partz', -3);
         'closest-target order', struct('closest', true);
         'daylit room, 5 klx', struct('k5', true)};
c = tb_config('x', k0, 'asis', 0.07);
cfgs = c([]);
for i = 1:size(cases, 1)
    for rg = ["asis", "gated"]
        cfgs(end + 1) = tb_config(sprintf('%s|%s', cases{i, 1}, rg), k0, char(rg), 0.07, cases{i, 2}); %#ok<AGROW>
    end
end
for m = [0.20 0.50 0.80]
    cfgs(end + 1) = tb_config(sprintf('margin %.2f|gated', m), k0, 'gated', 0.07, struct('margin', m)); %#ok<AGROW>
end
tb_mc('sens', cfgs, P.eval_seeds(1:60), nrun);
end
