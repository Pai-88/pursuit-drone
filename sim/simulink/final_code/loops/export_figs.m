% EXPORT_FIGS  Native figures of each result: block diagrams printed from the models (print -s), responses of the Simulink runs,
%   margin and diskmarginplot (Control System and Robust Control Toolbox) of the same loops. PNG and PDF in final_code/figures.
H = fileparts(mfilename('fullpath')); F = fileparts(H); U = fileparts(F); G = fullfile(F, 'figures');
addpath(fullfile(U, 'old', 'lib'), fullfile(U, 'lib'), fullfile(U, 'mc'), U); addpath(H); maxNumCompThreads(1);
Simulink.fileGenControl('set', 'CacheFolder', getenv('FC_CACHE'), 'CodeGenFolder', getenv('FC_CACHE'), 'createDir', true);
% ---- height and bearing models, saved and printed
P = ctl_params('go'); Pb = ctl_params('b'); T = readtable(fullfile(H, 'probe_yaw.csv'));
n = T(abs(T.lat_ms - 57.5) < .01 & abs(T.tauY_ms - 50) < .01, :); P.yaw.one_way = round(mean(n.one_way_s), 4); P.yaw.T_tel = round(mean(n.tel_age_mean), 4);
m = build_height_model(P); close_system(m, 0); m = build_bearing_model(P); close_system(m, 0);
L = {'pursuit_height_final', '', 'fc_height_model'; 'pursuit_height_final', '/Companion, 50 Hz', 'fc_height_companion'; 'pursuit_height_final', '/Betaflight and motors', 'fc_height_motors'; ...
    'pursuit_bearing_final', '', 'fc_bearing_model'; 'pursuit_bearing_final', '/Vision app, yaw', 'fc_bearing_vision'};
for i = 1:size(L, 1), load_system(fullfile(H, [L{i, 1} '.slx'])); export_diagram([L{i, 1} L{i, 2}], fullfile(G, L{i, 3})); end
bdclose('all');
% ---- height step and probe of the Simulink model
[ta, ha, sa] = hstep(P); [tb, hb] = hstep(Pb);
f = nf(17, 8); ax = axes(f); plot(ax, ta, ha, tb, hb, ta, sa, 'k--'); grid(ax, 'on'); xlabel(ax, 'time, s'); ylabel(ax, 'height, m');
legend(ax, {'curve go', 'curve b', 'setpoint'}, 'Location', 'southeast'); title(ax, 'pursuit\_height\_final: 0.5 to 0.8 m step, no sensor noise (slx)'); sv(f, G, 'fc_height_step');
fprintf('step go overshoot %.1f cm, b %.1f cm\n', 100 * (max(ha) - .8), 100 * (max(hb) - .8));
% ---- margins: nominal and worst corner, native margin and diskmarginplot
C = readtable(fullfile(H, 'height_corners.csv')); [~, i] = min(C.disk_db); c = C(i, :);
d = mc_draw(0); d.k = 1; d.m = c.m_g / 1e3; d.drag = c.drag; d.tauT = c.tauT_ms / 1e3; d.tauR = .03; d.ts = c.thrust_scale; d.vbat = c.vbat; d.rsig = .03; d.vib = 2.5; d.flown = .7; d.tofrel = .012;
d.tofabs = .005; d.lat = .0575; d.boxs = 1.5; Pw = ctl_params(char(c.curve), d); K = Pw.K_u; if c.sag, K = Pw.K_u_sag; end
h1 = height_loop_now(P, struct('learner', true, 'range_delay', 0.0165)); h0 = height_loop_now(P, struct('learner', true)); h2 = height_loop_now(Pw, struct('learner', true, 'range_delay', c.range_late_ms / 1e3, 'K_u', K));
S1 = ss(h1.Ao, h1.Bo, -h1.Co, 0, .02); S2 = ss(h2.Ao, h2.Bo, -h2.Co, 0, .02);
a1 = allmargin(S1); a2 = allmargin(S2); D1 = diskmargin(S1); D2 = diskmargin(S2);
fprintf('height nominal: diskmargin %.3f (%.2f dB, %.1f deg), PM %s; worst: %.3f (%.2f dB, %.1f deg), PM %s\n', D1.DiskMargin, 20 * log10(D1.GainMargin(2)), D1.PhaseMargin(2), mat2str(a1.PhaseMargin, 3), D2.DiskMargin, ...
    20 * log10(D2.GainMargin(2)), D2.PhaseMargin(2), mat2str(a2.PhaseMargin, 3));
