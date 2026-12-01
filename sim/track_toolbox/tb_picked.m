function [tk, te, ti, names, T] = tb_picked()
%TB_PICKED  The tunings tb_pick chose on the tuning seeds.
here = fileparts(mfilename('fullpath'));
T = tb_summary('tuneB');
q = load(fullfile(here, 'out', 'mc', 'tuneB', 'configs.mat'));
n = {q.cfgs.name};
names = [tb_pick(T, "kf_"), tb_pick(T, "ekf_"), tb_pick(T, "imm_")];
tk = q.cfgs(strcmp(n, names(1))).tune;
te = q.cfgs(strcmp(n, names(2))).tune;
ti = q.cfgs(strcmp(n, names(3))).tune;
end
