function [mm, st] = tof_rear(pose, person, walls, noise, g)
%TOF_REAR  VL53L1X, one zone, 27 deg cone, short distance mode, looking aft: ray casting (sensor geometry only).
%   pose, person, walls as tof_front.   noise  one unit normal sample
%   g  [sx sz sig_rel sig_abs r_person refl_person refl_wall refl_floor range17]
% Nine rays. Status 0 with the nearest cluster, otherwise status 2 (signal fail: nothing in range).
mm = 0; st = 2;
R = body_to_ned(pose(4), -pose(5), pose(6));
p0 = [pose(1); pose(2); -pose(3)] + R * [g(1); 0; -g(2)];
half = 13.5 * pi / 180;
ds = zeros(9, 1); n = 0;
for i = 0:8
    if i == 0
        e = 0; a = 0;
    else
        ang = (i - 1) * pi / 4;
        e = half * sin(ang); a = half * cos(ang);
    end
    vb = [-cos(e) * cos(a); cos(e) * sin(a); -sin(e)];  % aft along -x
    d = cast_ray(p0, R * vb, person, walls, g, g(9));
    if d > 0
        n = n + 1; ds(n) = d;
    end
end
if n >= 2
    s = sort(ds(1:n));
    near = s(1);
    k = sum(s <= near * 1.15);
    if k >= 2
        z = mean(s(s <= near * 1.15));
        z = z + noise * (g(3) * z + g(4));
        mm = max(1, round(z * 1000));
        st = 0;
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
t = 0; best = inf; refl = 0;
if d(3) > 1e-6 && p(3) < 0
    u = -p(3) / d(3);
    if u < best, best = u; refl = g(8); end
end
for k = 1:2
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
if person(4) < 0.5
    ox = p(1) - person(1); oy = p(2) - person(2);
    a = d(1)^2 + d(2)^2; b = 2 * (ox * d(1) + oy * d(2)); c = ox^2 + oy^2 - g(5)^2;
    disc = b^2 - 4 * a * c;
    if a > 1e-9 && disc >= 0
        u = (-b - sqrt(disc)) / (2 * a);
        if u > 0 && u < best
            hz = -(p(3) + u * d(3));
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
