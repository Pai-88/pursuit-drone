function A = pt_inertia(S)
%PT_INERTIA  Why the two inertia figures disagree, and the inertia of each battery case.
%   Rebuilds the CAD inertia item by item from cad/frame_b/out/mass_table.json and the frame and canopy STEP properties
%   (the method of sim/dyn_toolbox/dt_mass_props.m), then groups the items and swaps the P30B for GNB 1050 mAh packs.
T = jsondecode(fileread(fullfile(S.root, 'cad', 'frame_b', 'out', 'mass_table.json')));
Pc = jsondecode(fileread(fullfile(S.root, 'cad', 'frame_b', 'params.json')));
C = jsondecode(fileread(fullfile(S.root, 'sim', 'dyn_toolbox', 'out', 'cad_massprops.json')));
base = items(T, Pc, C);
ref = dt_mass_props();

cases = struct('name', {}, 'tag', {}, 'L', {});
cases(1) = struct('name', 'P30B, 131.7 g', 'tag', 'calc, CAD', 'L', base);
isCell = ismember({base.group}, {'cell'});
noCell = base(~isCell);

pk = 21.0;                      % g, GNB 1050 mAh 1S (spec, hardware/carrier/SURVEY.md section 3, +/-5 %)
lead = 1.0;                     % g, A30 lead and plug per pack (est)
w = 18.5; len = 65; t = 9;      % mm, pack (spec); long side along y as the P30B and the concept saddles
z1 = 16.2 + t / 2;              % mm, first pack on the saddle (cad/concepts/build/lib_concepts.py, Z_PACK0)
z2 = z1 + t;
two = noCell;
two = addbox(two, 'GNB pack 1', pk, [0 3.5 z1], [w len t]);
two = addbox(two, 'GNB pack 2', pk, [0 3.5 z2], [w len t]);
two = addpt(two, 'pack leads', 2 * lead, [0 -36 12]);
one = noCell;
one = addbox(one, 'GNB pack 1', pk, [0 3.5 z1], [w len t]);
one = addpt(one, 'pack lead', lead, [0 -36 12]);
cases(2) = struct('name', 'Two GNB packs', 'tag', 'calc, est layout', 'L', two);
cases(3) = struct('name', 'One GNB pack', 'tag', 'calc, est layout', 'L', one);

for k = 1:numel(cases)
    [m, cg, I, g] = props(cases(k).L);
    A.case(k) = struct('name', cases(k).name, 'tag', cases(k).tag, 'm_g', m, 'cg_mm', cg, ...
        'Ixx', I(1, 1) * 1e-9, 'Iyy', I(2, 2) * 1e-9, 'Izz', I(3, 3) * 1e-9, 'groups', g);
end
% the 128 g order estimate: the CAD aircraft with the mass difference spread evenly (est)
c4 = A.case(1);
sc = 128 / c4.m_g;
c4.name = 'P30B, 128 g'; c4.tag = 'est, scaled'; c4.m_g = 128; c4.Ixx = c4.Ixx * sc; c4.Iyy = c4.Iyy * sc; c4.Izz = c4.Izz * sc;
A.case(4) = c4;
A.check = [ref.I_g_mm2(1, 1) ref.I_g_mm2(2, 2)] * 1e-9 - [A.case(1).Ixx A.case(1).Iyy];
A.simulink = [S.P.Jxx_simulink S.P.Jyy_simulink];

% what the 6.5e-5 and 5.5e-5 estimate counted: motors, props, cell and the boards, by its own comment
g = A.case(1).groups;
names = {g.name};
keep = ismember(names, {'motors and props', 'cell', 'flight stack'});
A.counted = [sum([g(keep).Ixx]) sum([g(keep).Iyy])];
A.left_out = [sum([g(~keep).Ixx]) sum([g(~keep).Iyy])];
end

