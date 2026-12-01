function R = dt_landing_case(A, sole, v, tilt_deg, opt)
%DT_LANDING_CASE  Runs pursuit_landing.slx for one sole, touchdown speed and tilt, and reads the results.
%   A from dt_mass_props. tilt_deg banks the aircraft toward foot 1 about the axis across the diagonal.
%   opt.k_frame (N/mm, default 60.3), opt.alpha (s/m, default 0.525), opt.stress_scale (default 1), opt.t_stop (s).
if nargin < 5, opt = struct(); end
if ~isfield(opt, 'k_frame'), opt.k_frame = 60.3; end   % per foot, inertia relief (sim, drop_fatigue.md 4.1)
if ~isfield(opt, 'alpha'), opt.alpha = 1.5 * (1 - 0.65) / 1.0; end  % restitution 0.65 at 1 m/s (est)
if ~isfield(opt, 't_stop'), opt.t_stop = 0.06 + 0.06 * (tilt_deg > 0); end
if ~isfield(opt, 'stress_scale'), opt.stress_scale = 1; end
L = dt_foam_law(sole, opt.k_frame, opt.stress_scale);
cg = A.cg_mm;
foot = [A.foot_xy_mm, -(A.foot_h_mm + L.t_mm) * ones(4, 1)] - cg;
guard = [60.17 60.17 0] - cg;                % bed-face edge of guard 1, outboard (radius 28.09, drop_fatigue.md)
u = [-1 1 0]' / sqrt(2);
th = deg2rad(tilt_deg);
K = [0 -u(3) u(2); u(3) 0 -u(1); -u(2) u(1) 0];
Rp = eye(3) + sin(th) * K + (1 - cos(th)) * K * K;
gap = 0.2;                                   % mm, first foot above the floor at release
z0 = gap - min((Rp * foot')');
z0 = z0(3);
vb = Rp' * [0; 0; -v];
I = A.I_g_mm2 * 1e-9;                        % kg m2
in = Simulink.SimulationInput('pursuit_landing');
in = in.setVariable('tab_x', L.travel_mm' * 1e-3);
in = in.setVariable('tab_F', L.F_N');
in = in.setVariable('hc_alpha', opt.alpha);
in = in.setVariable('pose_R', Rp);
in = in.setVariable('pose_t', [0 0 z0] * 1e-3);
in = in.setVariable('v_base', vb');
in = in.setVariable('foot_pts', foot * 1e-3);
in = in.setVariable('guard_pt', guard * 1e-3);
in = in.setVariable('body_m', A.mass_g * 1e-3);
in = in.setVariable('body_moi', [I(1, 1) I(2, 2) I(3, 3)]);
in = in.setVariable('body_poi', [I(2, 3) I(3, 1) I(1, 2)]);
in = in.setVariable('t_stop', opt.t_stop);
out = sim(in);
t = out.tout;
F = zeros(numel(t), 4); d = F;
for i = 1:4
    F(:, i) = squeeze(out.(sprintf('F%d', i)).Data);
    d(:, i) = squeeze(out.(sprintf('d%d', i)).Data);
end
vg = squeeze(out.vg.Data);
zg = squeeze(out.zguard.Data);
R.sole = sole; R.label = L.label; R.v = v; R.tilt_deg = tilt_deg; R.t_mm = L.t_mm;
R.k_frame = opt.k_frame; R.alpha = opt.alpha; R.stress_scale = opt.stress_scale;
[pk, ik] = max(F, [], 1);
R.peak_N = pk;
R.peak_foot_N = max(pk);
[~, worst] = max(pk);
R.worst_foot = worst;
t0 = nan(1, 4);
for i = 1:4
    q = find(F(:, i) > 1e-3, 1, 'first');
    if ~isempty(q), t0(i) = t(q); end
end
R.t_contact_ms = t0 * 1e3;
R.time_to_peak_ms = (t(ik)' - t0) * 1e3;
R.travel_peak_mm = max(d, [], 1) * 1e3;
R.foam_peak_mm = interp1(L.travel_mm, L.foam_mm, R.travel_peak_mm);   % at the deepest point the rate term is zero
R.strain_peak = R.foam_peak_mm / L.t_mm;
R.limit_strain = L.limit_strain;
R.bottomed = R.foam_peak_mm >= L.limit_mm;
R.bottomed_any = any(R.bottomed);
R.floor_peak_N = max(sum(F, 2));
R.rebound_ms = max(vg(t > min(t0)));
R.guard_min_mm = min(zg) * 1e3;
R.limit_mm = L.limit_mm; R.F_at_limit_N = L.F_at_limit_N;
R.t = t; R.F = F; R.vg = vg;
end
