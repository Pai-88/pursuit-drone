function Bl = pp_blade(P, N)
%PP_BLADE  Blade tip speed and the energy in the spinning rotor, at hover and at the firmware's output limits.
%   Rotor speed from the blade-element model (sim/duct_cfd/bemt_gf2015.json, nominal geometry) on a power law
%   between its 50 g and 107 g points; thrust per motor at the limits from the SIL thrust curves a and b.
%   Inertia: the prop as a uniform rod tip to tip (ASSURE A4 report, Eq. 6: an upper bound), the bell as a ring.

J = jsondecode(fileread(fullfile(pp_root(), 'sim', 'duct_cfd', 'bemt_gf2015.json')));
nb = J.summary.nominal;
R = P.prop_d_mm / 2e3;
a = log(nb.v107.rpm / nb.v50.rpm) / log(107 / 50);
rpm_at = @(Tg) nb.v50.rpm * (Tg / 50).^a;
ua = @(u) P.thrust_a_g * u.^2;                         % g per motor
ub = @(u) P.thrust_b_lin * u + P.thrust_b_sq * u.^2;
u_c = P.thr_max_companion * P.out_limit; u_b = P.out_limit;
Bl.T_g = [N.op.T_g, ua(u_c), ub(u_c), ua(u_b), ub(u_b)];
Bl.label = {'hover', 'companion throttle cap, curve a', 'same, curve b', 'Betaflight output limit, curve a', 'same, curve b'};
Bl.rpm = [N.op.rpm, rpm_at(Bl.T_g(2:end))];
w = Bl.rpm * pi / 30;
Bl.v_tip = w * R;
Bl.I_prop = P.m_prop * (2 * R)^2 / 12;
Bl.I_bell = P.m_bell * P.rg_bell^2;
Bl.E_rot = 0.5 * (Bl.I_prop + Bl.I_bell) * w.^2;
Bl.E_rot_prop = 0.5 * Bl.I_prop * w.^2;
Bl.over_laceration = Bl.v_tip / P.v_tip_laceration;
end
