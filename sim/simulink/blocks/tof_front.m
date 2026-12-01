function [mm, st, nt, amb] = tof_front(pose, person, walls, ambient, noise, g)
%TOF_FRONT  VL53L5CX, 4 x 4 zones, 45 x 45 deg, one 33 ms frame: ray casting against the room (sensor geometry only).
%   pose    [x y h roll pitch yaw]: world x north, y east, h up of the feet plane (m); roll + right wing down, pitch +
%           nose down, yaw + clockwise (rad)
%   person  [px py height hidden]    walls  [xmin xmax ymin ymax] (Inf: none)
%   ambient kcps/SPAD                noise  16 samples of unit normal noise
%   g       [sx sz sig_rel sig_abs r_person refl_person refl_wall refl_floor range17 guard_dark guard_bright amb_dark
%            amb_bright sy]: sx ahead of the CG, sz above the feet plane, sy right of the CG (m)
% Each zone is sampled by 3 x 3 rays. A ray returns the nearest surface it can see: signal falls with the square of
% distance, so the range limit for a surface is range17 x sqrt(reflectance / 0.17), scaled with ambient light in the
% proportion of the data sheet's guaranteed ranges. The zone reports the nearest cluster covering at least 2 of its 9
% rays, otherwise no target (status 255). Output order is the driver's (firmware/src/companion/tof.h, TOF_FRONT_TURNS_CW
% = 1): driver row r, column c is wire row 3 - c, column r.
mm = zeros(16, 1); st = 255 * ones(16, 1); nt = zeros(16, 1); amb = ambient * ones(16, 1);
fov = 45 * pi / 180; zone = fov / 4;
sx = g(1); sz = g(2); sy = g(14);
R = body_to_ned(pose(4), -pose(5), pose(6));           % aerospace pitch is + nose up
p0 = [pose(1); pose(2); -pose(3)] + R * [sx; sy; -sz];
if ambient <= g(12)
    f_amb = 1;
elseif ambient <= g(13)
    f_amb = 1 + (ambient - g(12)) / (g(13) - g(12)) * (g(11) / g(10) - 1);
else
    f_amb = (g(11) / g(10)) * g(13) / ambient;
end
rmax17 = g(9) * f_amb;
for r = 0:3
    for c = 0:3                                        % wire column: 0 is the aircraft's left
        e_top = fov / 2 - r * zone;
        a_left = -fov / 2 + c * zone;
        ds = zeros(9, 1); n = 0;
        for i = 0:2
            for j = 0:2
                e = e_top - (i + 0.5) * zone / 3;
                a = a_left + (j + 0.5) * zone / 3;
                vb = [cos(e) * cos(a); cos(e) * sin(a); -sin(e)];
                d = cast_ray(p0, R * vb, person, walls, g, rmax17);
                if d > 0
                    n = n + 1; ds(n) = d;
                end
            end
        end
        wire = r * 4 + c;
        drv = c * 4 + (3 - r) + 1;                     % inverse of the quarter turn in tof_wire_index
        if n >= 2
            s = sort(ds(1:n));
            near = s(1);
            k = sum(s <= near * 1.10);
            if k < 2 && n >= 2
                near = s(2);
                k = sum(s >= near & s <= near * 1.10);
            end
            if k >= 2
                z = mean(s(s >= near & s <= near * 1.10));
                z = z + noise(wire + 1) * (g(3) * z + g(4));
                mm(drv) = max(1, round(z * 1000));
                st(drv) = 5;
                nt(drv) = 1;
            end
        end
    end
end
end

function R = body_to_ned(phi, theta, psi)
cf = cos(phi); sf = sin(phi); ct = cos(theta); st = sin(theta); cp = cos(psi); sp = sin(psi);
R = [ct * cp, sf * st * cp - cf * sp, cf * st * cp + sf * sp;
     ct * sp, sf * st * sp + cf * cp, cf * st * sp - sf * cp;
     -st, sf * ct, cf * ct];
end

function t = cast_ray(p, d, person, walls, g, rmax17)
% Nearest hit along p + t d the sensor can see, 0 if none. NED axes; the floor is z = 0.
t = 0; best = inf; refl = 0;
if d(3) > 1e-6 && p(3) < 0                              % the floor
    u = -p(3) / d(3);
    if u < best, best = u; refl = g(8); end
end
for k = 1:2                                             % walls at x = walls(1:2), y = walls(3:4)
    for side = 1:2
        w = walls(2 * (k - 1) + side);
        if isfinite(w) && abs(d(k)) > 1e-9
            u = (w - p(k)) / d(k);
            if u > 0 && u < best
                best = u; refl = g(7);
            end
        end
    end
end
if person(4) < 0.5                                      % the person: an upright cylinder
    ox = p(1) - person(1); oy = p(2) - person(2);
    a = d(1)^2 + d(2)^2; b = 2 * (ox * d(1) + oy * d(2)); c = ox^2 + oy^2 - g(5)^2;
    disc = b^2 - 4 * a * c;
    if a > 1e-9 && disc >= 0
        u = (-b - sqrt(disc)) / (2 * a);
        if u > 0 && u < best
            hz = -(p(3) + u * d(3));                    % height of the hit above the floor
            if hz >= 0 && hz <= person(3)
                best = u; refl = g(6);
            end
        end
    end
end
if isfinite(best) && refl > 0 && best <= rmax17 * sqrt(refl / 0.17)
    t = best;
end
end
