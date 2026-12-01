function tb_traces(seed)
%TB_TRACES  Full logs of one evaluation seed for the timeline and plan figures (the first seed, not a chosen one).
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'out', 'mex'));
P = tb_params();
[tk, ~, ~] = tb_picked();
k0 = tb_filters_get(P, 'kf0');
cfgs = [tb_config('asis', k0, 'asis', 0.07), tb_config('gated', k0, 'gated', 0.07), tb_config('kfR', tk, 'gated', 0.07)];
tb_servers(1:3);
for i = 3:-1:1, L(i) = tb_link(i); end
S = tb_scenario(P, seed);
D = tb_draws(P, seed);
[R, Y] = tb_run(P, S, D, cfgs, L);
for i = 1:3
    fwrite(L(i).out, [1, 9], 'double');
    fclose(L(i).out);  fclose(L(i).in);
end
save(fullfile(here, 'out', 'trace.mat'), 'S', 'Y', 'R', 'cfgs', 'seed');
end
