function F = ht_cfd_flow(p)
%HT_CFD_FLOW  Rotor slipstream speeds at the motor and the arm, from the lip-duct CFD.
%   F = ht_cfd_flow(p)
%   Source: sim/duct_cfd/fig_record/data/lip/cells.csv (OpenFOAM RANS, actuator disk at 24.25 gf,
%   lip duct, docs/record/notes/cfd.md). The CFD has no motor body (hub rod of radius 3.05 mm),
%   so the speed just outside the bell (r 6.75 to 9 mm) is taken as the speed past the bell.
%   Speeds are scaled to the hover thrust by sqrt(T / T_cfd) (momentum theory).
%   Frame heights: rotor plane 11.6 mm above the bed; the spokes and keel stand 0 to 4 mm above
%   the bed, 7.6 to 11.6 mm below the rotor plane.
f = fullfile(ht_root(), 'sim', 'duct_cfd', 'fig_record', 'data', 'lip', 'cells.csv');
T_cfd = 0.237894;                                   % N per rotor in the CFD (summary.csv)
T_hov = p.mass_g / 4 * 9.80665e-3;                  % N per rotor at hover
F.scale = sqrt(T_hov / T_cfd);
F.ok = isfile(f);
F.r_mm = (8:0.5:26.5)';
if ~F.ok
    F.u_bell_ax = p.u_bell_ax; F.u_bell_sw = p.u_bell_sw;
    F.u_arm = 13 * F.scale * ones(size(F.r_mm)); F.u_arm(F.r_mm > 22) = 3 * F.scale;
    F.u_pod_edge = 10 * F.scale; F.u_wake = 3;
    return
end
C = readmatrix(f, 'NumHeaderLines', 1);             % x_mm r_mm u_ax u_rad u_swirl speed p disk
x = C(:, 1); r = C(:, 2); ua = C(:, 3); usw = C(:, 5);
k = x >= 1 & x <= 10 & r >= 6.75 & r <= 9;
F.u_bell_ax = mean(abs(ua(k))) * F.scale;
F.u_bell_sw = mean(abs(usw(k))) * F.scale;
F.u_arm = zeros(size(F.r_mm));
for i = 1:numel(F.r_mm)
    k = x >= 7.6 & x <= 11.6 & abs(r - F.r_mm(i)) <= 0.75;
    if ~any(k), k = x >= 7.6 & x <= 11.6 & abs(r - F.r_mm(i)) <= 1.5; end
    F.u_arm(i) = mean(hypot(ua(k), usw(k))) * F.scale;
end
k = x >= 9 & x <= 12 & r >= 7 & r <= 9;
F.u_pod_edge = mean(hypot(ua(k), usw(k))) * F.scale;   % flow turning round the pod rim
F.u_wake = 0.3 * F.u_pod_edge;                          % under the pod, behind the motor (est)
end
