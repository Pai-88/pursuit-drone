function M = rf_fb_mesh(S, wcase, with_packs, refine, name)
%RF_FB_MESH  Surface mesh of the ELRS receiver antenna and the conductors around it, written as STL (metres).
%   M = RF_FB_MESH(S, WCASE, WITH_PACKS, REFINE, NAME). The Antenna Toolbox method-of-moments solver takes the STL as
%   its mesh (customAntennaStl, UseFileAsMesh). Wires are flat strips of width 4a, the standard equivalent of a round
%   wire of radius a. Conductors: the Matrix board ground (a sheet), the carrier's B.Cu ground (a sheet) joined to it by
%   the BAT- lead (a strip), the two packs and the MaixCAM (closed boxes, floating), the four motor bells (closed
%   cylinders, floating). Plastic parts are left out.
%
%   WCASE  'up'    31 mm wire soldered at the board exit, standing vertical (PCB_SPEC section 9)
%          'lie'   the drawn build: 1.13 mm coax from the exit to the crest, 31 mm element along r3 WIRE at z 21.5,
%                  fed at the element root (BUILD.md section 4 step 7, DEPLOY_CORE section 6)
%          'mast'  the same coax, element stood vertical at the crest point (the drawn root), for comparison
%   REFINE 1 study mesh; 1.5 the convergence check (edge lengths / 1.5).

h_mx = 2.5/refine; h_cg = 4.0/refine; h_pk = 4.0/refine; h_mc = 3.0/refine;
ds = 1.25/refine; nt = round(12*refine); nl = max(2, round(3*refine));
zb = S.board_z; L = S.board_l; cx = S.board_c(1); cy = S.board_c(2);
ex = S.exit; wa = 2*S.wire_d; wc = 2*S.coax_d;      % strip widths 4a

% ---------------------------------------------------------------- antenna polyline ----
switch wcase
    case 'up'
        q = [ex; ex + [0 0 S.wire_len]];
        w = wa; feedk = 1; wroot = wa;
    case 'lie'
        q = [ex; S.wire_r3(1,:); S.wire_r3(2,:)];
        w = [wc wa]; feedk = 2;
    case 'mast'
        q = [ex; S.wire_r3(1,:); S.wire_r3(1,:) + [0 0 S.wire_len]];
        w = [wc wa]; feedk = 2;
    otherwise
        error('unknown case %s', wcase);
end
[st, brk] = resample_line(q, ds);
wst = w(1)*ones(size(st,1),1);
if numel(w) > 1
    iroot = brk(feedk - 1);                 % station at the element root
    wst(iroot+1:end) = w(2);
    feedst = iroot;
else
    feedst = 1;
end
[Pw, Tw, ends] = strip(st, wst, [1 0 0]);
exit_nodes = Pw(ends(1,:), 1:2);

% ---------------------------------------------------------------- BAT- lead ----
bl = S.batlead;
qb = [bl.x, cy - L/2, zb; bl.x, S.cgnd.y(2), S.cgnd.z];
[stb, ~] = resample_line(qb, 1.0);
[Pb, Tb, eb] = strip(stb, bl.w*ones(size(stb,1),1), [1 0 0]);
bl_top = Pb(eb(1,:), 1:2); bl_bot = Pb(eb(end,:), 1:2);

% ---------------------------------------------------------------- sheets ----
[Pm, Tm] = plate([cx - L/2, cx + L/2], [cy - L/2, cy + L/2], zb, h_mx, {exit_nodes, bl_top});
[Pc, Tc] = plate(S.cgnd.x, S.cgnd.y, S.cgnd.z, h_cg, {bl_bot});

parts = {Pm, Tm; Pc, Tc; Pw, Tw; Pb, Tb};
if with_packs
    for k = 1:numel(S.pack)
        [P, T] = box(S.pack(k).lo, S.pack(k).hi, h_pk); parts(end+1,:) = {P, T}; %#ok<AGROW>
    end
end
[P, T] = box(S.maix.lo, S.maix.hi, h_mc); parts(end+1,:) = {P, T};
for k = 1:size(S.motor_xy,1)
    [P, T] = cylz([S.motor_xy(k,:) 0], S.motor_r, S.motor_z, nt, nl); parts(end+1,:) = {P, T}; %#ok<AGROW>
end

P = zeros(0,3); T = zeros(0,3);
for k = 1:size(parts,1)
    T = [T; parts{k,2} + size(P,1)]; P = [P; parts{k,1}]; %#ok<AGROW>
end
[Pu, ~, ic] = uniquetol(P, 1e-6, 'ByRows', true, 'DataScale', 1);
Tu = reshape(ic(T), [], 3);
a = cross(Pu(Tu(:,2),:) - Pu(Tu(:,1),:), Pu(Tu(:,3),:) - Pu(Tu(:,1),:), 2);
Tu = Tu(vecnorm(a,2,2) > 1e-9, :);
[~, iu] = unique(sort(Tu, 2), 'rows', 'stable'); Tu = Tu(iu, :);

M.P = Pu; M.T = Tu; M.case = wcase; M.packs = with_packs; M.refine = refine;
M.feed = (Pw(ends(feedst,1),:) + Pw(ends(feedst,2),:))/2;     % mm
M.wire = st; M.wire_w = wst; M.poly = q;
M.elem = st(feedst:end, :);                                   % radiating element stations
M.stl = fullfile(S.modeldir, [name '.stl']);
stlwrite(triangulation(M.T, M.P*1e-3), M.stl);
end

