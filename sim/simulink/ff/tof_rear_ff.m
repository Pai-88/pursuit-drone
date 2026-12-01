function [mm, st] = tof_rear(pose, person, walls, noise, g)
%TOF_REAR  The parent's block (g(10) = 0, the ideal sensor: same rays, same arithmetic) or a VL53L1X-like one (g(10) = 1), ff study only.
%   Realistic (est): the code's 27 deg cone, 15 Hz; the pose 35 ms old (half the 50 ms budget and the read), nothing beyond g(11) m is ever
%   reported, noise g(12) m plus a run bias g(13), per frame: no return with probability g(14), untrusted status g(15), false short return g(16).
%   noise: 4 unit normals; element 1 is the parent's.
persistent old
mm = 0; st = 2;
if g(10) > 0.5
    if isempty(old), old = pose; end
    cur = pose; f = 0.035 / 0.066; pose = cur + f * (old - cur); old = cur;
end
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
    if g(10) > 0.5, d = cast_ray(p0, R * vb, person, walls, g, 10); if d > g(11), d = 0; end, end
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
        if g(10) > 0.5
            z = z + g(13) + noise(1) * g(12);
            if z <= g(11), mm = max(1, round(z * 1000)); st = 0; end
        else
            z = z + noise(1) * (g(3) * z + g(4));
            mm = max(1, round(z * 1000));
            st = 0;
        end
    end
end
if g(10) > 0.5
    u = 0.5 * erfc(-noise(2:4) / sqrt(2));
    if u(3) < g(16), mm = round(100 + 600 * u(1)); st = 0;       % a false short return
    elseif u(2) < g(15), mm = 0; st = 5;                         % a status the code does not trust
    elseif u(1) < g(14), mm = 0; st = 2;                         % nothing found although something is there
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
