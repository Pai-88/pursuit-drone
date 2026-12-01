H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
La = jsondecode(fileread(fullfile(H, 'laws_tune1.json')));
for q = {{'f18', 0}, {'f18', 303}}
 [r, o] = ff_run('t1', q{1}{2}, La.(q{1}{1}), 'ff'); fprintf('%s %d frac %.2f rmin %.2f\n', q{1}{1}, q{1}{2}, r.frac_geo, r.rmin);
 S = sil_idx; 
 for t = 14:0.5:40
  i = find(o.t >= t, 1); fprintf('%5.1f rg %.2f vp %.2f va %.2f ask %5.1f sent %5.1f pitch %5.1f sh %3d fstate %d fd %.2f\n', t, o.rg(i), o.p(i, S.L.pspeed), o.va(i), o.ask(i), o.pc(i), o.p(i,S.L.pitch)*57.3, o.sh(i), round(o.c(i,34)), o.c(i,35));
 end
end
bdclose('all');
