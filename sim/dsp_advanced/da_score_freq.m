function Q = da_score_freq(P, N, S, Sfilters, axis)
%DA_SCORE_FREQ  Residual noise from the spectrum model for one stack (fast, used by the optimiser).
%   Q.rmsP   rms at the P input (filtered gyro), deg/s
%   Q.rmsD   rms at the D input (after the D-term filters, before the derivative), deg/s
%   Q.rmsU   rms of the mixer output caused by the noise, percent of motor output, loop closed
if nargin < 5, axis = 'roll'; end
if nargin < 4 || isempty(Sfilters), Sfilters = S; end
fs = S.fs; f = N.f;
Hg = da_sosresp(S.g, f, fs);
Hd = da_sosresp(S.d, f, fs);
pc = N.Sc;
Q.rmsP = trapz(f, abs(Hg).^2 .* pc);
Q.rmsD = trapz(f, abs(Hg .* Hd).^2 .* pc);
lf = N.line_f(:);
Hgl = da_sosresp(S.g, lf, fs);
Hdl = da_sosresp(S.d, lf, fs);
lp = repmat(N.line_p, size(N.line_f, 2), 1) / size(N.line_f, 2);
Q.rmsP = sqrt(Q.rmsP + sum(abs(Hgl).^2 .* lp));
Q.rmsD = sqrt(Q.rmsD + sum(abs(Hgl .* Hdl).^2 .* lp));
% mixer output from gyro noise through the controller, closed loop
o = da_loop(P, S, N.chip, axis, P.tauT, N.opts.mcase, N.opts.mscale, false, 'a', f);
Tu = o.C ./ (1 + o.L);
pu = trapz(f, abs(Tu).^2 .* pc);
ol = da_loop(P, S, N.chip, axis, P.tauT, N.opts.mcase, N.opts.mscale, false, 'a', lf);
Tul = ol.C ./ (1 + ol.L);
Q.rmsU = sqrt(pu + sum(abs(Tul).^2 .* lp)) * P.du_pct / 1000;   % PID sum / 1000 = mixer, then to motor %
end
