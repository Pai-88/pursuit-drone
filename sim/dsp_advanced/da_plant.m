function G = da_plant(P, axis, f, tauT, mcase, mscale, curve)
%DA_PLANT  Mixer output to gyro rate (deg/s per unit), rigid body plus the FE elastic modes.
%   Rigid: four motors, thrust slope of the chosen curve, first-order lag tauT.
%   Elastic: mass-normalised CalculiX modes (t, mm); modal force from the seat z motion, gyro rate from the board rotation.
if nargin < 7, curve = 'a'; end
s = 2i * pi * f(:);
if strcmp(axis, 'roll'), J = P.Jxx; else, J = P.Jyy; end
act = P.ops.(curve).act;
M = P.modal.(mcase).(axis);
w = M.w * mscale;
el = s .* sum(M.r ./ (s.^2 + 2 * P.zeta * w .* s + w.^2), 2);
G = act * (4 * P.arm / J ./ s + el) ./ (tauT * s + 1) * 180 / pi;
end
