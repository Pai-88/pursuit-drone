% Margins of the report laws: nominal drag 0.10 at three latencies, then the worst corner (margin_corners), then a sine probe on the SIL.
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
A = jsondecode(fileread(fullfile(H, 'laws_report.json'))); N = {'cur', 'vff0', 'ffd0', 'vffT', 'ffdT'};
fid = fopen(fullfile(H, 'margins.csv'), 'w'); fprintf(fid, 'law,case,pm_deg,gm_db,disk,crossover_rad_s,delay_margin_s\n');
for i = 1:numel(N)
    L = A.(N{i});
    for lat = [.0575 .100 .150], for dr = [.05 .10 .15]
        [pm, gm, al, wc, dl] = ff_margin(L, struct('lat', lat, 'drag', dr, 'm', .1284, 'tauR', .03, 'fe', 0, 'rstd', .09));
        fprintf(fid, '%s,lat %.1f ms drag %.2f,%.1f,%.1f,%.2f,%.2f,%.2f\n', N{i}, lat * 1e3, dr, pm, gm, al, wc, dl);
    end, end
    for rs = {0.04, [0.06 0.09]}
        M = margin_corners(L, rs{1}); fprintf(fid, '%s,worst corner range noise %s m,%.1f,%.1f,%.2f,,%.2f\n', N{i}, mat2str(rs{1}), M);
    end
end
fclose(fid); type(fullfile(H, 'margins.csv'));
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
S = sil_idx(); P = S.L; fid = fopen(fullfile(H, 'probe.csv'), 'w'); fprintf(fid, 'law,w_rad_s,sil_mag,sil_phase,lin_mag,lin_phase\n');
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', fullfile(H, 'lib', 'libfcsil_ff.dylib'));
for n = {'cur', 'vffT', 'ffdT'}
    L = A.(n{1}); L.rear = 1; L.db = 0; L.fade0 = -1; L.fade1 = -0.5;
    for w = [0.8 1.5 2.5 4 6]
        C = ff_course('w15R'); C.wn = NaN; C.T = 20 + ceil(30 / (2 * pi / w)) * 2 * pi / w; C.rear = 1;
        [R, M] = ff_params(C, 0, L, 'ff'); t = M(:, 1);
        M(:, 1 + S.probe(2)) = (t >= 12) .* 2.5 * 500 / 25 .* sin(w * t);      % +/- 2.5 deg on the pitch stick, person standing
        maixcam_reset(R); in = Simulink.SimulationInput('pursuit_sil'); in = in.setVariable('R', R); in = in.setVariable('scn', M);
        in = in.setModelParameter('StopTime', num2str(C.T), 'SimulationMode', 'accelerator'); s = sim(in); c = s.logc; tt = s.logp(:, P.t);
        cmd = (c(:, 6) - 1500) / 500 * 25; pr = interp1(t, M(:, 1 + S.probe(2)), tt, 'previous', 'extrap') / 20; tot = cmd + pr;
        nT = floor((C.T - 18) / (2 * pi / w)); q = tt >= C.T - nT * 2 * pi / w & tt < C.T; e = exp(-1i * w * tt(q));
        Gs = -sum(cmd(q) .* e) / sum(tot(q) .* e);
        Gl = ff_margin_at(L, struct('lat', R.lat_total, 'drag', R.drag, 'm', R.m, 'tauR', R.tauR, 'fe', 0, 'rstd', .09), w);
        fprintf(fid, '%s,%.2f,%.3f,%.1f,%.3f,%.1f\n', n{1}, w, abs(Gs), angle(Gs) * 180 / pi, abs(Gl), angle(Gl) * 180 / pi);
    end
end
fclose(fid); type(fullfile(H, 'probe.csv')); bdclose('all');
