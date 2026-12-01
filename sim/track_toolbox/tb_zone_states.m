function [st, mm] = tb_zone_states(P, G, Z, h_sensor, pitch_nd, r90)
%#codegen
%TB_ZONE_STATES  The zone words the companion relays, from the zone returns (tof.cpp TofProcessor::process).
%   VALID 0, NO_RETURN 1, FLOOR 2. A valid return at or beyond the nearest floor point the zone's four corner rays can
%   see, less 15 % and 0.10 m, is the floor. A no-return is on the floor when all four corners meet it inside the
%   guaranteed range. A no-return otherwise carries the guaranteed range, as on the wire.
T = P.tof;
zd = T.fov_deg / T.cols;
st = ones(G.nz, 1);  mm = zeros(G.nz, 1);
sp = sind(pitch_nd);  cp = cosd(pitch_nd);
for i = 1:G.nz
    r = floor((i - 1) / T.cols);  c = mod(i - 1, T.cols);
    e_top = T.fov_deg / 2 - r * zd;  a_left = -T.fov_deg / 2 + c * zd;
    near = inf;  far = 0;  all4 = true;
    for k = 0:3
        e = e_top - floor(k / 2) * zd;  a = a_left + mod(k, 2) * zd;
        x = cosd(e) * cosd(a);  zb = -sind(e);
        down = x * sp + zb * cp;
        if down < 0.02
            all4 = false;
        else
            d = h_sensor / down;
            near = min(near, d);  far = max(far, d);
        end
    end
    if G.corner(i), guard = r90(2); else, guard = r90(1); end
    if Z.valid(i) && Z.r(i) > 0
        if isfinite(near) && Z.r(i) >= near * 0.85 - 0.10
            st(i) = 2;
        else
            st(i) = 0;
        end
        mm(i) = 1000 * Z.r(i);
    elseif all4 && far <= guard
        st(i) = 2;  mm(i) = 1000 * near;
    else
        st(i) = 1;  mm(i) = 1000 * guard;
    end
end
end
