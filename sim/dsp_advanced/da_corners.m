function C = da_corners(P, tau)
%DA_CORNERS  Stability corners: chip, axis, motor lag, D level, thrust curve, frame case, modes +/-15 %.
%   tau overrides the motor-lag list (used to find the largest lag that still meets the limits).
if nargin < 2, tau = P.tauT_set; end
C = struct('chip', {}, 'axis', {}, 'tau', {}, 'dboost', {}, 'mcase', {}, 'mscale', {}, 'curve', {});
for a = 1:numel(P.chips), for ax = {'roll', 'pitch'}, for t = tau(:)', for d = [false true]
for m = {'free', 'bond', 'slip'}, for s = [0.85 1 1.15], for g = P.curves
    C(end + 1) = struct('chip', P.chips{a}, 'axis', ax{1}, 'tau', t, 'dboost', d, 'mcase', m{1}, 'mscale', s, 'curve', g{1}); %#ok<AGROW>
end, end, end
end, end, end, end
end