% =====================================================================================================================
function [st, brk] = resample_line(q, ds)
st = q(1,:); brk = zeros(size(q,1)-1,1);
for i = 1:size(q,1)-1
    Ls = norm(q(i+1,:) - q(i,:));
    n = max(1, ceil(Ls/ds));
    u = (1:n).'/n;
    st = [st; q(i,:) + u*(q(i+1,:) - q(i,:))]; %#ok<AGROW>
    brk(i) = size(st,1);
end
end

function [P, T, ends] = strip(st, w, b0)
% flat strip along the stations; the width direction starts on b0 and is carried along the line
n = size(st,1);
d = diff(st); d = d./vecnorm(d,2,2);
t = zeros(n,3); t(1,:) = d(1,:); t(n,:) = d(end,:);
for k = 2:n-1
    v = d(k-1,:) + d(k,:); t(k,:) = v/norm(v);
end
b = zeros(n,3);
v = b0 - dot(b0, t(1,:))*t(1,:); b(1,:) = v/norm(v);
for k = 2:n
    v = b(k-1,:) - dot(b(k-1,:), t(k,:))*t(k,:); b(k,:) = v/norm(v);
end
P = [st - b.*w/2; st + b.*w/2];
ends = [(1:n).', (n+1:2*n).'];
T = zeros(2*(n-1),3);
for k = 1:n-1
    p = k; q = k+1; r = n+k; s = n+k+1;
    T(2*k-1,:) = [p r s]; T(2*k,:) = [p s q];
end
end

function [P, T] = plate(xr, yr, z, h, cons)
% rectangle at height z; each cell of CONS holds two (x, y) nodes on the boundary joined by a mesh edge
nx = max(2, round(diff(xr)/h) + 1); ny = max(2, round(diff(yr)/h) + 1);
[X, Y] = meshgrid(linspace(xr(1), xr(2), nx), linspace(yr(1), yr(2), ny));
pts = [X(:) Y(:)];
C = zeros(0,2);
for i = 1:numel(cons)
    e = cons{i};
    % drop grid points within 0.55 h of the junction segment, so none can split the shared edge
    d = e(2,:) - e(1,:); u = max(0, min(1, ((pts - e(1,:))*d.')/(d*d.')));
    keep = vecnorm(pts - (e(1,:) + u.*d), 2, 2) > 0.55*h;
    pts = pts(keep,:);
    C = [C; e]; %#ok<AGROW>
end
n0 = size(pts,1);
pts = [pts; C];
E = reshape(n0 + (1:size(C,1)), 2, []).';
DT = delaunayTriangulation(pts, E);
T = DT.ConnectivityList; Q = DT.Points;
a = abs((Q(T(:,2),1) - Q(T(:,1),1)).*(Q(T(:,3),2) - Q(T(:,1),2)) - (Q(T(:,3),1) - Q(T(:,1),1)).*(Q(T(:,2),2) - Q(T(:,1),2)))/2;
T = T(a > 1e-6, :);
P = [Q, z*ones(size(Q,1),1)];
end

function [P, T] = box(lo, hi, h)
% closed box, structured faces sharing their edge nodes
n = max(1, round((hi - lo)/h));
g = arrayfun(@(i) linspace(lo(i), hi(i), n(i)+1), 1:3, 'UniformOutput', false);
P = zeros(0,3); T = zeros(0,3);
for ax = 1:3
    o = setdiff(1:3, ax);
    [A, B] = meshgrid(g{o(1)}, g{o(2)});
    na = numel(g{o(1)}); nb = numel(g{o(2)});
    for side = [lo(ax) hi(ax)]
        Q = zeros(numel(A), 3); Q(:,o(1)) = A(:); Q(:,o(2)) = B(:); Q(:,ax) = side;
        idx = reshape(1:numel(A), nb, na);
        F = zeros(2*(na-1)*(nb-1), 3); m = 0;
        for i = 1:na-1
            for j = 1:nb-1
                p = idx(j,i); q = idx(j,i+1); r = idx(j+1,i+1); s = idx(j+1,i);
                F(m+1,:) = [p q r]; F(m+2,:) = [p r s]; m = m + 2;
            end
        end
        T = [T; F + size(P,1)]; P = [P; Q]; %#ok<AGROW>
    end
end
end

function [P, T] = cylz(c, R, zr, nt, nl)
% closed cylinder along z with flat caps, one inner ring per cap
th = (0:nt-1).'/nt*2*pi;
zv = linspace(zr(1), zr(2), nl+1).';
P = zeros(nt*(nl+1),3);
for j = 1:nl+1
    P((j-1)*nt+(1:nt),:) = [R*cos(th), R*sin(th), zv(j)*ones(nt,1)];
end
T = zeros(2*nt*nl,3); m = 0;
for j = 1:nl
    for i = 1:nt
        a = (j-1)*nt + i; b = (j-1)*nt + mod(i,nt) + 1; d = j*nt + i; e = j*nt + mod(i,nt) + 1;
        T(m+1,:) = [a b e]; T(m+2,:) = [a e d]; m = m + 2;
    end
end
for side = 1:2
    if side == 1, z = zr(1); ring0 = 0; else, z = zr(2); ring0 = nl*nt; end
    n0 = size(P,1);
    P = [P; (R/2)*cos(th), (R/2)*sin(th), z*ones(nt,1); 0 0 z]; %#ok<AGROW>
    cn = n0 + nt + 1;
    for i = 1:nt
        io = ring0 + i; jo = ring0 + mod(i,nt) + 1; ii = n0 + i; ji = n0 + mod(i,nt) + 1;
        T = [T; io jo ji; io ji ii; ii ji cn]; %#ok<AGROW>
    end
end
P(:,1) = P(:,1) + c(1); P(:,2) = P(:,2) + c(2);
end
