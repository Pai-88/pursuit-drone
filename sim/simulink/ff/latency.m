% The 143 ms question: ARM edge at 3.0 s against vision latency, nominal draw and three noise seeds; what refuses, what the age is, HOLD in flight.
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', fullfile(H, 'lib', 'libfcsil_rear.dylib'));
S = sil_idx(); P = S.L; fid = fopen(fullfile(H, 'latency.csv'), 'w');
fprintf(fid, 'lat_ms,seed,arm_t,arm_cycles,took_off,refusal,age_sent_max_ms,age_sent_med_ms,cmd_hold_max_ms,stale_share_after_2s,hold_share_flight,landed,reason_left\n');
L = struct('law', 'cur', 'clamp', 12, 'nocap', 0);
for lat = [57.5 100 120 124 128 130 132 134 136 138 139 140 141 142 143 144 145 146 147 148 150 155 160 165 170]
  for sd = 1:3
    for cyc = [0 1]
      for at = [3.0 3.005 3.010 3.017]
        if at > 3.0 && (cyc || sd > 1 || lat < 128), continue; end
        C = ff_course('a'); C.T = 20; [R, M] = ff_params(C, 0, L, 'mc');
        q = pursuit_params('curve', 'go', 'lat_total', lat / 1000, 'seed', sd); R.lat_total = q.lat_total; R.L_board = q.L_board; R.T_cam = q.T_cam; R.T_cam_steps = q.T_cam_steps;
        R.seed = sd; R.cfg(11) = sd; t = M(:, 1); arm = double(t >= at);
        if cyc, arm(t >= 5 & t < 5.5) = 0; arm(t >= 8 & t < 8.5) = 0; end
        M(:, 1 + S.arm) = arm;
        maixcam_reset(R); in = Simulink.SimulationInput('pursuit_sil'); in = in.setVariable('R', R); in = in.setVariable('scn', M);
        in = in.setModelParameter('StopTime', '20', 'SimulationMode', 'accelerator'); s = sim(in); c = s.logc; p = s.logp; tt = p(:, P.t);
        mode = round(c(:, 3)); w = tt > 2 & c(:, 54) > 0; tk = any(mode == 6 | mode == 1); fl = p(:, P.h) > 0.2 & tt > 8;
        ref = max(round(c(:, 24))); ag = c(w, 54); jl = find(mode == 1, 1); rl = NaN;
        if ~isempty(jl), q2 = find((1:numel(mode))' > jl & mode ~= 1, 1); if ~isempty(q2), rl = round(c(q2, 16)); end, end
        fprintf(fid, '%g,%d,%.3f,%d,%d,%d,%.0f,%.0f,%.0f,%.3f,%.3f,%d,%g\n', lat, sd, at, cyc, tk, ref, max(ag), median(ag), max(c(w, 32)) * 1000, mean(c(tt > 2, 25)), mean(mode(fl) == 2), any(mode == 3), rl);
      end
    end
  end
end
fclose(fid); bdclose('all');
