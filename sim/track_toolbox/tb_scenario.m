function S = tb_scenario(P, seed)
%TB_SCENARIO  One walk in the 6 x 5 m room as a trackingScenario, sampled at the frame times.
%   The target stands, walks away, stops, turns 90 deg, walks behind a second person who is standing in the room,
%   stops, crouches, stands, walks back behind the second person, stops, makes a last short walk and stands.
%   Speeds, pauses, heights and the second person's place are drawn from the seed. Frame: x north, y east, z down.

s = RandStream('mt19937ar', 'Seed', seed);
H = P.people;

% ------------------------------------------------------------------ the draw
v = H.v_lo + (H.v_hi - H.v_lo) * rand(s, 1, 4);             % leg speeds, m/s
jit = @(a) a * (2 * rand(s) - 1);
S.h1 = clip(H.h_target + H.h_target_sd * randn(s), 1.55, 1.95);
S.h2 = clip(H.h_other + H.h_other_sd * randn(s), 1.50, 1.95);
S.h1_enrol = S.h1 + H.h_enrol_sd * randn(s);
S.b_jit = [jit(0.12), jit(0.12)];

% --------------------------------------------------------------- the geometry
S.a0 = [0.60 1.00];                 % aircraft start, m
S.psi0 = 20;                        % deg, first line of sight
u = @(deg) [cosd(deg) sind(deg)];
T0 = S.a0 + 3.0 * u(S.psi0);        % 3 m ahead of the aircraft
T1 = T0 + 1.90 * u(S.psi0);         % walks straight away
T2 = T1 + 1.80 * u(S.psi0 + 90);    % turns 90 deg right, passes behind the second person
T3 = [5.35 2.20];                   % back behind the second person
T4 = [5.00 1.05];                   % last short walk
S.p2 = [4.03 2.94] + S.b_jit;       % the second person, standing

% ------------------------------------------------------------------ the script
seg = struct('t', 0, 'p', T0, 'hdg', S.psi0, 'c', 0);
[seg, S.t_w1]           = stand(seg, 5.0 + jit(0.5));
[seg, ~, S.t_w1_end]    = walk(seg, T1, v(1), H.acc);
seg                     = stand(seg, 6.0 + jit(1.0));
[seg, S.t_turn]         = turn(seg, S.psi0 + 90, 1.0);
[seg, S.t_x1, S.t_x1e]  = walk(seg, T2, v(2), H.acc);
seg                     = stand(seg, 6.0 + jit(1.0));
[seg, S.t_c0, S.t_c1]   = crouch(seg, 0.8, 4.0 + jit(0.5), 0.8);
seg                     = stand(seg, 5.0 + jit(1.0));
seg                     = turn(seg, atan2d(T3(2) - T2(2), T3(1) - T2(1)), 1.0);
[seg, S.t_x2, S.t_x2e]  = walk(seg, T3, v(3), H.acc);
seg                     = stand(seg, 5.0 + jit(1.0));
seg                     = turn(seg, atan2d(T4(2) - T3(2), T4(1) - T3(1)), 1.0);
[seg, S.t_w4, S.t_w4e]  = walk(seg, T4, v(4), H.acc);
seg                     = stand(seg, max(P.T + 1 - seg.t(end), 0.5));

% ------------------------------------------------------ the toolbox trajectories
fw = 20;                                         % Hz, waypoint rate
tw = (0:1 / fw:P.T + 0.5)';
pw = [interp1(seg.t, seg.p(:, 1), tw), interp1(seg.t, seg.p(:, 2), tw)];
vw = [gradient(pw(:, 1), 1 / fw), gradient(pw(:, 2), 1 / fw)];
hw = interp1(seg.t, seg.hdg, tw);
vw(vecnorm(vw, 2, 2) < 1e-3, :) = 0;
q1 = quaternion([hw, zeros(numel(tw), 2)], 'eulerd', 'ZYX', 'frame');
traj1 = waypointTrajectory('Waypoints', [pw, zeros(numel(tw), 1)], 'TimeOfArrival', tw, ...
    'Velocities', [vw, zeros(numel(tw), 1)], 'Orientation', q1, 'SampleRate', P.fps, 'ReferenceFrame', 'NED');
