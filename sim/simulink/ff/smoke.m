H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
L0 = struct('law', 'cur', 'clamp', 12, 'nocap', 0);
for k = [0 1 4 8]
  tic; r = ff_run('a', k, L0, 'mc'); fprintf('k %d frac_geo %.12f rmin %.12f rms %.12f touch %d pass %d %.1fs\n', k, r.frac_geo, r.rmin, r.rms, r.touch, r.pass, toc);
end
disp(r)
L1 = struct('law', 'vff', 'clamp', 12, 'nocap', 0); L2 = L1; L2.law = 'ffd'; L3 = L2; L3.clamp = 20; L4 = L3; L4.nocap = 1;
for c = {'a', 'b15', 'c3'}, for q = {L0, L1, L2, L3, L4}
 tic; r = ff_run(c{1}, 0, q{1}, 'ff'); fprintf('%s %s cl %g nocap %d frac %.3f p95 %.2f rmin %.2f rmax %.2f cap %.2f sat %.2f vmax %.2f pmax %.1f lost %.2f clip %.2f vt %.2f ask %.1f brk %.2f/%.2f left %g %.1fs\n', c{1}, q{1}.law, q{1}.clamp, q{1}.nocap, r.frac_geo, r.p95, r.rmin, r.rmax, r.cap, r.clampsat, r.vmax, r.pmax, r.lost, r.clip, r.vt_rms, r.ask_rms_stand, r.brake_v, r.brake_d, r.left_reason, toc);
end, end
bdclose('all');
