function tb_eval_run(nrun, which)
%TB_EVAL_RUN  The evaluation: 200 seeds never used in tuning, every filter with and without range fusion at 45, 70 and
%   100 ms. kf0 is the code as it stands (target_kf.py, rangefuse.py, control.py). kfR is the same code with the tuning
%   picked on the tuning seeds. ekf and imm are the toolbox filters behind the same follow law. The 70 ms set runs
%   first, as its own tag, so the main comparison is complete before the latency cases start.
[tk, te, ti] = tb_picked();
P = tb_params();
k0 = tb_filters_get(P, 'kf0');
c = tb_config('x', k0, 'box', 0.07);
if strcmp(which, '70'), stages = 0.070; else, stages = -1; end
for L = stages
    cfgs = c([]);
    if L > 0, lat = 0.070; tag = 'eval70'; else, lat = [0.045 0.100]; tag = 'evalL'; end
    for l = lat
        ms = round(1000 * l);
        for rg = ["box", "asis", "gated"]
            cfgs(end + 1) = tb_config(sprintf('kf0_%s_%d', rg, ms), k0, char(rg), l); %#ok<AGROW>
            cfgs(end + 1) = tb_config(sprintf('ekf_%s_%d', rg, ms), te, char(rg), l); %#ok<AGROW>
            cfgs(end + 1) = tb_config(sprintf('imm_%s_%d', rg, ms), ti, char(rg), l); %#ok<AGROW>
        end
        cfgs(end + 1) = tb_config(sprintf('kfR_gated_%d', ms), tk, 'gated', l); %#ok<AGROW>
    end
    if L > 0
        cfgs(end + 1) = tb_config('kf0_camera_70', k0, 'camera', 0.07); %#ok<AGROW>
        cfgs(end + 1) = tb_config('kf0_camrule_70', k0, 'camrule', 0.07); %#ok<AGROW>
        cfgs(end + 1) = tb_config('kfR_camrule_70', tk, 'camrule', 0.07); %#ok<AGROW>
    end
    tb_mc(tag, cfgs, P.eval_seeds, nrun);
end
end
