function [x, ic] = tb_move(x, t, k, ic, ct, cw, cp, hs, nsub, g, c, lim)
%#codegen
%TB_MOVE  The kinematic follower over one frame: each command acts from its time ct, in nsub steps of hs.
%   x = [px py psi v theta]. Pitch sets the forward acceleration g tan(theta) less drag c v; yaw rate sets the heading.
%   lim = [xlo xhi ylo yhi]: the walls are solid. The aircraft's centre stops there and its speed goes to zero.
px = x(1);  py = x(2);  psi = x(3);  v = x(4);  th = x(5);
for i = 1:nsub
    tn = t + (i - 1) * hs;
    while ic < k && ct(ic + 1) <= tn + 1e-9, ic = ic + 1; end
    if ic > 0
        w = cw(ic);  th = cp(ic);
    else
        w = 0;  th = 0;
    end
    psi = psi + w * hs;
    v = v + (g * tand(th) - c * v) * hs;
    px = px + v * cosd(psi) * hs;
    py = py + v * sind(psi) * hs;
    if px < lim(1), px = lim(1);  v = 0; end
    if px > lim(2), px = lim(2);  v = 0; end
    if py < lim(3), py = lim(3);  v = 0; end
    if py > lim(4), py = lim(4);  v = 0; end
end
x = [px, py, psi, v, th];
end
