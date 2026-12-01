function wall(w, nw)
%WALL  Scripted charge at a dark wall (17 %) 12 m ahead, at the cell's clamp: clearance of the nose (SAF-17 asks 0.35 m). Draws 1 to 8.
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', getenv('FF_LIB'));
A = jsondecode(fileread(fullfile(H, 'laws_rs1.json'))); f = fieldnames(A); f = f(contains(f, 's3')); S = sil_idx(); P = S.L;
fid = fopen(fullfile(H, 'runs', sprintf('wall_w%d.csv', w)), 'a'); n = 0;
for i = 1:numel(f), for k = 1:8
    n = n + 1; if mod(n, nw) ~= w, continue; end
    L = A.(f{i}); C = ff_course('w15'); C.wn = NaN; C.T = 40; [R, M] = ff_params(C, k, L, 'mc'); t = M(:, 1);
    R.walls = [-Inf 12 -Inf Inf]; R.refl_wall = 0.17;
    M(:, 1 + S.script(1)) = 1; M(:, 1 + S.px) = 100; M(:, 1 + S.hidden) = 1; M(:, 1 + S.script(5)) = 0.8;
    M(:, 1 + S.wind) = 0; M(t >= 14, 1 + S.script(3)) = L.clamp;
    maixcam_reset(R); in = Simulink.SimulationInput('pursuit_sil'); in = in.setVariable('R', R); in = in.setVariable('scn', M);
    in = in.setModelParameter('StopTime', '40', 'SimulationMode', 'accelerator'); s = sim(in); p = s.logp;
    fprintf(fid, '%s,%d,%.3f,%.3f,%.3f\n', f{i}, k, 12 - max(p(:, P.x) + R.ext_front), max(p(:, P.vn)), R.drag);
end, end
fclose(fid); bdclose('all');
end
