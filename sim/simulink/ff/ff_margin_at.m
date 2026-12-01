function G = ff_margin_at(L, q, w)
% GENERATED from ff_margin.m: the loop gain at the frequencies w
%FF_MARGIN  Range loop cut at the pitch command, linear, base MATLAB: phase margin (deg), gain margin (dB, smallest above
%   and below 1 as the magnitude), symmetric disk margin (the largest factor-of-change disk radius, 2 x for S - T),
%   crossover (rad/s), delay margin (s). Person standing: the person's own speed is the disturbance.
%   q: lat exposure to motor command s, drag N per m/s, m kg, tauR s, fe flow scale error, rstd range noise (m).
L = defaults(L);
s = 1i * w; g = 9.80665;
Tc = 0.033;                                            % camera frame
pt1 = @(f) 1 ./ (s / (2 * pi * f) + 1);
pt3 = @(f) pt1(f * 1.961459).^3;                       % Betaflight's PT3 cut-off factor (spec)
X = pt3(50) ./ (s .* (q.tauR * s + 1));
A = X .* (5 + 0.5 * s .* pt3(2)) ./ (1 + 5 * X);       % ANGLE loop (spec, pid.c), as level_axis in build_sil_model.m
P = g * pi / 180 ./ (s .* (s + q.drag / q.m));
zoh = exp(-s * Tc / 2);                                % the command held a camera frame (latency is to its first use)
D = exp(-s * q.lat);
[Hp, Hv] = kf(7.0, q.rstd, Tc, w);                     % stock range channel
x2r = -D;                                              % range = person - x
F = pt1(4.0); lag = 0.040; Tvn = 0.010 + 0.003 + 0.016 + 0.014;   % newest flow speed: pass, line, Python, tail
if strcmp(L.law, 'cur')
    U = (L.kp * Hp + L.kd * Hv) .* x2r;
else
    own = (1 + q.fe) * F .* exp(s * lag) .* D;         % own travel at the exposure, on the flow's clock
    if L.est == 1
        [~, Hv2] = kf(L.qp, q.rstd, Tc, w);
        vt = Hv2 .* (x2r + own);
    else
        vt = Hv .* x2r + s .* own;
    end
    vt = vt ./ (L.tau * s + 1);
    vn = (1 + q.fe) * s .* F .* exp(-s * Tvn);
    hz = q.lat + 0.1;
    U = L.kp * (Hp .* x2r + L.lead * hz * (vt - vn)) + L.kd * (vt - vn);
    if strcmp(L.law, 'ffd'), U = U + L.kf * (180 / pi) * L.kdrag_lo / (L.m * g) * vt; end
end
G = -U .* zoh .* A .* P;
end

function L = defaults(L)
D = struct('law', 'cur', 'kp', 7.3, 'kd', 6.5, 'tau', 0.3, 'est', 1, 'qp', 3, 'lead', 0, 'kf', 1, 'kdrag_lo', 0.102, 'm', 0.1284);
f = fieldnames(D); for i = 1:numel(f), if ~isfield(L, f{i}), L.(f{i}) = D.(f{i}); end, end
end

function [Hp, Hv] = kf(qa, r, dt, w)
% steady TargetKF (constant velocity, white acceleration qa per step), z to [position, rate]
persistent C; if isempty(C), C = containers.Map(); end
key = sprintf('%g_%g_%g_%s', qa, r, dt, mat2str(w)); if C.isKey(key), q = C(key); Hp = q{1}; Hv = q{2}; return; end
F = [1 dt; 0 1]; Q = qa^2 * [dt^4/4 dt^3/2; dt^3/2 dt^2]; P = eye(2); H = [1 0];
for i = 1:3000, P = F * P * F' + Q; K = P * H' / (H * P * H' + r^2); P = (eye(2) - K * H) * P; end
Ac = (eye(2) - K * H) * F; z = exp(1i * w * dt);
Hp = zeros(size(w)); Hv = Hp;
for i = 1:numel(w), y = (z(i) * eye(2) - Ac) \ (K * z(i)); Hp(i) = y(1); Hv(i) = y(2); end
C(key) = {Hp, Hv};
end
