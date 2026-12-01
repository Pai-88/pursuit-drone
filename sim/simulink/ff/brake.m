% Braking from 2.5 and 4.0 m/s: scripted source (no follow law, person out of the room, front cap off, clamp 20 in the trial library).
% Nose 20 deg down until the speed is reached, then nose up at 12, 16 or 20 deg until 0.2 m/s, or for 1.0 s only (reverse_brake_s) and level
% after. Shield rear rule as compiled (no rear sensor: 10 deg per m/s of forward speed). Delay is only scripted command to motor, and the
% person's stop would add the estimate's delay (RESULTS_ff.md).
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', fullfile(H, 'lib', 'libfcsil_ff.dylib'));
S = sil_idx(); P = S.L; fid = fopen(fullfile(H, 'brake.csv'), 'w'); fprintf(fid, 'v0,drag,nose_up_deg,hold,reached,t_stop_s,d_stop_m,v_after_1s\n');
L = struct('law', 'cur', 'clamp', 20, 'nocap', 1);
for dr = [0.05 0.10 0.15], L.drag = dr;
    for v0 = [2.5 4.0]
        sw = NaN; T = 45;
        for pass = 0:6
            C = ff_course('w15'); C.wn = NaN; C.T = T; [R, M] = ff_params(C, 0, L, 'ff'); t = M(:, 1);
            M(:, 1 + S.script(1)) = 1; M(:, 1 + S.px) = 500; M(:, 1 + S.hidden) = 1; M(:, 1 + S.script(5)) = 0.8;
            M(t >= 12, 1 + S.script(3)) = 20; up = NaN; hold = 0;
            if pass > 0
                if isnan(sw), break; end
                ups = [12 16 20 12 16 20]; up = ups(pass); hold = pass > 3;
                M(t >= sw, 1 + S.script(3)) = -up; if hold, M(t >= sw + 1.0, 1 + S.script(3)) = 0; end
            end
            maixcam_reset(R); in = Simulink.SimulationInput('pursuit_sil'); in = in.setVariable('R', R); in = in.setVariable('scn', M);
            in = in.setModelParameter('StopTime', num2str(T), 'SimulationMode', 'accelerator'); s = sim(in); p = s.logp; tt = p(:, P.t); vn = p(:, P.vn);
            if pass == 0
                i = find(tt > 12 & vn >= v0, 1); fprintf('drag %.2f v0 %.1f reached %d top %.2f\n', dr, v0, ~isempty(i), max(vn));
                if isempty(i), fprintf(fid, '%.1f,%.2f,,,0,,,%.2f\n', v0, dr, max(vn)); break; end
                sw = tt(i); T = min(45, sw + 14); continue
            end
            i0 = find(tt >= sw, 1); i1 = find(tt > sw & vn < 0.2, 1); ia = find(tt >= sw + 1, 1);
            if isempty(i1), i1 = numel(tt); end
            fprintf(fid, '%.1f,%.2f,%d,%d,1,%.2f,%.2f,%.2f\n', v0, dr, up, hold, tt(i1) - tt(i0), p(i1, P.x) - p(i0, P.x), vn(ia));
        end
    end
end
fclose(fid); bdclose('all'); type(fullfile(H, 'brake.csv'));
