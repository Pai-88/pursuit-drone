function R = mc_params(cv, d, varargin)
%MC_PARAMS  pursuit_params with one joint draw applied. The case's own name-value pairs come last and win.
if d.k == 0
    R = pursuit_params('curve', cv, varargin{:});
    return
end
B = pursuit_params('curve', cv);                       % nominal, for the base values
q0 = interp1(B.ocv_tab, B.q_bp, d.vbat);               % charge drawn at that rest voltage (P30B shape, est)
arm = B.flow_arm(:) - [d.cgx; d.cgy; 0];               % CG moved forward / right: every lever arm shrinks by it
ov = {'m', d.m, 'J', B.J * d.m / B.m_cad, 'tauT', d.tauT, 'tauR', d.tauR, 'drag', d.drag, 'q0_mAh', q0, ...
    'flow_arm', arm, 'front_x', B.front_x - d.cgx - d.fbias, 'front_y', B.front_y - d.cgy, ...
    'cam_x', B.cam_x - d.cgx, 'cam_y', B.cam_y - d.cgy, ...
    'ext_front', B.ext_front - d.cgx, 'ext_rear', B.ext_rear + d.cgx, ...
    'range_sigma', d.rsig, 'lens_h', B.lens_h + d.rbias, 'cam_h_above', B.cam_h_above - d.rbias, ...
    'flow_noise', d.flown, 'acc_vib', d.vib, 'tof_sigma_rel', d.tofrel, 'tof_sigma_abs', d.tofabs, ...
    'lat_total', d.lat, 'box_sigma_px', d.boxs, 'seed', d.nseed};
if isfield(d, 'rear'), ov = [ov {'rear_fitted', d.rear}]; end      % diag_rear.m only
R = pursuit_params('curve', cv, ov{:}, varargin{:});
R.thr_g = R.thr_g * d.ts;
[R.v_hover, R.thr_hover] = hp(R, R.q0_mAh);
[~, t0] = hp(R, 0);                                    % gate 3 measures the seed on this aircraft at a full cell
R.hover_seed = round(t0 * 100) / 100 + d.seed_err + R.seed_error;
R.cfg(1) = R.hover_seed;
end

function [v, thr] = hp(R, q0)
% pursuit_params hover_point, with the charge as an argument
Th = R.hover_g / R.k_lift;
Ph = interp1(R.pw_g, R.pw_w, Th) * R.n_mot + R.P_av;
Rtot = R.res_tab(2) + R.r_path;
e = interp1(R.q_bp, R.ocv_tab, q0);
v = 0.5 * (e + sqrt(max(e^2 - 4 * Rtot * Ph, 0)));
ug = interp1(R.thr_g * (v / R.v_ref)^2, R.thr_u, Th, 'linear', 1);
att = 1 - (R.sag_full - R.sag_warn) / R.sag_full * min(max((v - R.sag_warn) / (R.sag_full - R.sag_warn), 0), 1);
thr = ug / (R.out_lim * att);
end
