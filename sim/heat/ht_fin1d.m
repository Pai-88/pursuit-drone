function R = ht_fin1d(p, B, mode)
%HT_FIN1D  One-dimensional fin model of the motor mount: pod annulus and the four arms.
%   R = ht_fin1d(p, B, 'fly' | 'rest')    B from ht_pod_bc (same film coefficients as the 3D model)
%   The seat edge (r = r_seat) is held at theta = 1 (the base's rise over the room).
%   Pod annulus, r_seat to r_pod, thickness t:   k t (1/r) d/dr (r dtheta/dr) = (h_top + h_bot) theta
%   Four arms in parallel at the rim (three teardrop spokes, A 4.0 mm2, P 9.5 mm, and the keel,
%   A 6.6 mm2, P 13.4 mm), r_pod to the throat at 26.55 mm, h(r) from the CFD speed (B.arm):
%       k A theta'' = h(x) P theta,  theta = 0 at the guard (m L > 20, so the tip does not matter)
%   Rim edge: -k t 2 pi r_pod theta' = (G_arms + h_rim 2 pi r_pod t) theta
%   Under the seat: the pod's own thickness and the underside film in series, in parallel.
%   Finite differences, second order, 400 points per arm and 200 across the annulus.
H = B.(mode);
k = p.k_pla; t = p.t_pod; rs = p.r_seat; rp = p.r_pod; L = 26.55e-3 - rp;
harm = @(r_m) interp1(H.r_mm * 1e-3, H.arm, r_m, 'linear', 'extrap');
% ---- arms
n = 400; x = linspace(0, L, n)'; dx = x(2) - x(1);
arms = struct('name', {'spoke', 'spoke', 'spoke', 'keel'}, 'A', {p.A_spoke, p.A_spoke, p.A_spoke, p.A_keel}, ...
              'P', {p.P_spoke, p.P_spoke, p.P_spoke, p.P_keel});
G_arm = zeros(4, 1); prof = zeros(n, 2);
for a = 1:4
    h = harm(rp + x);
    main = -2 * k * arms(a).A / dx^2 - h * arms(a).P;
    off = k * arms(a).A / dx^2 * ones(n, 1);
    K = spdiags([off main off], -1:1, n, n);
    b = zeros(n, 1);
    K(1, :) = 0; K(1, 1) = 1; b(1) = 1;
    K(n, :) = 0; K(n, n) = 1; b(n) = 0;
    th = K \ b;
    G_arm(a) = k * arms(a).A * (-3 * th(1) + 4 * th(2) - th(3)) / (-2 * dx);
    if a == 1, prof(:, 1) = th; end
    if a == 4, prof(:, 2) = th; end
end
G_arms = sum(G_arm);
% ---- pod annulus
m = 200; r = linspace(rs, rp, m)'; dr = r(2) - r(1);
hz = H.podtop + H.podbot;
K = sparse(m, m); b = zeros(m, 1);
for i = 2:m - 1
    rw = r(i) - dr / 2; re = r(i) + dr / 2;
    K(i, i - 1) = k * t * rw / dr^2 / r(i);
    K(i, i + 1) = k * t * re / dr^2 / r(i);
    K(i, i) = -k * t * (rw + re) / dr^2 / r(i) - hz;
end
K(1, 1) = 1; b(1) = 1;
Grim = G_arms + H.podtop * 2 * pi * rp * t;                % arms plus the rim edge film
K(m, m - 2) = k * t * 2 * pi * rp / (2 * dr);
K(m, m - 1) = -4 * k * t * 2 * pi * rp / (2 * dr);
K(m, m) = 3 * k * t * 2 * pi * rp / (2 * dr) + Grim;
th = K \ b;
Q_ann = -k * t * 2 * pi * rs * (-3 * th(1) + 4 * th(2) - th(3)) / (2 * dr);
G_under = 1 / (t / (k * p.A_seat) + 1 / (H.podbot * p.A_seat));
R.G = Q_ann + G_under;                                    % W/K seat to room through the PLA
R.G_under = G_under; R.G_annulus = Q_ann; R.G_arms_root = G_arm; R.theta_rim = th(end);
R.share_arms = G_arms * th(end) / R.G;
R.r_pod_mm = r * 1e3; R.theta_pod = th;
R.x_arm_mm = (rp + x) * 1e3; R.theta_spoke = prof(:, 1) * th(end); R.theta_keel = prof(:, 2) * th(end);
hroot = harm(rp + 0.5e-3);
R.penetration_mm = 1e3 * sqrt(k * p.A_spoke / (hroot * p.P_spoke));
end
