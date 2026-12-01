% Mode sequence and refusal around the ARM edge at 140, 145 and 150 ms, with and without a second ARM cycle (nominal draw, seed 1).
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', fullfile(H, 'lib', 'libfcsil_rear.dylib'));
S = sil_idx(); P = S.L; L = struct('law', 'cur', 'clamp', 12, 'nocap', 0); fid = fopen(fullfile(H, 'latmode.txt'), 'w');
nm = {'IDLE', 'FOLLOW', 'HOLD', 'DESCEND', 'GROUNDED', 'HANDBACK', 'TAKEOFF', 'BLIND'};
for lat = [140 145 150], for cyc = 0:1
    C = ff_course('a'); C.T = 20; [R, M] = ff_params(C, 0, L, 'mc'); q = pursuit_params('curve', 'go', 'lat_total', lat / 1000);
    for g = {'lat_total', 'L_board', 'T_cam', 'T_cam_steps'}, R.(g{1}) = q.(g{1}); end
    t = M(:, 1); arm = double(t >= 3); if cyc, arm(t >= 5 & t < 5.5) = 0; end, M(:, 1 + S.arm) = arm;
    maixcam_reset(R); in = Simulink.SimulationInput('pursuit_sil'); in = in.setVariable('R', R); in = in.setVariable('scn', M);
    in = in.setModelParameter('StopTime', '20', 'SimulationMode', 'accelerator'); s = sim(in); c = s.logc; p = s.logp; tt = p(:, P.t); m = round(c(:, 3));
    i = [1; find(diff(m)) + 1]; fprintf(fid, 'lat %d ms, ARM cycled %d: h max %.2f m, age sent max %.0f, stale share 2 to 4 s %.2f, refusals %s\n  ', lat, cyc, max(p(:, P.h)), max(c(tt > 2, 54)), mean(c(tt > 2 & tt < 4, 25)), mat2str(unique(round(c(:, 24)))'));
    for j = i', fprintf(fid, '%s@%.2f(reason %d) ', nm{m(j) + 1}, tt(j), round(c(j, 16))); end, fprintf(fid, '\n');
end, end
fclose(fid); bdclose('all'); type(fullfile(H, 'latmode.txt'));
