function M = da_td_metrics(P, yP, yD, fs, axis)
%DA_TD_METRICS  Residual rms at the P and D inputs and at the motor command, first 0.5 s dropped.
if nargin < 5, axis = 'roll'; end
if strcmp(axis, 'roll'), pid = P.pid_roll; else, pid = P.pid_pitch; end
i0 = round(0.5 * fs) + 1;
M.rmsP = rms(yP(i0:end) - mean(yP(i0:end)));
M.rmsD = rms(yD(i0:end) - mean(yD(i0:end)));
Kp = P.PTERM * pid(1);
Kd = P.DTERM * pid(3) * P.tpa(P.throttle);
u = Kp * yP(2:end) - Kd * diff(yD) * fs;
M.rmsU = rms(u(i0:end) - mean(u(i0:end))) / 1000 * P.du_pct;   % percent of motor output
end
