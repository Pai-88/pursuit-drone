function V = rf_fb_check()
%RF_FB_CHECK  Check of the board-edge junction feed used by rf_fb_mesh against the Antenna Toolbox's own mesher.
%   A 29.5 mm square sheet with a 31 mm strip of width 0.6 mm leaving its +y edge, all in one plane, fed across the
%   strip 1.25 mm from the sheet. Meshed (a) by this study's STL route with the same sheet and strip routines as
%   rf_fb_mesh, (b) by customAntennaGeometry at a 2.5 mm maximum edge (the mesh at which that mesher's feed is valid,
%   docs/record/notes/rf_toolbox.md section 5). A strip monopole fed on an interior sheet edge (three triangles on the
%   feed edge) is not a valid feed in this solver, so every feed in rf_fb_mesh sits on a two-triangle edge.

S = rf_fb_inputs(); f = S.f0;
Lb = S.board_l; w = 2*S.wire_d; H = S.wire_len; x0 = 0; yf = Lb/2 + 1.25;

% (a) this study's route
h = 2.5; ds = 1.25;
n = round(Lb/h) + 1; v = linspace(-Lb/2, Lb/2, n);
[X, Y] = meshgrid(v, v); pts = [X(:) Y(:)];
e = [x0 - w/2, Lb/2; x0 + w/2, Lb/2];
pts = pts(vecnorm(pts - e(1,:),2,2) > 0.55*h & vecnorm(pts - e(2,:),2,2) > 0.55*h, :);
n0 = size(pts,1); pts = [pts; e];
DT = delaunayTriangulation(pts, [n0+1 n0+2]); Tb = DT.ConnectivityList; Q = DT.Points;
ar = abs((Q(Tb(:,2),1)-Q(Tb(:,1),1)).*(Q(Tb(:,3),2)-Q(Tb(:,1),2)) - (Q(Tb(:,3),1)-Q(Tb(:,1),1)).*(Q(Tb(:,2),2)-Q(Tb(:,1),2)))/2;
Tb = Tb(ar > 1e-6, :);
Pb = [Q zeros(size(Q,1),1)];
ns = round(H/ds); ys = Lb/2 + linspace(0, H, ns+1).';
Ps = [(x0 - w/2)*ones(ns+1,1) ys zeros(ns+1,1); (x0 + w/2)*ones(ns+1,1) ys zeros(ns+1,1)];
Ts = zeros(2*ns,3);
for k = 1:ns
    Ts(2*k-1,:) = [k, ns+1+k, ns+2+k]; Ts(2*k,:) = [k, ns+2+k, k+1];
end
P = [Pb; Ps]; T = [Tb; Ts + size(Pb,1)];
[P, ~, ic] = uniquetol(P, 1e-6, 'ByRows', true, 'DataScale', 1); T = reshape(ic(T), [], 3);
fn = fullfile(S.modeldir, 'check_edgefeed.stl'); stlwrite(triangulation(T, P*1e-3), fn);
a1 = customAntennaStl('FileName', fn, 'Units', 'm', 'UseFileAsMesh', 1); createFeed(a1, [x0 yf 0]*1e-3, 1);
Z1 = impedance(a1, f); D1 = pattern(a1, f, 90, 0); D1z = pattern(a1, f, 0, 90);

% (b) the toolbox's mesher
m = 1e-3;
poly = [-Lb/2 -Lb/2 0; Lb/2 -Lb/2 0; Lb/2 Lb/2 0; x0+w/2 Lb/2 0; x0+w/2 Lb/2+H 0; x0-w/2 Lb/2+H 0; x0-w/2 Lb/2 0; -Lb/2 Lb/2 0]*m;
ca = customAntennaGeometry('Boundary', {poly}, 'Operation', 'P1', 'FeedLocation', [x0 yf 0]*m, 'FeedWidth', w*m);
mesh(ca, 'MaxEdgeLength', 2.5e-3);
Z2 = impedance(ca, f); D2 = pattern(ca, f, 90, 0); D2z = pattern(ca, f, 0, 90);
V = struct('Z_route', Z1, 'Z_toolbox', Z2, 'D_route', [D1 D1z], 'D_toolbox', [D2 D2z]);
fprintf('check edge feed: this route Z %.1f %+.1fj ohm, D(az 90) %.2f, D(zenith) %.2f dBi; toolbox mesher Z %.1f %+.1fj ohm, D %.2f, %.2f dBi\n', ...
    real(Z1), imag(Z1), D1, D1z, real(Z2), imag(Z2), D2, D2z);
save(fullfile(S.resdir, 'rf_fb_check.mat'), 'V');
end
