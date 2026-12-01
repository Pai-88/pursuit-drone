function M = rf_tb_mesh(S, wcase, with_cell, refine, stlname)
%RF_TB_MESH  Surface mesh of the receiver antenna, the flight board's ground and (optionally) the cell, written as STL.
%   M = RF_TB_MESH(S, WCASE, WITH_CELL, REFINE, STLNAME). The Antenna Toolbox method-of-moments solver takes the STL
%   as its mesh (customAntennaStl, UseFileAsMesh). Wires are flat strips of width 4a (the standard equivalent of a
%   round wire of radius a). The strip joins the board at one board-edge mesh edge, which carries the feed.
%
%   WCASE  'route'   the fitted 31 mm wire laid along the route drawn in params.json from the board's -y edge
%          'up'      the fitted 31 mm wire stood up at the same pad, leaning out from the cell by S.lean_deg
%          'pigtail' the route exactly as drawn: 1.13 mm coax to a 31 mm bare element, fed at the element's root
%   REFINE 1 for the study mesh, 2 for half the edge length (the convergence check).

if nargin < 4, refine = 1; end
h_board = 2.5/refine;                     % mm board mesh
ds = 1.25/refine;                         % mm along a wire
nt = 16*refine; nl = 18*refine;           % cell: around, along

zb = S.board_z; Lb = S.board_l;
pad = [S.pad_x, -Lb/2, zb];               % feed: the board's -y edge at the x of the drawn connector

switch wcase
    case 'route'
        q = S.route;
        q = q(q(:,2) < pad(2), :);        % the drawn route beyond the board edge
        q = trim_len([pad; q], S.wire_len);
        feed_k = 1;
    case 'up'
        a = deg2rad(S.lean_deg);
        q = [pad; pad + S.wire_len*[sin(a) 0 cos(a)]];
        feed_k = 1;
    case 'pigtail'
        q = S.route;
        q = [pad; q(q(:,2) < pad(2), :)];
        feed_k = size(q,1) - 2;           % vertex index (after the pad) of the element root
    otherwise
        error('unknown case %s', wcase);
end

[st, ~, brk] = resample_line(q, ds);
switch wcase
    case 'pigtail'
        wshield = 2*S.coax_d; welem = 2*S.elem_d;
        wst = wshield*ones(size(st,1),1);
        iroot = brk(feed_k);              % station at the element root
        wst(iroot+1:end) = welem;         % strip narrows at the first station past the root
        feedst = iroot;
    otherwise
        wst = 2*S.wire_d*ones(size(st,1),1);
        feedst = 1;
end

[Pw, Tw, ends] = strip(st, wst);

% board, with the strip's first-station nodes on its -y edge
[Pb, Tb] = board(Lb, zb, Pw(ends(1,:),1:2), h_board);

P = [Pb; Pw]; T = [Tb; Tw + size(Pb,1)];
if with_cell
    [Pc, Tc] = can(S.cell_r, S.cell_l, S.cell_c, nt, nl);
    T = [T; Tc + size(P,1)]; P = [P; Pc];
end

[Pu, ~, ic] = uniquetol(P, 1e-7, 'ByRows', true, 'DataScale', 1);
Tu = ic(T);
if size(Tu,2) ~= 3, Tu = reshape(Tu, [], 3); end

a = cross(Pu(Tu(:,2),:) - Pu(Tu(:,1),:), Pu(Tu(:,3),:) - Pu(Tu(:,1),:), 2);
Tu = Tu(vecnorm(a,2,2) > 1e-9, :);

M.P = Pu; M.T = Tu;
M.feed = (Pw(ends(feedst,1),:) + Pw(ends(feedst,2),:))/2;      % mm
M.wire = st; M.wire_w = wst;
M.len = sum(vecnorm(diff(q),2,2));
M.stl = fullfile(S.modeldir, [stlname '.stl']);
stlwrite(triangulation(M.T, M.P*1e-3), M.stl);                  % metres
end

% -----------------------------------------------------------------------------
function q = trim_len(q, L)
% the polyline cut to length L from its first point
s = [0; cumsum(vecnorm(diff(q),2,2))];
k = find(s >= L, 1);
if isempty(k), return; end
u = (L - s(k-1))/(s(k) - s(k-1));
q = [q(1:k-1,:); q(k-1,:) + u*(q(k,:) - q(k-1,:))];
end

