% HEIGHT_CORNERS  Height loop cut at the throttle: nominal go and b, and every corner. Writes height.csv, height_corners.csv.
H = fileparts(mfilename('fullpath')); U = fileparts(fileparts(H));
addpath(fullfile(U, 'old', 'lib'), fullfile(U, 'lib'), fullfile(U, 'mc'), U); addpath(H); maxNumCompThreads(1);
w = logspace(log10(2 * pi * 0.01), log10(pi / 0.02 * 0.999), 3000);
f1 = fopen(fullfile(H, 'height.csv'), 'w'); fprintf(f1, 'case,m_g,thr_hover,K_u,pm_deg,wc_hz,gm_db,w180_hz,gm_low_db,delay_ms,disk_alpha,disk_db,disk_deg,maxabs_z\n');
pr = @(n, P, h, m) fprintf(f1, '%s,%.2f,%.4f,%.3f,%.1f,%.3f,%.2f,%.2f,%.1f,%.0f,%.3f,%.2f,%.1f,%.5f\n', n, P.m * 1e3, P.thr_hover, h.opt.K_u, m.pm_deg, m.wc / 2 / pi, ...
    m.gm_db, m.w180 / 2 / pi, m.gm_low_db, m.dm_s * 1e3, m.alpha, m.dgm, m.dpm, max(abs(h.pz)));
for cv = {'go', 'b'}
    P = ctl_params(cv{1});
    for v = {struct('range_delay', 0.0165), struct('range_delay', 0), struct('K_u', P.K_u_sag), struct('tau_T', 0.060), struct('learner', false), struct('range_delay', 0.0165, 'age_comp', 0)}
        o = v{1}; q = fieldnames(o); n = cv{1}; for k = 1:numel(q), n = [n ' ' q{k} ' ' num2str(o.(q{k}), 4)]; end, if ~isfield(o, 'range_delay'), o.range_delay = 0.0165; end
        if ~isfield(o, 'learner'), o.learner = true; end
        h = height_loop_now(P, o); pr(n, P, h, loop_marg(w, h.L(w)));
    end
end
fclose(f1);
% corners: mass and drag of ff/margin_corners.m; thrust lag, thrust scale, cell voltage of mc/mc_draw.m; range read late by
% 0 or half a 33 ms timing budget (control.md section 2); both thrust curves; sag of the cell in the gain or not
f2 = fopen(fullfile(H, 'height_corners.csv'), 'w');
fprintf(f2, 'curve,m_g,drag,tauT_ms,thrust_scale,vbat,range_late_ms,sag,K_u,pm_deg,gm_db,gm_low_db,delay_ms,disk_alpha,disk_db,disk_deg,maxabs_z\n');
for cv = {'go', 'b'}, for ms = [.125 .131], for dr = [.05 .10 .15], for tt = [.03 .04 .06], for ts = [.95 1.05], for vb = [3.85 4.20]
    d = mc_draw(0); d.k = 1; d.m = ms; d.drag = dr; d.tauT = tt; d.tauR = .03; d.ts = ts; d.vbat = vb; d.rsig = .03; d.vib = 2.5; d.flown = .7; d.tofrel = .012;
    d.tofabs = .005; d.lat = .0575; d.boxs = 1.5;
    P = ctl_params(cv{1}, d); S = kf_height_steady(P);
    for rl = [0 .0165], for sg = 0:1
        K = P.K_u; if sg, K = P.K_u_sag; end
        h = height_loop_now(P, struct('learner', true, 'range_delay', rl, 'K_u', K, 'K', S.Kbar)); m = loop_marg(w, h.L(w));
        fprintf(f2, '%s,%g,%g,%g,%g,%g,%g,%d,%.3f,%.1f,%.2f,%.1f,%.0f,%.3f,%.2f,%.1f,%.5f\n', cv{1}, ms * 1e3, dr, tt * 1e3, ts, vb, rl * 1e3, sg, K, m.pm_deg, ...
            m.gm_db, m.gm_low_db, m.dm_s * 1e3, m.alpha, m.dgm, m.dpm, max(abs(h.pz)));
    end, end
end, end, end, end, end, end
fclose(f2);
T = readtable(fullfile(H, 'height_corners.csv')); fprintf('%d corners, unstable %d\n', height(T), nnz(T.maxabs_z > 1.000001));
for q = {'pm_deg', 'gm_db', 'delay_ms', 'disk_db'}, [~, i] = min(T.(q{1})); disp(q{1}); disp(T(i, :)); end
type(fullfile(H, 'height.csv'));
