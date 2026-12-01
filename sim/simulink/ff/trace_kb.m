% Trace of the s13 cells inside the keep-out, library FF_LIB: env TR = "course,law,draw".
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
A = jsondecode(fileread(fullfile(H, 'laws_rk.json'))); S = sil_idx(); P = S.L; q = split(string(getenv('TR')), ',');
[r, o] = ff_run(char(q(1)), str2double(q(3)), A.(char(q(2))), 'ff2'); i0 = find(o.t >= 22.4, 1); i1 = find(o.t >= 27, 1);
fprintf('%s vfwd %.3f tail %.2f\n t range x vn asked sent pitch mode shield front rear flowv(c20..)\n', getenv('TR'), r.q_vfwd, r.q_clear);
for i = i0:5:i1, fprintf('%5.2f %5.2f %5.2f %5.2f %6.1f %6.1f %6.1f %d %3d %5.2f %5.2f\n', o.t(i), o.rg(i), o.p(i, P.x), o.p(i, P.vn), o.ask(i), o.pc(i), o.p(i, P.pitch) * 57.3, o.mode(i), o.sh(i), o.c(i, 35), o.c(i, 38)); end
bdclose('all');