f = nf(17, 12); margin(S1, {2 * pi * .05, 2 * pi * 20}); grid on; sv(f, G, 'fc_height_margin');
f = nf(17, 12); margin(S2, {2 * pi * .05, 2 * pi * 20}); grid on; sv(f, G, 'fc_height_margin_worst');
f = nf(17, 12); diskmarginplot(S1, S2, {2 * pi * .1, 2 * pi * 20}); legend('nominal go', 'worst corner'); sv(f, G, 'fc_height_disk');
% ---- bearing: frequency response of the linear loop against the probe of the flight SIL
w = logspace(-1.2, log10(pi / .033 * .98), 600); Lp = bl2(P, w, .0575, .05, P.yaw.T_tel, 2); Lc = bl2(P, w, .0575, .05, P.yaw.T_tel, 1);
f = nf(17, 12); margin(frd(Lp(:), w)); hold on; sv(f, G, 'fc_bearing_margin_plant'); f = nf(17, 12); margin(frd(Lc(:), w)); sv(f, G, 'fc_bearing_margin_command');
f = nf(17, 12); tl = tiledlayout(f, 2, 1); q = n; ax = nexttile(tl); semilogx(ax, w / 2 / pi, 20 * log10(abs(Lp)), q.f_hz, 20 * log10(q.sil_mag), 'o'); grid(ax, 'on'); ylabel(ax, 'loop gain, dB'); xlim(ax, [.05 15]);
legend(ax, {'linear, plant break (lin)', 'sine probe in pursuit\_sil (sim)'}); ax = nexttile(tl); semilogx(ax, w / 2 / pi, unwrap(angle(Lp)) * 180 / pi, q.f_hz, wr(q.sil_phase), 'o'); grid(ax, 'on'); ylabel(ax, 'phase, deg'); xlabel(ax, 'frequency, Hz'); xlim(ax, [.05 15]);
sv(f, G, 'fc_bearing_probe');
p = readtable(fullfile(H, 'probe_height.csv'), 'Delimiter', ',', 'VariableNamingRule', 'preserve'); wz = logspace(log10(2 * pi * .1), log10(2 * pi * 8), 400); f = nf(17, 12); tl = tiledlayout(f, 2, 1); q = p(strcmp(p.('case'), 'go tauT 0.04'), :); Lz = h0.L(wz);
h3 = height_loop_now(P, struct('learner', true, 'K_u', P.K_u_sag)); Ls = h3.L(wz);
ax = nexttile(tl); semilogx(ax, wz / 2 / pi, 20 * log10(abs(Lz)), wz / 2 / pi, 20 * log10(abs(Ls)), '--', q.f_hz, 20 * log10(q.sil_mag), 'o'); grid(ax, 'on'); ylabel(ax, 'loop gain, dB'); legend(ax, {'linear, cell voltage held (lin)', 'linear, cell sag in the gain (lin)', 'sine probe in pursuit\_sil (sim)'});
ax = nexttile(tl); semilogx(ax, wz / 2 / pi, wr(angle(Lz) * 180 / pi), wz / 2 / pi, wr(angle(Ls) * 180 / pi), '--', q.f_hz, wr(q.sil_phase), 'o'); grid(ax, 'on'); ylabel(ax, 'phase, deg'); xlabel(ax, 'frequency, Hz'); sv(f, G, 'fc_height_probe');
% ---- PIDs: worst margins by motor lag
L = readtable(fullfile(H, 'pid_by_lag.csv'), 'Delimiter', ','); f = nf(17, 10); tl = tiledlayout(f, 1, 2);
for k = 1:2, ax = nexttile(tl); hold(ax, 'on'); y = {'rate_pm', 'rate_gm'}; for a = {'roll', 'pitch'}, for v = {'v3.4 modes', 'rigid'}
    q = L(strcmp(L.axis, a{1}) & strcmp(L.plant, v{1}), :); ls = '-o'; if strcmp(v{1}, 'rigid'), ls = '--'; end; plot(ax, q.lag_ms, q.(y{k}), ls, 'DisplayName', [a{1} ', ' v{1}]); end, end
    yl = {'worst rate phase margin, deg', 'worst rate gain margin, dB'}; lim = [45 6]; yline(ax, lim(k), 'k:', 'HandleVisibility', 'off'); grid(ax, 'on'); xlabel(ax, 'motor lag, ms'); ylabel(ax, yl{k}); legend(ax, 'Location', 'southoutside', 'NumColumns', 2); end
