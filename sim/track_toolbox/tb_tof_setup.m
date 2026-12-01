function G = tb_tof_setup(P)
%TB_TOF_SETUP  Fixed geometry of the front VL53L5CX in 4x4: zone centres, sub-rays, and where the zones fall in the image.
%   Zone order is the wire's: row-major, row 1 the top of the view, column 1 the aircraft's left (tof.h, rangefuse.py).
%   Directions are in the body frame (x forward, y right, z down), zones square on a tangent grid.
T = P.tof;  C = P.cam;
half = tand(T.fov_deg / 2);
nz = T.rows * T.cols;
dirs = zeros(nz, 3);
rect = zeros(nz, 4);            % zone in the tangent plane: xn1 xn2 yn1 yn2 (yn + up)
for r = 1:T.rows
    for c = 1:T.cols
        i = (r - 1) * T.cols + c;
        xn = half * (2 * (c - 0.5) / T.cols - 1);
        yn = half * (1 - 2 * (r - 0.5) / T.rows);
        v = [1 xn -yn];
        dirs(i, :) = v / norm(v);
        rect(i, :) = [half * (2 * (c - 1) / T.cols - 1), half * (2 * c / T.cols - 1), ...
                      half * (1 - 2 * r / T.rows), half * (1 - 2 * (r - 1) / T.rows)];
    end
end
ns = T.nsub;
frac = ((1:ns) - 0.5) / ns;
[fx, fy] = meshgrid(frac, frac);
nray = nz * ns^2;
rays = zeros(nray, 3);  zone = zeros(nray, 1);
n = 0;
for i = 1:nz
    xn = rect(i, 1) + fx(:) * (rect(i, 2) - rect(i, 1));
    yn = rect(i, 4) - fy(:) * (rect(i, 4) - rect(i, 3));
    v = [ones(ns^2, 1), xn, -yn];
    rays(n + 1:n + ns^2, :) = v ./ vecnorm(v, 2, 2);
    zone(n + 1:n + ns^2) = i;
    n = n + ns^2;
end
G.dirs = dirs;  G.rays = rays;  G.zone = zone;  G.nz = nz;  G.rect = rect;
corner = false(nz, 1);
corner([1, T.cols, (T.rows - 1) * T.cols + 1, nz]) = true;
G.corner = corner;

% zone centres and footprints in the image (both sensors fixed to the airframe)
Rbc = tb_rot_bc(C.tilt_deg);
vc = dirs * Rbc;                 % body to camera, row vectors
G.px = [C.K(1, 1) * vc(:, 1) ./ vc(:, 3) + C.K(1, 3), C.K(2, 2) * vc(:, 2) ./ vc(:, 3) + C.K(2, 3)];
mid = (T.rows / 2 - 1) * T.cols + (1:T.cols);          % a middle row, as rangefuse.py uses rows // 2
G.pitch_px = median(abs(diff(G.px(mid + T.cols, 1))));
foot = zeros(nz, 4);
for i = 1:nz
    corners = [1 rect(i, 1) -rect(i, 3); 1 rect(i, 2) -rect(i, 3); 1 rect(i, 1) -rect(i, 4); 1 rect(i, 2) -rect(i, 4)];
    cc = corners * Rbc;
    uu = C.K(1, 1) * cc(:, 1) ./ cc(:, 3) + C.K(1, 3);
    vv = C.K(2, 2) * cc(:, 2) ./ cc(:, 3) + C.K(2, 3);
    foot(i, :) = [min(uu) max(uu) min(vv) max(vv)];
end
G.foot = foot;

% detection threshold constant: logistic in ln(signal), 90 % at the rated signal, 10 % at T.pd_span farther
G.kpd = 2 * log(9) / (2 * log(T.pd_span));
G.logit90 = log(9);
end
