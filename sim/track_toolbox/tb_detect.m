function [box, score, who, boxT, depth] = tb_detect(P, Cw, Rwc, Q, nedge, upd, nscore)
%#codegen
%TB_DETECT  Person detector at the 180 x 320 input: projected boxes, occlusion, misses, score and edge jitter.
%   Cw camera position, Rwc camera-to-world rotation, Q the people. nedge (np x 4) unit jitter, upd (np x 1) uniform
%   draws for the miss test, nscore (np x 1) normal draws. boxT (np x 4) is each person's true box (NaN if behind).
C = P.cam;  D = P.det;
np = numel(Q);
boxT = nan(np, 4);  depth = inf(np, 1);
for i = 1:np
    q = Q(i);
    a = [q.hd q.hw; q.hd -q.hw; -q.hd q.hw; -q.hd -q.hw];
    wx = q.xy(1) + q.c * a(:, 1) - q.s * a(:, 2);
    wy = q.xy(2) + q.s * a(:, 1) + q.c * a(:, 2);
    X = [wx, wy, zeros(4, 1); wx, wy, -q.h * ones(4, 1)];
    Xc = [X(:, 1) - Cw(1), X(:, 2) - Cw(2), X(:, 3) - Cw(3)] * Rwc;      % world to camera, row vectors
    if any(Xc(:, 3) < 0.15), continue; end
    uu = C.K(1, 1) * Xc(:, 1) ./ Xc(:, 3) + C.K(1, 3);
    vv = C.K(2, 2) * Xc(:, 2) ./ Xc(:, 3) + C.K(2, 3);
    boxT(i, :) = [min(uu) min(vv) max(uu) max(vv)];
    depth(i) = mean(Xc(:, 3));
end
bx = zeros(np, 4);  sc = zeros(np, 1);  wh = zeros(np, 1);  n = 0;
for i = 1:np
    b = boxT(i, :);
    if any(isnan(b)), continue; end
    bc = [max(b(1), 0), max(b(2), 0), min(b(3), C.W), min(b(4), C.H)];
    if bc(3) <= bc(1) || bc(4) <= bc(2), continue; end
    area = (bc(3) - bc(1)) * (bc(4) - bc(2));
    vis = area / ((b(3) - b(1)) * (b(4) - b(2)));
    cut = bc;
    for j = 1:np                         % occlusion by anyone nearer
        if j == i || isnan(boxT(j, 1)) || depth(j) >= depth(i), continue; end
        o = boxT(j, :);
        w = min(bc(3), o(3)) - max(bc(1), o(1));
        h = min(bc(4), o(4)) - max(bc(2), o(2));
        if w > 0 && h > 0
            vis = vis * (1 - w * h / area);
            if o(1) <= bc(1) && o(3) < bc(3), cut(1) = max(cut(1), o(3)); end     % covered from the left
            if o(3) >= bc(3) && o(1) > bc(1), cut(3) = min(cut(3), o(1)); end     % covered from the right
        end
    end
    pd = D.pd_clear * min(max((vis - D.vis_zero) / (D.vis_full - D.vis_zero), 0), 1);
    if upd(i) >= pd, continue; end
    s = D.score0 * min(vis / D.vis_full, 1) ^ 0.8 + D.score_sd * nscore(i);
    if s < D.conf_min, continue; end
    bh = cut(4) - cut(2);
    sig = D.edge_px0 + D.edge_rel * bh;
    bn = cut + sig * nedge(i, :);
    if bn(3) <= bn(1) + 1 || bn(4) <= bn(2) + 1, continue; end
    n = n + 1;
    bx(n, :) = bn;  sc(n) = min(s, 0.99);  wh(n) = i;
end
box = bx(1:n, :);  score = sc(1:n);  who = wh(1:n);
end
