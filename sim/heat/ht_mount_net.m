function [G, th] = ht_mount_net(p, B, mode, F, scale)
%HT_MOUNT_NET  Mount conductance of the network's PLA nodes, seat layer held at +1 K, W/K.
%   [G, th] = ht_mount_net(p, B, mode, F)          same links as ht_build (Pt, Pb, Pr, arm fins)
%   [G, th] = ht_mount_net(p, B, mode, F, scale)   film conductances of Pb and Pr times scale
%   (the radial PLA links carry p.k_rad, as in ht_build)
%   with the film coefficients of ht_pod_bc, so it compares one to one with the 1D fin and the
%   3D model. th = [theta_Pb, theta_Pr].
if nargin < 5, scale = 1; end
H = B.(mode);
k = p.k_pla; rs = p.r_seat; rp = p.r_pod; rm = (rs + rp) / 2;
Apod = pi * (rp^2 - rs^2); Atop = Apod + 2 * pi * rp * p.t_pod;
g_tb = k * p.A_seat / 0.8e-3;
g_tr = p.k_rad * 2 * pi * k * 0.4e-3 / log(rm / rs);
g_br = p.k_rad * 2 * pi * k * 1.2e-3 / log(rm / rs);
g_b0 = scale * H.podbot * p.A_seat;
hroot = interp1(H.r_mm, H.arm, 9, 'linear', 'extrap');
fin = @(h, P, A) sqrt(h * P * k * A) * tanh(sqrt(h * P / (k * A)) * p.L_arm);
g_arm = 3 * fin(hroot, p.P_spoke, p.A_spoke) + fin(hroot, p.P_keel, p.A_keel);
g_r0 = scale * (H.podtop * Atop + H.podbot * Apod) + g_arm;
A = [g_tb + g_b0 + g_br, -g_br; -g_br, g_tr + g_br + g_r0];
th = A \ [g_tb; g_tr];
G = g_tb * (1 - th(1)) + g_tr * (1 - th(2));
end
