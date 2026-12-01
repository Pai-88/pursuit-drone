H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
A = jsondecode(fileread(fullfile(H, 'laws_rear.json'))); X = readlines(fullfile(H, 'runs', 'rear_w0.csv')); S = sil_idx(); P = S.L;
K = str2num(getenv('TR_K')); fid = fopen(fullfile(H, 'trace_rear.txt'), 'w'); %#ok<ST2NM>
[r, o] = ff_run('q_B', K, A.vffT_I, 'ff2'); i0 = find(o.t >= 22.8, 1); i1 = find(o.t >= 26.5, 1);
fprintf(fid, 'q_B vffT_I draw %d: tail clearance %.2f\n t   range tail vn   asked sent pitch mode shield front_d rear_d\n', K, r.q_clear);
for i = i0:5:i1, fprintf(fid, '%5.2f %5.2f %5.2f %5.2f %6.1f %6.1f %6.1f %d %3d %5.2f %5.2f\n', o.t(i), o.rg(i), o.p(i, P.x) - 0.0858 + 1.5, o.p(i, P.vn), o.ask(i), o.pc(i), o.p(i, P.pitch) * 57.3, o.mode(i), o.sh(i), o.c(i, 35), o.c(i, 38)); end
fclose(fid); bdclose('all'); type(fullfile(H, 'trace_rear.txt'));
