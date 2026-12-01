function [b, c, pat] = dt_mode_gains(F, axis_name)
%DT_MODE_GAINS  How strongly each mode is driven by a mixer axis and seen by the gyro on that axis.
%   b: modal force per newton of thrust in the mixer pattern of the axis, from the motor-seat z motion.
%   c: rotation of the flight-board standoffs about the axis, per unit modal coordinate.
%   pat: share of each mode's seat motion in the collective, roll, pitch and yaw patterns.
z = squeeze(F.seat(:, 3, :));                        % 4 x modes
s.roll  = [1 1 -1 -1]';                              % +y motors up: torque about +x
s.pitch = [-1 1 1 -1]';                              % +x motors down: torque about +y
s.yaw   = [1 -1 1 -1]';
s.coll  = [1 1 1 1]';
ax = find(strcmp(axis_name, {'roll', 'pitch', 'yaw'}));
b = (s.(axis_name)' * z)';
c = F.board(3 + ax, :)';
pr = [s.coll s.roll s.pitch s.yaw]' * z / 4;
pat = (pr.^2 ./ sum(pr.^2, 1))';
end
