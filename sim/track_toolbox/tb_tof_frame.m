function Z = tb_tof_frame(P, G, O, Rwb, Q, rho, is5k, r90, u, nn, closest)
%#codegen
%TB_TOF_FRAME  One frame of the 16 zones: which return each zone reports, from the geometry and the data sheet.
%   O       sensor position (north, east, down)
%   Rwb     body to world
%   Q       the people (tb_person)
%   rho     [person 1, person 2, wall, floor] reflectance at 940 nm
%   is5k    true at 5 klx, false in the dark column
%   r90     per-run rated range on 17 % grey (m): [inner corner]
%   u, nn   per-zone uniform and normal draws of this frame
%   closest true for the closest-target order, false for the driver default (strongest)
% Each sub-ray takes the first surface it meets. Its signal is rho cos(i) / r^2 per unit zone area. Returns within the
% merge width form one peak. A zone reports one peak (UM2884 4.9, 4.10) if its signal passes the detection threshold
% drawn for this frame: 90 % at the rated signal, falling to 10 % at T.pd_span times the range (est).
T = P.tof;
n = size(G.rays, 1);
Ox = O(1);  Oy = O(2);  Oz = O(3);
xlo = P.room.x(1);  xhi = P.room.x(2);  ylo = P.room.y(1);  yhi = P.room.y(2);  zlo = -P.room.h;
t = zeros(n, 1);  cosi = zeros(n, 1);  rh = zeros(n, 1);  who = zeros(n, 1);

% the people in or near the field of view, in their own axes
np = numel(Q);
act = false(np, 1);  ox = zeros(np, 1);  oy = zeros(np, 1);  rcx = zeros(np, 1);  rcy = zeros(np, 1);  rad2 = zeros(np, 1);
for ip = 1:np
    rx = Q(ip).xy(1) - Ox;  ry = Q(ip).xy(2) - Oy;
    dist = hypot(rx, ry);
    if dist < 0.05, continue; end
    hb = max(Q(ip).hw, Q(ip).hd) * 1.5;
    axis_cos = (rx * Rwb(1, 1) + ry * Rwb(2, 1)) / max(dist * hypot(Rwb(1, 1), Rwb(2, 1)), 1e-9);
    if axis_cos < cosd(min(T.fov_deg / 2 * sqrt(2) + atand(hb / dist), 89)), continue; end
    act(ip) = true;
    ox(ip) = Q(ip).c * (Ox - Q(ip).xy(1)) + Q(ip).s * (Oy - Q(ip).xy(2));
    oy(ip) = -Q(ip).s * (Ox - Q(ip).xy(1)) + Q(ip).c * (Oy - Q(ip).xy(2));
    rcx(ip) = rx;  rcy(ip) = ry;
    rad2(ip) = Q(ip).hw^2 + Q(ip).hd^2;
end

for i = 1:n
    a1 = G.rays(i, 1);  a2 = G.rays(i, 2);  a3 = G.rays(i, 3);
    dxw = Rwb(1, 1) * a1 + Rwb(1, 2) * a2 + Rwb(1, 3) * a3;
    dyw = Rwb(2, 1) * a1 + Rwb(2, 2) * a2 + Rwb(2, 3) * a3;
    dzw = Rwb(3, 1) * a1 + Rwb(3, 2) * a2 + Rwb(3, 3) * a3;

    % room: exit point of a ray from inside the box
    tt = farther((xlo - Ox) / dxw, (xhi - Ox) / dxw);
    ci = abs(dxw);  rr = rho(3);  wi = 0;
    ty = farther((ylo - Oy) / dyw, (yhi - Oy) / dyw);
    if ty < tt, tt = ty;  ci = abs(dyw); end
    tz = farther((zlo - Oz) / dzw, (0 - Oz) / dzw);
    if tz < tt
        tt = tz;  ci = abs(dzw);
        if dzw > 0, rr = rho(4); end             % floor
    end

    % people
    h2 = dxw * dxw + dyw * dyw;
    for ip = 1:np
        if ~act(ip), continue; end
        cr = rcx(ip) * dyw - rcy(ip) * dxw;
        if cr * cr > rad2(ip) * h2, continue; end    % passes outside this person's bounding circle
        c = Q(ip).c;  s = Q(ip).s;
        dx = c * dxw + s * dyw;
        dy = -s * dxw + c * dyw;
        for ib = 1:3
            b1 = Q(ip).part(ib, 1);  b2 = Q(ip).part(ib, 2);  b3 = Q(ip).part(ib, 3);  b4 = Q(ip).part(ib, 4);
            t1 = (-b3 - ox(ip)) / dx;  t2 = (b3 - ox(ip)) / dx;
            t3 = (-b4 - oy(ip)) / dy;  t4 = (b4 - oy(ip)) / dy;
            t5 = (-b2 - Oz) / dzw;     t6 = (-b1 - Oz) / dzw;
            tn = farther(farther(nearer(t1, t2), nearer(t3, t4)), nearer(t5, t6));
            tf = nearer(nearer(farther(t1, t2), farther(t3, t4)), farther(t5, t6));
            if tf >= tn && tn > 0.05 && tn < tt
                tt = tn;  ci = T.person_cos;  rr = rho(ip);  wi = ip;
            end
        end
    end
    t(i) = tt;  cosi(i) = ci;  rh(i) = rr;  who(i) = wi;
