function sil_probe(which)
%SIL_PROBE  Sine probe on the stick Betaflight reads, stock pursuit_sil.slx on lib/libfcsil_now.dylib, against the linear loop.
%   which: 'height' (throttle stick; scripted hover at 0.5 m) or 'yaw' (yaw stick; real follow law, person standing 3 m
%   ahead, yaw deadband off, slew open). Probe steps at 20k + 3 ms, where Betaflight takes the companion's value, so the
%   logged stick and the probe are the same sampled sequence: L = -U / (U + P). Range noise 4 mm, vibration 0.3 m/s^2, box noise 0.2 px.
H = fileparts(mfilename('fullpath')); F = fileparts(H); U = fileparts(F);
addpath(fullfile(U, 'old', 'lib'), fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc'), U); addpath(H); maxNumCompThreads(1);
cd(getenv('FC_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', fullfile(F, 'lib', 'libfcsil_now.dylib'));
S = sil_idx(); t1 = 16;
q = {'range_sigma', 0.004, 'acc_vib', 0.3, 'box_sigma_px', 0.2, 'gait', 0, 'msp_jitter_ms', 0};   % small, not zero: an exactly repeating range is the frozen-sensor fault
fid = fopen(fullfile(H, ['probe_' which '.csv']), 'w');
if strcmp(which, 'height')
    fprintf(fid, 'case,f_hz,sil_mag,sil_phase,lin_mag,lin_phase,linsag_mag,linsag_phase\n');
    J = {}; for f = [.3 .5 .8 1.0 1.3 1.7 2.2 3.0], J(end+1, :) = {'go', f, {}}; J(end+1, :) = {'b', f, {}}; end %#ok<AGROW>
    for f = [.5 1.0 1.7], J(end+1, :) = {'go', f, {'tauT', .06}}; end %#ok<AGROW>
else
    fprintf(fid, 'lat_ms,tauY_ms,f_hz,sil_mag,sil_phase,one_way_s,tel_age_mean,tel_age_min,tel_age_max\n');
    J = {}; for lat = [.0575 .045 .100 .140], for f = [.15 .25 .4 .6 1.0 1.6 2.5 3.5 5 7 9 12]
        if lat ~= .0575 && ~ismember(f, [.25 .4 1.0 2.5 5 9]), continue; end
        J(end+1, :) = {lat, f, {'lat_total', lat}}; end, end %#ok<AGROW>
    for ty = [.033 .067], for f = [.25 .4 1.0 2.5 5 9], J(end+1, :) = {.0575, f, {'tauY', ty}}; end, end %#ok<AGROW>
    for ty = [.033 .05 .067], for lat = [.0575 .140], for f = [2 3 3.5 4 4.5 6 7], J(end+1, :) = {lat, f, {'lat_total', lat, 'tauY', ty}}; end, end, end %#ok<AGROW>
    for f = [2.5 5], for sd = [2 3], J(end+1, :) = {.0575, f, {'tauY', .033, 'seed', sd}}; end, end %#ok<AGROW>
end
if strcmp(which, 'yaw'), py.sys.path().append(H); end
for i = 1:size(J, 1)
    f = J{i, 2}; w = 2 * pi * f;
    n = max(4, ceil(8 * f)); if strcmp(which, 'yaw'), n = max(4, ceil(10 * f)); end
    Tw = ceil(n / f / 0.02) * 0.02;                       % at least n cycles; least squares, not a whole number
    T = t1 + 3 + max(3 / f, 6) + Tw; T = ceil(T * 50) / 50; cv = 'go'; if strcmp(which, 'height'), cv = J{i, 1}; end
    R = pursuit_params('curve', cv, q{:}, J{i, 3}{:});
    M = sil_scn(T, 0.001); t = M(:, 1); M(t >= 3, 1 + S.arm) = 1;
    ts = floor((t - 0.003 + 1e-9) / 0.02) * 0.02;         % the held probe's own time
    if strcmp(which, 'height'), col = 3; amp = 0.012 * 950; else, col = 4; amp = 8 * 500 / 200; end
    M(:, 1 + S.probe(col)) = (ts >= t1) .* amp .* sin(w * ts);
    maixcam_reset(R);
    if strcmp(which, 'yaw'), M(:, 1 + S.script(1)) = double(t < 10); py.importlib.import_module('fc_probe').install(true); end
    in = Simulink.SimulationInput('pursuit_sil'); in = in.setVariable('R', R); in = in.setVariable('scn', M);
    in = in.setModelParameter('StopTime', num2str(T), 'SimulationMode', 'accelerator'); s = sim(in);
    tt = s.logp(:, 1); k = tt >= T - Tw - 1e-9; U_ = s.logp(k, S.L.ch1 - 1 + col); P_ = interp1(t, M(:, 1 + S.probe(col)), tt(k));
    if any(round(s.logc(k, 3)) ~= 1), fprintf('%s f %g: not in FOLLOW all the time\n', which, f); end
    X = [sin(w * tt(k)) cos(w * tt(k)) ones(nnz(k), 1) tt(k)]; a = X \ U_; b = X \ P_; a = a(2) + 1i * a(1); b = b(2) + 1i * b(1);
    G = -conj(a) / (conj(a) + conj(b));
    if strcmp(which, 'height')
        d = mc_draw(0); P = ctl_params(cv, d); P.tau_T = R.tauT; l = height_loop_now(P, struct('learner', true)); l2 = height_loop_now(P, struct('learner', true, 'K_u', P.K_u_sag));
        L = l.L(w); L2 = l2.L(w);
        fprintf(fid, '%s tauT %g,%.3f,%.4f,%.1f,%.4f,%.1f,%.4f,%.1f\n', cv, R.tauT, f, abs(G), angle(G) * 180 / pi, abs(L), angle(L) * 180 / pi, abs(L2), angle(L2) * 180 / pi);
    else
        z = cellfun(@double, cell(py.importlib.import_module('fc_probe').stats()));
        fprintf(fid, '%g,%g,%.3f,%.4f,%.1f,%.4f,%.4f,%.4f,%.4f\n', R.lat_total * 1e3, R.tauY * 1e3, f, abs(G), angle(G) * 180 / pi, z);
    end
end
fclose(fid); type(fullfile(H, ['probe_' which '.csv'])); bdclose('all');
end
