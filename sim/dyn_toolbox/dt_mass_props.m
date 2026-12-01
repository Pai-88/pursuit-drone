function A = dt_mass_props()
%DT_MASS_PROPS  Mass, centre of gravity and inertia of the as-ordered aircraft.
%   Reads cad/frame_b/out/mass_table.json (every part with its position) and the CAD mass properties of the frame
%   and canopy (out/cad_massprops.json, from their STEP files in FreeCAD). Parts listed once for four corners are
%   placed at their corners. Frame axes: x forward, y left, z up from the bed face, mm.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
T = jsondecode(fileread(fullfile(root, 'cad', 'frame_b', 'out', 'mass_table.json')));
P = jsondecode(fileread(fullfile(root, 'cad', 'frame_b', 'params.json')));
C = jsondecode(fileread(fullfile(here, 'out', 'cad_massprops.json')));
rho = 1.24e-3;                       % g/mm3, PLA (spec, Bambu PLA Basic TDS)
mot = 40.305087;                     % mm, motor axes (spec, sim/fe deck)
ft = P.foot_r / sqrt(2);             % mm, foot axes
corners = @(a, z) [a a z; -a a z; -a -a z; a -a z];
L = struct('name', {}, 'g', {}, 'xyz', {}, 'I', {});
    function add(name, g, xyz, Iself)
        if nargin < 4, Iself = zeros(3); end
        L(end + 1) = struct('name', name, 'g', g, 'xyz', xyz(:)', 'I', Iself);
    end
for k = 1:numel(T.items)
    it = T.items(k); n = lower(it.item); g = it.g; p = it.xyz_mm(:)';
    if startsWith(n, 'frame')
        add(it.item, g, C.frame.centre_mm', g / (C.frame.volume_mm3) * C.frame.inertia_mm5);
    elseif startsWith(n, 'canopy')
        add(it.item, g, C.canopy.centre_mm', g / (C.canopy.volume_mm3) * C.canopy.inertia_mm5);
    elseif startsWith(n, 'feet') || startsWith(n, 'foam soles')
        q = corners(ft, p(3));
        for i = 1:4, add(it.item, g / 4, q(i, :)); end
    elseif startsWith(n, 'motors')
        q = corners(mot, p(3));
        r = 6.75; h = 9.2; m = g / 4;
        Ic = diag([m * (3 * r^2 + h^2) / 12, m * (3 * r^2 + h^2) / 12, m * r^2 / 2]);
        for i = 1:4, add(it.item, m, q(i, :), Ic); end
    elseif startsWith(n, 'motor screws')
        q = corners(mot, p(3));
        for i = 1:4, add(it.item, g / 4, q(i, :)); end
    elseif startsWith(n, 'props')
        q = corners(mot, p(3));
        m = g / 4; D = 50.8;                 % a two-blade prop, averaged over a turn
        Ic = diag([m * D^2 / 24, m * D^2 / 24, m * D^2 / 12]);
        for i = 1:4, add(it.item, m, q(i, :), Ic); end
    elseif startsWith(n, 'cell, molicel')
        r = 9.3; h = 65.0;                   % 18650 along y (spec)
        Ic = diag([g * (3 * r^2 + h^2) / 12, g * r^2 / 2, g * (3 * r^2 + h^2) / 12]);
        add(it.item, g, p, Ic);
    elseif startsWith(n, 'flight board')
        a = 29.5; Ic = g * diag([a^2, a^2, 2 * a^2]) / 12;
        add(it.item, g, p, Ic);
    elseif startsWith(n, 'maixcam lite')
        a = 42; b = 30; c = 12;              % board with its heat spreader (est)
        Ic = g / 12 * diag([b^2 + c^2, a^2 + c^2, a^2 + b^2]);
        add(it.item, g, p, Ic);
    elseif startsWith(n, 'gc4653')
        a = 25; Ic = g * a^2 / 6 * eye(3);   % camera block (est)
        add(it.item, g, p, Ic);
    else
        add(it.item, g, p);
    end
end
m = sum([L.g]);
c = sum(reshape([L.xyz], 3, [])' .* [L.g]', 1) / m;
I = zeros(3);
for k = 1:numel(L)
    d = L(k).xyz - c;
    I = I + L(k).I + L(k).g * (dot(d, d) * eye(3) - d' * d);
end
A.mass_g = m;
A.cg_mm = c;
A.I_g_mm2 = I;
A.table_total_g = T.('total_g_est_');
A.table_cg_mm = T.cg_mm(:)';
A.foot_xy_mm = corners(ft, 0);
A.foot_xy_mm = A.foot_xy_mm(:, 1:2);
A.foot_h_mm = P.foot_h;
A.motor_xy_mm = corners(mot, 0); A.motor_xy_mm = A.motor_xy_mm(:, 1:2);
A.rho_pla = rho;
end