function L = items(T, Pc, C)
mot = 40.305087;
ft = Pc.foot_r / sqrt(2);
crn = @(a, z) [a a z; -a a z; -a -a z; a -a z];
L = struct('name', {}, 'group', {}, 'g', {}, 'xyz', {}, 'I', {});
for k = 1:numel(T.items)
    it = T.items(k); n = lower(it.item); g = it.g; p = it.xyz_mm(:)';
    if startsWith(n, 'frame')
        L = put(L, it.item, 'frame and canopy', g, C.frame.centre_mm', g / C.frame.volume_mm3 * C.frame.inertia_mm5);
    elseif startsWith(n, 'canopy')
        L = put(L, it.item, 'frame and canopy', g, C.canopy.centre_mm', g / C.canopy.volume_mm3 * C.canopy.inertia_mm5);
    elseif startsWith(n, 'feet') || startsWith(n, 'foam soles')
        q = crn(ft, p(3));
        for i = 1:4, L = put(L, it.item, 'frame and canopy', g / 4, q(i, :), zeros(3)); end
    elseif startsWith(n, 'motors')
        q = crn(mot, p(3)); r = 6.75; h = 9.2; m = g / 4;
        Ic = diag([m * (3 * r^2 + h^2) / 12, m * (3 * r^2 + h^2) / 12, m * r^2 / 2]);
        for i = 1:4, L = put(L, it.item, 'motors and props', m, q(i, :), Ic); end
    elseif startsWith(n, 'motor screws')
        q = crn(mot, p(3));
        for i = 1:4, L = put(L, it.item, 'motors and props', g / 4, q(i, :), zeros(3)); end
    elseif startsWith(n, 'props')
        q = crn(mot, p(3)); m = g / 4; D = 50.8;
        Ic = diag([m * D^2 / 24, m * D^2 / 24, m * D^2 / 12]);
        for i = 1:4, L = put(L, it.item, 'motors and props', m, q(i, :), Ic); end
    elseif startsWith(n, 'cell, molicel')
        r = 9.3; h = 65.0;
        Ic = diag([g * (3 * r^2 + h^2) / 12, g * r^2 / 2, g * (3 * r^2 + h^2) / 12]);
        L = put(L, it.item, 'cell', g, p, Ic);
    elseif startsWith(n, 'nickel') || startsWith(n, 'far-end') || startsWith(n, 'positive cell') || ...
            startsWith(n, 'cell-side') || startsWith(n, '30 a blade')
        L = put(L, it.item, 'cell', g, p, zeros(3));   % leaves with the P30B
    elseif startsWith(n, 'flight board')
        a = 29.5;
        L = put(L, it.item, 'flight stack', g, p, g * diag([a^2, a^2, 2 * a^2]) / 12);
    elseif startsWith(n, 'maixcam lite')
        a = 42; b = 30; c = 12;
        L = put(L, it.item, 'vision (camera, MaixCAM, range)', g, p, g / 12 * diag([b^2 + c^2, a^2 + c^2, a^2 + b^2]));
    elseif startsWith(n, 'gc4653')
        a = 25;
        L = put(L, it.item, 'vision (camera, MaixCAM, range)', g, p, g * a^2 / 6 * eye(3));
    elseif contains(n, 'camera') || contains(n, 'maixcam') || contains(n, 'microsd') || contains(n, 'front') || contains(n, 'vl53')
        L = put(L, it.item, 'vision (camera, MaixCAM, range)', g, p, zeros(3));
    elseif contains(n, 'xiao') || contains(n, '3901') || contains(n, 'signal') || contains(n, 'board screws')
        L = put(L, it.item, 'flight stack', g, p, zeros(3));
    else
        L = put(L, it.item, 'wiring, strap and small parts', g, p, zeros(3));
    end
end
end

function L = put(L, name, group, g, xyz, I)
L(end + 1) = struct('name', name, 'group', group, 'g', g, 'xyz', xyz(:)', 'I', I);
end

function L = addbox(L, name, g, xyz, d)
Ic = g / 12 * diag([d(2)^2 + d(3)^2, d(1)^2 + d(3)^2, d(1)^2 + d(2)^2]);
L = put(L, name, 'cell', g, xyz, Ic);
end

function L = addpt(L, name, g, xyz)
L = put(L, name, 'cell', g, xyz, zeros(3));
end

function [m, c, I, G] = props(L)
m = sum([L.g]);
X = reshape([L.xyz], 3, [])';
c = sum(X .* [L.g]', 1) / m;
I = zeros(3);
each = zeros(numel(L), 2);
for k = 1:numel(L)
    d = L(k).xyz - c;
    Ik = L(k).I + L(k).g * (dot(d, d) * eye(3) - d' * d);
    I = I + Ik;
    each(k, :) = [Ik(1, 1) Ik(2, 2)] * 1e-9;
end
names = unique({L.group}, 'stable');
G = struct('name', {}, 'g', {}, 'Ixx', {}, 'Iyy', {});
for k = 1:numel(names)
    q = strcmp({L.group}, names{k});
    G(k) = struct('name', names{k}, 'g', sum([L(q).g]), 'Ixx', sum(each(q, 1)), 'Iyy', sum(each(q, 2)));
end
end
