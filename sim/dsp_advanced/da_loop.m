function out = da_loop(P, S, chipname, axis, tauT, mcase, mscale, dboost, curve, f)
%DA_LOOP  Rate loop and attitude loop for one stack and one plant corner.
%   out.L     rate loop opened at the mixer
%   out.Lang  attitude loop opened at the attitude error
if nargin < 10, f = logspace(log10(0.5), log10(0.49 * S.fs), 2400)'; end
if nargin < 9, curve = 'a'; end
chip = P.chip.(chipname);
Ts = 1 / S.fs;
z = exp(-2i * pi * f * Ts);
Hg = da_sosresp(S.g, f, S.fs);
Hd = da_sosresp(S.d, f, S.fs);
if isfield(S, 'Hfun') && ~isempty(S.Hfun), Hg = Hg .* S.Hfun(f); end
if strcmp(axis, 'roll'), pid = P.pid_roll; dmax = P.dmax_roll; else, pid = P.pid_pitch; dmax = P.dmax_pitch; end
sc = [1 1 1];
if isfield(P, 'pid_scale'), sc = P.pid_scale; end      % diagnostic scan only
Kp = P.PTERM * pid(1) * sc(1);
Ki = P.ITERM * pid(2) * sc(2);
Dgain = pid(3);
if dboost, Dgain = dmax; end
Dgain = Dgain * sc(3);
Kd = P.DTERM * Dgain * P.tpa(P.ops.(curve).throttle);
I = Ki * Ts ./ (1 - z);
D = Kd * (1 - z) / Ts;
Td = chip.hw_delay + Ts + P.t_esc;
G = da_plant(P, axis, f, tauT, mcase, mscale, curve) / 1000 .* exp(-2i * pi * f * Td);   % PID sum is scaled by 1000
out.L = G .* Hg .* (Kp + I + D .* Hd);
% setpoint to measured rate, then the angle loop: gain, PT3 at the level filter frequency, integrator
Tsp = G .* (Kp + I) ./ (1 + out.L);
w = 2 * pi * P.level_pt3_hz * 1.961459177 * Ts;
k = w / (w + 1);
pt3 = (k ./ (1 - (1 - k) * z)).^3;
out.Lang = P.level_gain * pt3 .* Tsp .* Hg ./ (2i * pi * f);
out.f = f;
out.Hg = Hg; out.Hd = Hd;
out.C = (Kp + I + D .* Hd) .* Hg;
out.G = G;
end
