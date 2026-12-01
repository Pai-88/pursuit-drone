function B = ht_pod_bc(p, F, file)
%HT_POD_BC  Film coefficients of the pod and arm, shared by the network, the 1D fin and the
%   3D CalculiX model, so the three differ only in how they conduct.
%   B = ht_pod_bc(p, F)            struct
%   B = ht_pod_bc(p, F, file)      also written as JSON for sim/heat/pod3d.py
%   Regions (by face position about the motor axis): seat (held at the base temperature),
%   podtop (annulus beyond the seat, under the bell rim), podbot (underside, in the motor's
%   wake), arm (spokes, keel and their fillets inside the throat; h along the radius from the
%   CFD speed), gin (guard inner wall), out (guard outside, lip, web, plate).
%   Hover: forced (correlations of ht_conv at 35 C film) and natural combined as a cube sum,
%   times p.k_jet; radiation added as 4 eps sigma T^3 (0.6 of it inside the guard, where the
%   surfaces mostly see each other). Rest: natural convection at a 10 K rise plus radiation.
Tf = p.Tref + 10;
SIG = 5.670374e-8;
hr = 4 * p.eps_pla * SIG * Tf^3;
cube = @(a, b) (a.^3 + b.^3).^(1/3);
nat = @(L, g) ht_conv('nat', 10, L, Tf, g);
L1 = p.r_pod - p.r_seat;
B.fly.podtop = p.k_jet * cube(ht_conv('plate', 0.6 * F.u_pod_edge, L1, Tf), nat(L1, 2)) + 0.6 * hr;
B.fly.podbot = p.k_jet * cube(ht_conv('plate', F.u_wake, 2 * p.r_pod, Tf), nat(2 * p.r_pod, 3)) + 0.6 * hr;
B.fly.r_mm = F.r_mm(:)';
B.fly.arm = (p.k_jet * cube(ht_conv('cyl', F.u_arm(:)', 1.2e-3, Tf), nat(1.2e-3, 4)) + 0.6 * hr);
B.fly.gin = cube(ht_conv('plate', 5.0, 15e-3, Tf), nat(15e-3, 1)) + 0.6 * hr;
B.fly.out = cube(ht_conv('plate', 2.0, 20e-3, Tf), nat(20e-3, 1)) + hr;
B.rest.podtop = nat(L1, 2) + hr;
B.rest.podbot = nat(2 * p.r_pod, 3) + hr;
B.rest.r_mm = B.fly.r_mm;
B.rest.arm = (nat(1.2e-3, 4) + hr) * ones(size(B.fly.r_mm));
B.rest.gin = nat(15e-3, 1) + hr;
B.rest.out = nat(20e-3, 1) + hr;
B.motor_xy_mm = 57 / sqrt(2) * [1 1];
B.r_seat_mm = p.r_seat * 1e3;
B.r_pod_mm = p.r_pod * 1e3;
B.k = p.k_pla; B.rho = p.rho_pla; B.cp = 1250;
if nargin > 2
    fid = fopen(file, 'w'); fprintf(fid, '%s', jsonencode(B, 'PrettyPrint', true)); fclose(fid);
end
end