hb = atan2d(S.a0(2) - S.p2(2), S.a0(1) - S.p2(1));
q2 = quaternion([hb 0 0; hb 0 0], 'eulerd', 'ZYX', 'frame');
traj2 = waypointTrajectory('Waypoints', [S.p2 0; S.p2 0], 'TimeOfArrival', [0; P.T + 0.5], ...
    'Velocities', zeros(2, 3), 'Orientation', q2, 'SampleRate', P.fps, 'ReferenceFrame', 'NED');

scene = trackingScenario('UpdateRate', P.fps, 'StopTime', (P.N - 1) / P.fps);
platform(scene, 'Trajectory', traj1, 'Dimensions', struct('Length', H.depth, 'Width', H.w_torso, ...
    'Height', S.h1, 'OriginOffset', [0 0 S.h1 / 2]));
platform(scene, 'Trajectory', traj2, 'Dimensions', struct('Length', H.depth, 'Width', H.w_torso, ...
    'Height', S.h2, 'OriginOffset', [0 0 S.h2 / 2]));
rec = record(scene);

% ----------------------------------------------------------------- the samples
n = min(numel(rec), P.N);
S.t = zeros(P.N, 1);
S.p1 = zeros(P.N, 2);  S.v1 = zeros(P.N, 2);  S.hdg1 = zeros(P.N, 1);
for k = 1:n
    r = rec(k).Poses(1);
    S.t(k) = rec(k).SimulationTime;
    S.p1(k, :) = r.Position(1:2);
    S.v1(k, :) = r.Velocity(1:2);
    e = eulerd(r.Orientation, 'ZYX', 'frame');
    S.hdg1(k) = e(1);
end
for k = n + 1:P.N                                % a stop time that rounds one frame short
    S.t(k) = S.t(k - 1) + P.dt;
    S.p1(k, :) = S.p1(k - 1, :);  S.v1(k, :) = 0;  S.hdg1(k) = S.hdg1(k - 1);
end
S.hdg2 = hb;
S.c1 = interp1(seg.t, seg.c, S.t);               % crouch fraction 0 to 1
S.speed1 = vecnorm(S.v1, 2, 2);
S.v_legs = v;
end

% ------------------------------------------------------------------------------
function [seg, t0] = stand(seg, dur)
t0 = seg.t(end) + dur;
seg = add(seg, t0, seg.p(end, :), seg.hdg(end), seg.c(end));
end

function [seg, t0] = turn(seg, hdg, dur)
t0 = seg.t(end);
h0 = seg.hdg(end);
hdg = h0 + wrapTo180(hdg - h0);
seg = add(seg, t0 + dur, seg.p(end, :), hdg, seg.c(end));
end

function [seg, t0, t1] = walk(seg, target, v, a)
%WALK  Straight leg, trapezoidal speed.
t0 = seg.t(end);
p0 = seg.p(end, :);
d = norm(target - p0);
hdg = atan2d(target(2) - p0(2), target(1) - p0(1));
hdg = seg.hdg(end) + wrapTo180(hdg - seg.hdg(end));
if d < v^2 / a, v = sqrt(d * a); end
Ta = v / a;  Tc = max(d / v - Ta, 0);  T = 2 * Ta + Tc;
tt = (0:0.02:T)';
if tt(end) < T, tt = [tt; T]; end
ss = zeros(size(tt));
for i = 1:numel(tt)
    x = tt(i);
    if x < Ta
        ss(i) = 0.5 * a * x^2;
    elseif x < Ta + Tc
        ss(i) = 0.5 * a * Ta^2 + v * (x - Ta);
    else
        y = T - x;
        ss(i) = d - 0.5 * a * y^2;
    end
end
for i = 2:numel(tt)
    seg = add(seg, t0 + tt(i), p0 + (target - p0) * ss(i) / d, hdg, seg.c(end));
end
t1 = seg.t(end);
end

function [seg, t0, t1] = crouch(seg, down, hold, up)
t0 = seg.t(end);
seg = add(seg, t0 + down, seg.p(end, :), seg.hdg(end), 1);
seg = add(seg, t0 + down + hold, seg.p(end, :), seg.hdg(end), 1);
seg = add(seg, t0 + down + hold + up, seg.p(end, :), seg.hdg(end), 0);
t1 = seg.t(end);
end

function seg = add(seg, t, p, h, c)
seg.t(end + 1, 1) = t;
seg.p(end + 1, :) = p;
seg.hdg(end + 1, 1) = h;
seg.c(end + 1, 1) = c;
end
