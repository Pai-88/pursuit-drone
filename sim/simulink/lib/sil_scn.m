function M = sil_scn(t_end, dt)
%SIL_SCN  The scenario input matrix with its neutral values: time, then the channels of sil_idx.
%   Pilot: MSP OVERRIDE on, sticks centred, throttle low, not armed. Person 3 m ahead, standing. No faults.
if nargin < 2, dt = 0.02; end
S = sil_idx();
t = (0:dt:t_end + dt)';
M = zeros(numel(t), 1 + S.n_scn);
M(:, 1) = t;
c = 1;                                              % column offset for time
M(:, c + S.ovr) = 1;
M(:, c + S.stick) = repmat([1500 1500 1000 1500], numel(t), 1);
M(:, c + S.px) = 3.0;
M(:, c + S.ph) = 1.75;
M(:, c + S.ambient) = 6;
M(:, c + S.script(1)) = 1;                          % scripted source
M(:, c + S.script(5)) = 0.5;                        % alt
M(:, c + S.script(6)) = 7;                          % ARMED, LOCKED, ALT_HOLD
end
