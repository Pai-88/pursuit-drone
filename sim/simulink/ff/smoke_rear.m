H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
A = jsondecode(fileread(fullfile(H, 'laws_rear.json')));
r = ff_run('a', 0, A.cur_N, 'mc'); fprintf('k0 a cur N frac_geo %.12f rmin %.12f rms %.12f\n', r.frac_geo, r.rmin, r.rms);
f = {'cur_N', 'cur_I', 'cur_R', 'vffT_I', 'vffT_R'};
for c = {'q_B', 'w30_E', 'w30_A', 'a', 'z'}, for i = 1:5
    r = ff_run(c{1}, 401, A.(f{i}), 'ff2');
    fprintf('%s %s rmin %.2f land %d frac %.2f tail %.2f fb %.3f fc %.3f vnc %.3f back %.2f s13 %g s14 %g\n', c{1}, f{i}, r.rmin, r.land, r.frac_geo, r.tail_clear, r.false_block, r.false_clear, r.vnc, r.backing, r.s13_pass, r.s14_pass);
end, end
bdclose('all');
