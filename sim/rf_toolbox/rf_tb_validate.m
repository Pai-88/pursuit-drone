function V = rf_tb_validate()
%RF_TB_VALIDATE  Checks of the mesh and solver path before the study numbers are used.
%   1. A half-wave strip dipole meshed by this study's route against the Antenna Toolbox catalog dipole.
%   2. Mesh convergence of the study case: the edge length halved (four times the triangles).
%   3. The same antenna (a straight wire off the board edge) meshed by the toolbox's own mesher (customAntennaGeometry).

S = rf_tb_inputs();
f = S.f0; lam = physconst('LightSpeed')/f;

% 1 ------------------------------------------------------------------------------------------
L = 0.47*lam; w = 1.0e-3;
ref = dipole('Length', L, 'Width', w);
Zr = impedance(ref, f); Dr = pattern(ref, f, 0, 0);
n = 24; zz = linspace(-L/2, L/2, n+1).';
P = [-w/2*ones(n+1,1), zeros(n+1,1), zz; w/2*ones(n+1,1), zeros(n+1,1), zz];
T = zeros(2*n,3);
for k = 1:n
    T(2*k-1,:) = [k, n+1+k, n+2+k]; T(2*k,:) = [k, n+2+k, k+1];
end
fn = fullfile(S.modeldir, 'check_dipole.stl'); stlwrite(triangulation(T, P), fn);
a1 = customAntennaStl('FileName', fn, 'Units', 'm', 'UseFileAsMesh', 1); createFeed(a1, [0 0 0], 1);
Z1 = impedance(a1, f); D1 = pattern(a1, f, 0, 0);
V.dipole = struct('Z_catalog', Zr, 'Z_mesh', Z1, 'D_catalog', Dr, 'D_mesh', D1);
fprintf('check 1, dipole: catalog Z = %.1f %+.1fj, D = %.2f dBi; this mesh Z = %.1f %+.1fj, D = %.2f dBi\n', ...
    real(Zr), imag(Zr), Dr, real(Z1), imag(Z1), D1);

% 2 ------------------------------------------------------------------------------------------
az = [0 90 -90 180];
for r = 1:2
    M = rf_tb_mesh(S, 'route', 1, r, sprintf('check_route_r%d', r));
    a = rf_tb_load(M);
    t0 = tic; Z = impedance(a, f); g = zeros(1,4); gv = g;
    for o = 1:4
        g(o) = pattern(a, f, az(o), 0); gv(o) = pattern(a, f, az(o), 0, 'Polarization', 'V');
    end
    V.conv(r) = struct('refine', r, 'ntri', size(M.T,1), 'Z', Z, 'G', g, 'Gv', gv, 't', toc(t0));
    fprintf('check 2, refine %d: %5d tris  Z = %.1f %+.1fj  G nose %.2f, +y %.2f, -y %.2f, tail %.2f dBi; V %.2f %.2f %.2f %.2f (%.0f s)\n', ...
        r, size(M.T,1), real(Z), imag(Z), g, gv, V.conv(r).t);
end

% 3 ------------------------------------------------------------------------------------------
Lb = S.board_l*1e-3; ww = 2*S.wire_d*1e-3; H = S.wire_len*1e-3; x0 = S.pad_x*1e-3;
poly = [-Lb/2 -Lb/2 0; x0-ww/2 -Lb/2 0; x0-ww/2 -Lb/2-H 0; x0+ww/2 -Lb/2-H 0; x0+ww/2 -Lb/2 0; ...
        Lb/2 -Lb/2 0; Lb/2 Lb/2 0; -Lb/2 Lb/2 0];
% the feed sits 1.25 mm up the strip in both meshes. On every mesh finer than 2.5 mm this mesher's feed returned Z near
% 0 + 2 to 4j, with the board edge or 1.25 mm up the strip alike, while its pattern stayed within 0.1 dB: only the
% 2.5 mm mesh's impedance is a valid comparison
yf = -Lb/2 - 1.25e-3;
ca = customAntennaGeometry('Boundary', {poly}, 'Operation', 'P1', 'FeedLocation', [x0, yf, 0], 'FeedWidth', ww);
me = [2.5 2.0 1.5 1.25]*1e-3;
for i = 1:numel(me)
    m = mesh(ca, 'MaxEdgeLength', me(i));
    Zs = impedance(ca, f); ds = pattern(ca, f, 0, 0);
    V.native(i) = struct('max_edge_mm', me(i)*1e3, 'ntri', size(m.Triangles,2), 'Z', Zs, 'D', ds);
    fprintf('check 3, toolbox mesher, max edge %.2f mm, %d tris: Z = %.1f %+.1fj, D(az 0, el 0) = %.2f dBi\n', ...
        me(i)*1e3, size(m.Triangles,2), real(Zs), imag(Zs), ds);
end
% the same straight wire through this study's mesh
S2 = S; S2.board_z = 0;
S2.route = [S.pad_x, -S.board_l/2, 0; S.pad_x, -S.board_l/2 - S.wire_len, 0];
M = rf_tb_mesh(S2, 'route', 0, 2, 'check_straight');
M.feed = [S.pad_x, yf*1e3, 0];
a3 = rf_tb_load(M); Z3 = impedance(a3, f); d3 = pattern(a3, f, 0, 0);
V.native_mesh = struct('Z', Z3, 'D', d3);
fprintf('check 3, this mesh:    Z = %.1f %+.1fj, D(az 0, el 0) = %.2f dBi\n', real(Z3), imag(Z3), d3);

save(fullfile(S.resdir, 'rf_tb_validate.mat'), 'V');
end
