function P = qf_mass_props(write_json)
%QF_MASS_PROPS  Mass, centre of gravity and inertia tensor of the Quatrefoil r3 final build (calc).
%   P = qf_mass_props()        returns the numbers; qf_mass_props(true) also writes out/qf_mass_props.json
%
% Method (calc):
%   - The component list is r3_cg.py's items() with the CAD body masses of body_mass.json, exactly the list that gives
%     128.27 g and CG (0.65, 0.68, 11.42) mm (cad/concepts2/quatrefoil_r3/build). It is read by running r3_cg.py.
%   - Every bought part is a point mass at its r3_cg.py position.
%   - The six printed parts (frame shell, cap, tray, camera adapter, tail pin, XIAO retainer) are solids: the inertia of
%     each about its own centroid is integrated over its STL (signed tetrahedra, uniform density), scaled to its CAD
%     mass in body_mass.json, and moved to the aircraft CG by the parallel-axis rule. The STL centroid is checked
%     against the body_mass.json centre of mass.
%   - Axes: r3 layout (x forward, y left, z up from the frame's underside) and body FRD (x forward, y right, z down).
% Not included: the self-inertia of the bought parts (the two packs are the largest: listed as a sensitivity).
here = fileparts(fileparts(mfilename('fullpath')));
root = fileparts(fileparts(here));
b3 = fullfile(root, 'cad', 'concepts2', 'quatrefoil_r3');
bd = fullfile(b3, 'build');
py = sprintf(['import sys, json; sys.path.insert(0, %s); import r3_cg as c; ' ...
    'b = json.load(open(%s)); ' ...
    'k = {"frame": "shell", "cap": "cap", "tray": "tray", "adapter": "adapter", "pin": "tail_pin", "retainer": "xiao_retainer"}; ' ...
    'body = {a: (b["g"][v], *b["com"][v]) for a, v in k.items()}; ' ...
    'print(json.dumps([list(i) for i in c.items(body)]))'], pyq(bd), pyq(fullfile(bd, 'body_mass.json')));
[st, txt] = system(['cd ' shq(bd) ' && /usr/bin/python3 -I -c ' shq(py)]);
if st ~= 0, error('qf_mass_props: r3_cg.py failed: %s', txt); end
L = jsondecode(strtrim(txt));
name = cellfun(@(r) r{1}, L, 'UniformOutput', false);
v = cell2mat(cellfun(@(r) [r{2:5}], L, 'UniformOutput', false));
mg = v(:, 1); pos = v(:, 2:4);                       % g, mm (layout axes)
m = sum(mg);
cg = (mg' * pos) / m;

% printed parts as solids
stl = struct('frame', 'quatrefoil_r3_frame.stl', 'cap', 'quatrefoil_r3_cap.stl', 'tray', 'quatrefoil_r3_tray.stl', ...
    'adapter', 'quatrefoil_r3_camera_adapter.stl', 'pin', 'quatrefoil_r3_tail_pin.stl', ...
    'retainer', 'quatrefoil_r3_xiao_retainer.stl');
J = zeros(3);                                       % g mm^2 about the CG, layout axes
check = struct('part', {}, 'stl_centroid_mm', {}, 'cad_com_mm', {}, 'offset_mm', {}, 'J_self_g_mm2', {});
for k = 1:numel(name)
    d = pos(k, :) - cg;
    Jp = mg(k) * (dot(d, d) * eye(3) - d' * d);     % point mass about the CG
    if isfield(stl, name{k})
        [Jc, c, vol] = solid_inertia(fullfile(b3, stl.(name{k})));
        Js = Jc * mg(k) / vol;                       % uniform density scaled to the CAD mass
        J = J + Js + Jp;
        check(end + 1) = struct('part', name{k}, 'stl_centroid_mm', c, 'cad_com_mm', pos(k, :), ...
            'offset_mm', norm(c - pos(k, :)), 'J_self_g_mm2', diag(Js)'); %#ok<AGROW>
    else
        J = J + Jp;
    end
end
% the two packs as uniform boxes (sensitivity only): 9.45 wide (y), 65.0 long (x), 10.0 tall (z) mm, r3_layout.py PW,
% PACK_L, ZP1 - ZP0
ip = find(startsWith(name, 'pack'));
Jpack = zeros(3);
for k = ip'
    a = [65.0 9.45 10.0];
    Jpack = Jpack + mg(k) / 12 * diag([a(2)^2 + a(3)^2, a(1)^2 + a(3)^2, a(1)^2 + a(2)^2]);
end
T = diag([1 -1 -1]);                                % layout to FRD
P.mass_g = m;
P.cg_mm_layout = cg;
P.J_kgm2_layout = J * 1e-9;
P.J_kgm2_frd = T * J * T' * 1e-9;
P.Jpack_self_kgm2 = diag(Jpack)' * 1e-9;
P.parts = check;
P.method = ['r3_cg.py items with body_mass.json; bought parts point masses; printed parts integrated over their STL ' ...
    'at uniform density scaled to the CAD mass; parallel axis to the CG (calc)'];
if nargin && write_json
    od = fullfile(here, 'out');
    if ~isfolder(od), mkdir(od); end
    fid = fopen(fullfile(od, 'qf_mass_props.json'), 'w');
    fprintf(fid, '%s', jsonencode(P, 'PrettyPrint', true));
    fclose(fid);
end
end

function [Jc, c, vol] = solid_inertia(file)
% Volume, centroid and inertia tensor about the centroid of a closed triangulated solid (unit density), mm.
tr = stlread(file);
V = tr.Points; F = tr.ConnectivityList;
a = V(F(:, 1), :); b = V(F(:, 2), :); d = V(F(:, 3), :);
dv = dot(a, cross(b, d, 2), 2) / 6;                 % signed tetrahedra with the origin
vol = sum(dv);
s = sign(vol); vol = abs(vol); dv = dv * s;
c = sum(dv .* (a + b + d) / 4, 1) / vol;
% second moments of each tetrahedron (origin, a, b, d): integral of x_i x_j = dv/20 (sum_k p_ki p_kj + sum p_i sum p_j)
S = zeros(3);
for i = 1:3
    for j = 1:3
        S(i, j) = sum(dv / 20 .* (a(:, i) .* a(:, j) + b(:, i) .* b(:, j) + d(:, i) .* d(:, j) + ...
            (a(:, i) + b(:, i) + d(:, i)) .* (a(:, j) + b(:, j) + d(:, j))));
    end
end
So = S - vol * (c' * c);                            % about the centroid
Jc = trace(So) * eye(3) - So;
end

function s = pyq(p)
s = ['"' strrep(p, '"', '\"') '"'];
end

function s = shq(p)
s = ['''' strrep(p, '''', '''\''''') ''''];
end