sv(f, G, 'fc_pid_by_lag');
% ---- the only flight cases that changed
o = getenv('FC_TS'); if ~isempty(o), S = sil_idx(); f = nf(17, 16); tl = tiledlayout(f, 4, 1, 'TileSpacing', 'compact'); tt = {'pre', 'now'};
    for k = 1:4, ax(k) = nexttile(tl); hold(ax(k), 'on'); grid(ax(k), 'on'); end %#ok<SAGROW>
    for j = 1:2, z = load(fullfile(o, tt{j}, 'ts', 's13_walkat_rear_go.mat')); t = z.p(:, 1);
        plot(ax(1), t, z.p(:, S.L.x) - .0858 + 1.5); plot(ax(2), t, hypot(z.p(:, S.L.px) - z.p(:, S.L.x), z.p(:, S.L.py) - z.p(:, S.L.y))); plot(ax(3), t, z.p(:, S.L.vn)); plot(ax(4), t, (z.c(:, 6) - 1500) / 500 * 25); end
    yline(ax(1), .35, 'k--'); yline(ax(2), 1.5, 'k--'); ylabel(ax(1), 'tail to wall, m'); ylabel(ax(2), 'CG to person, m'); ylabel(ax(3), 'forward speed, m/s'); ylabel(ax(4), {'pitch command, deg', '+ nose down'}); xlabel(ax(4), 'time, s');
    legend(ax(1), {'29 Nov code', '1 Dec code (option C)', '0.35 m'}); linkaxes(ax, 'x'); xlim(ax(1), [22 27]); title(tl, 's13\_walkat\_rear\_go, pursuit\_sil (sim)'); sv(f, G, 'fc_s13_rear'); end

function [t, h, s] = hstep(P), mdl = build_height_model(P, struct('name', 'fc_tmp_h', 'save', false, 'sp0', .5, 'sp1', .8, 't_step', 1, 't_end', 10)); o = sim(mdl); g = o.logsout;
v = g.getElement('height').Values; t = v.Time; h = v.Data(:); q = g.getElement('sp').Values; s = interp1(q.Time, q.Data(:), t, 'previous', 'extrap'); close_system(mdl, 0); end
function L = bl2(P, w, lat, ty, Tt, br), s = 1i * w; T = P.fol.T_result; Tdn = P.fol.T_wifi + P.Ts / 2 + P.T_msp; C = (P.yaw.kp + P.yaw.kd * (1 - exp(-s * T)) / T) .* (1 - exp(-s * T)) ./ (s * T); %#ok<INUSL>
d = P.yaw.one_way + P.yaw.fc_resp; A = C .* exp(-s * (Tt + Tdn)) ./ (ty * s + 1) ./ s; B = C .* (1 - exp(-s * (Tt + d))) ./ s; if br == 1, L = A + B; else, L = A ./ (1 + B); end, end
function y = wr(x), y = mod(x, 360) - 360; end
function f = nf(w, h), f = figure('Visible', 'off', 'Theme', 'light', 'Color', 'w', 'Units', 'centimeters', 'Position', [2 2 w h]); end
function sv(f, G, n), exportgraphics(f, fullfile(G, [n '.pdf']), 'ContentType', 'vector'); exportgraphics(f, fullfile(G, [n '.png']), 'Resolution', 200); close(f); fprintf('wrote %s\n', n); end