end

% signal histogram per zone
nz = G.nz;
nb = ceil(T.r_max / T.bin) + 1;
S = rh .* cosi ./ max(t, 0.05).^2 / T.nsub^2;
bin = zeros(n, 1);  Hs = zeros(nz, nb);  Hr = zeros(nz, nb);
fill1 = zeros(nz, 1);
for i = 1:n
    if ~(t(i) > 0 && t(i) <= T.r_max), S(i) = 0; end      % no return; also guards the bin index below
    tb = t(i);
    if ~(tb > 0), tb = 0; end
    b = min(floor(tb / T.bin) + 1, nb);
    bin(i) = b;
    z = G.zone(i);
    if S(i) > 0
        Hs(z, b) = Hs(z, b) + S(i);
        Hr(z, b) = Hr(z, b) + S(i) * t(i);
    end
    if who(i) == 1, fill1(z) = fill1(z) + 1; end
end
w = max(round(T.merge / T.bin / 2), 1);        % half-width in bins of a merged peak
Hs3 = Hs;  Hr3 = Hr;
for j = 1:w
    for b = 1:nb
        if b + j <= nb, Hs3(:, b) = Hs3(:, b) + Hs(:, b + j);  Hr3(:, b) = Hr3(:, b) + Hr(:, b + j); end
        if b - j >= 1,  Hs3(:, b) = Hs3(:, b) + Hs(:, b - j);  Hr3(:, b) = Hr3(:, b) + Hr(:, b - j); end
    end
end

% rated signal per zone and this frame's threshold
Sref = T.rho_ref ./ (r90(1)^2) * ones(nz, 1);
Sref(G.corner) = T.rho_ref / r90(2)^2;
uc = min(max(u(:), 1e-4), 1 - 1e-4);
thr = Sref .* exp((log(uc ./ (1 - uc)) - G.logit90) / G.kpd);

pick = ones(nz, 1);  ok = false(nz, 1);
for z = 1:nz
    best = 1;
    for b = 2:nb
        if Hs3(z, b) > Hs3(z, best), best = b; end
    end
    pick(z) = best;
    if closest
        first = 0;
        for b = 1:nb
            if Hs3(z, b) >= thr(z), first = b;  break; end
        end
        if first > 0
            hi = min(first + 2 * w, nb);
            top = first;
            for b = first + 1:hi
                if Hs3(z, b) > Hs3(z, top), top = b; end
            end
            pick(z) = top;
            ok(z) = true;
        end
    else
        ok(z) = Hs3(z, best) >= thr(z) && Hs3(z, best) > 0;
    end
end

Rp = zeros(nz, 1);  Sp = zeros(nz, 1);
for z = 1:nz
    Sp(z) = Hs3(z, pick(z));
    Rp(z) = Hr3(z, pick(z)) / max(Sp(z), 1e-12);
end
acc = T.acc_dark;
if is5k, acc = T.acc_5k; end
r = Rp + max(T.acc_floor, acc * Rp) .* nn(:);

% diagnostics: what dominates the reported peak, and how much of each zone the target fills
Sw = zeros(nz, np + 1);
for i = 1:n
    z = G.zone(i);
    if abs(bin(i) - pick(z)) <= w && S(i) > 0
        Sw(z, who(i) + 1) = Sw(z, who(i) + 1) + S(i);
    end
end
zw = zeros(nz, 1);
for z = 1:nz
    best = 1;
    for b = 2:size(Sw, 2)
        if Sw(z, b) > Sw(z, best), best = b; end
    end
    zw(z) = best - 1;
end
Z = struct('r', r, 'valid', ok & r > 0.02 & Rp <= T.r_max, 'S', Sp, 'who', zw, 'fill1', fill1 / T.nsub^2);
end

function v = farther(a, b)
if a > b, v = a; else, v = b; end
end

function v = nearer(a, b)
if a < b, v = a; else, v = b; end
end
