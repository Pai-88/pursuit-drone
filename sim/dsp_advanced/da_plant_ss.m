function G = da_plant_ss(P, axis, tauT, mcase, mscale, curve)
%DA_PLANT_SS  State-space form of da_plant, modes below 400 Hz: mixer output to gyro rate, deg/s.
if strcmp(axis, 'roll'), J = P.Jxx; else, J = P.Jyy; end
act = P.ops.(curve).act;
M = P.modal.(mcase).(axis);
keep = M.w * mscale < 2 * pi * 400;
w = M.w(keep) * mscale; r = M.r(keep);
n = numel(w);
A = zeros(2 * n + 1); B = zeros(2 * n + 1, 1); C = zeros(1, 2 * n + 1);
B(1) = 4 * P.arm / J; C(1) = 1;
for q = 1:n
    i = 2 * q;
    A(i:i + 1, i:i + 1) = [0 1; -w(q)^2 -2 * P.zeta * w(q)];
    B(i + 1) = r(q); C(i + 1) = 1;
end
G = ss(A, B, C, 0) * ss(tf(1, [tauT 1])) * (act * 180 / pi);
end
