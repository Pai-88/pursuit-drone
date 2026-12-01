function [p, f] = pp_gutin(B, rpm, T, Q, R, Re_frac, c0, r, theta_deg, nh)
%PP_GUTIN  Rotor loading noise from Gutin's steady-loading theory, rms pressure of each harmonic of the BPF.
%   [p, f] = pp_gutin(B, rpm, T, Q, R, Re_frac, c0, r, theta_deg, nh)
%   B blades; rpm; thrust T (N) and torque Q (N m) of one rotor; tip radius R (m); the loads act at Re_frac R;
%   observer at distance r (m) and angle theta_deg from the rotor axis on the thrust side (0 = straight above a
%   hovering rotor, 90 = in the rotor plane, 180 = straight below); nh harmonics.
%   p (Pa rms), nh x numel(theta); f (Hz), nh x 1.
%
%   Gutin (1936), NACA TM 1195 (1948), in the SI form of e.g. Marte and Kurtz, JPL TR 32-1462 (1970):
%     p_m = m B Omega / (2 sqrt(2) pi c0 r) * | -T cos(theta) + Q c0 / (Omega Re^2) | * J_mB(m B Omega Re sin(theta) / c0)
%   Steady loads only: no thickness noise, no unsteady loading (inflow, spokes, duct), compact far field.
Om = rpm * 2 * pi / 60;
Re = Re_frac * R;
th = deg2rad(theta_deg(:)');
m = (1:nh)';
f = m * B * Om / (2 * pi);
load = abs(-T * cos(th) + Q * c0 / (Om * Re^2));               % 1 x n
x = (m * B * Om * Re / c0) * sin(th);                           % nh x n
p = (m * B * Om / (2 * sqrt(2) * pi * c0 * r)) .* load .* abs(besselj(repmat(m * B, 1, numel(th)), x));
end