function [st, s, brk] = resample_line(q, ds)
% stations along the polyline, keeping its vertices; brk(i) = station index of vertex i+1
st = q(1,:); brk = zeros(size(q,1)-1,1);
for i = 1:size(q,1)-1
    L = norm(q(i+1,:) - q(i,:));
    n = max(1, ceil(L/ds));
    u = (1:n).'/n;
    st = [st; q(i,:) + u*(q(i+1,:) - q(i,:))]; %#ok<AGROW>
    brk(i) = size(st,1);
end
s = [0; cumsum(vecnorm(diff(st),2,2))];
end

function [P, T, ends] = strip(st, w)
% flat strip along stations; the width direction starts along x and is carried along the line
n = size(st,1);
t = zeros(n,3);
d = diff(st); d = d./vecnorm(d,2,2);
t(1,:) = d(1,:); t(n,:) = d(end,:);
for k = 2:n-1
    v = d(k-1,:) + d(k,:);
    t(k,:) = v/norm(v);
end
b = zeros(n,3); b0 = [1 0 0];
b(1,:) = b0;                              % first edge along x: it lies on the board's -y edge
for k = 2:n
    v = b(k-1,:) - dot(b(k-1,:), t(k,:))*t(k,:);
    b(k,:) = v/norm(v);
end
P = [st - b.*w/2; st + b.*w/2];
ends = [(1:n).', (n+1:2*n).'];
T = zeros(2*(n-1),3);
for k = 1:n-1
    p = k; q = k+1; r = n+k; s = n+k+1;
    T(2*k-1,:) = [p r s];
    T(2*k,:)   = [p s q];
end
end

function [P, T] = board(L, z, edge_xy, h)
% rectangle at height z, with the two strip nodes on its -y edge
nv = round(L/h) + 1;
v = linspace(-L/2, L/2, nv);
[X, Y] = meshgrid(v, v);
pts = [X(:) Y(:)];
keep = true(size(pts,1),1);
for i = 1:2
    keep = keep & vecnorm(pts - edge_xy(i,:), 2, 2) > 0.55*h;
end
pts = [pts(keep,:); edge_xy];
na = size(pts,1) - 1; nb = size(pts,1);
DT = delaunayTriangulation(pts, [na nb]);
T = DT.ConnectivityList;
Q = DT.Points;
a = abs((Q(T(:,2),1) - Q(T(:,1),1)).*(Q(T(:,3),2) - Q(T(:,1),2)) - ...
        (Q(T(:,3),1) - Q(T(:,1),1)).*(Q(T(:,2),2) - Q(T(:,1),2)))/2;
T = T(a > 1e-6, :);
P = [Q, z*ones(size(Q,1),1)];
end

function [P, T] = can(R, L, c, nt, nl)
% closed cylinder along y: wall, and each end cap with one inner ring
th = (0:nt-1).'/nt*2*pi;
yv = linspace(-L/2, L/2, nl+1).';
P = zeros(nt*(nl+1),3);
for j = 1:nl+1
    P((j-1)*nt+(1:nt),:) = [R*cos(th), yv(j)*ones(nt,1), R*sin(th)];
end
T = zeros(2*nt*nl,3); m = 0;
for j = 1:nl
    for i = 1:nt
        a = (j-1)*nt + i; b = (j-1)*nt + mod(i,nt) + 1;
        d = j*nt + i;     e = j*nt + mod(i,nt) + 1;
        T(m+1,:) = [a b e]; T(m+2,:) = [a e d]; m = m + 2;
    end
end
for side = 1:2
    if side == 1, y = -L/2; ring0 = 0; else, y = L/2; ring0 = nl*nt; end
    n0 = size(P,1);
    P = [P; (R/2)*cos(th), y*ones(nt,1), (R/2)*sin(th); 0 y 0]; %#ok<AGROW>
    cn = n0 + nt + 1;
    for i = 1:nt
        io = ring0 + i; jo = ring0 + mod(i,nt) + 1;
        ii = n0 + i;    ji = n0 + mod(i,nt) + 1;
        T = [T; io jo ji; io ji ii; ii ji cn]; %#ok<AGROW>
    end
end
P = P + c;
end
