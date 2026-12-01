function M = dt_read_modes(force)
%DT_READ_MODES  Frame modes and mode shapes from the CalculiX modal results of sim/fe and sim/fe_extra.
%   M = dt_read_modes() reads the eigenfrequencies (.dat) and the displacement fields (.frd) of three solved
%   models, without solving anything, and stores out/fe_modes.mat. For each mode it fits a rigid motion to the
%   four motor seats, the cell saddles and the flight-board standoffs.
%
%   Cases:  free   sim/fe_extra/work/M_free       whole 110.2 g aircraft, cell bonded, 150 modes to 4.7 kHz
%           bond   sim/fe/work/main_modal_mass    cell, motors, board; cell bonded
%           slip   sim/fe/work/main_modal_mass_slip   same, cell free to turn on the saddles
here = fileparts(mfilename('fullpath'));
store = fullfile(here, 'out', 'fe_modes.mat');
if nargin < 1, force = false; end
if ~force && isfile(store), S = load(store); M = S.M; return; end
root = fileparts(fileparts(here));
cases = {'free', fullfile(root, 'sim', 'fe_extra', 'work', 'M_free'), 110.2; ...
         'bond', fullfile(root, 'sim', 'fe', 'work', 'main_modal_mass'), NaN; ...
         'slip', fullfile(root, 'sim', 'fe', 'work', 'main_modal_mass_slip'), NaN};
M = struct();
for c = 1:size(cases, 1)
    M.(cases{c, 1}) = read_case(cases{c, 2}, here);
    fprintf('%s: %d modes, first elastic %.1f Hz\n', cases{c, 1}, numel(M.(cases{c, 1}).f_hz), M.(cases{c, 1}).f_hz(7));
end
save(store, 'M');
end

function R = read_case(base, here)
f = read_eigen([base '.dat']);
sets = read_sets([base '.inp']);
mesh = fullfile(fileparts(base), 'frame_main_mesh.inp');
ids = unique([sets.seat{:} sets.cell(:)' sets.board(:)']);
xyz = read_nodes(mesh, ids);
nfile = [tempname '.txt']; ofile = [tempname '.txt'];
writematrix(ids(:), nfile);
cmd = sprintf('LC_ALL=C awk -v nodes="%s" -f "%s" "%s.frd" > "%s"', nfile, fullfile(here, 'frd_pick.awk'), base, ofile);
[st, msg] = system(cmd);
assert(st == 0, 'frd read failed: %s', msg);
A = readmatrix(ofile, 'FileType', 'text', 'Delimiter', ' ', 'ConsecutiveDelimitersRule', 'join');
delete(nfile); delete(ofile);
nm = max(A(:, 1));
assert(nm == numel(f), 'modes in frd (%d) and dat (%d) differ', nm, numel(f));
[~, loc] = ismember(A(:, 2), ids);
U = zeros(numel(ids), 3, nm);
for k = 1:3
    U(sub2ind(size(U), loc, k * ones(size(loc)), A(:, 1))) = A(:, 2 + k);
end
R.f_hz = f(:);
R.seat = zeros(4, 6, nm);
for i = 1:4
    R.seat(i, :, :) = fit_rigid(sets.seat{i}, ids, xyz, U, mean(xyz(ismember(ids, sets.seat{i}), :), 1));
end
R.seat_xyz = cell2mat(cellfun(@(s) mean(xyz(ismember(ids, s), :), 1), sets.seat(:), 'UniformOutput', false));
R.cell = squeeze(fit_rigid(sets.cell, ids, xyz, U, mean(xyz(ismember(ids, sets.cell), :), 1)));
R.board_xyz = mean(xyz(ismember(ids, sets.board), :), 1);
R.board = squeeze(fit_rigid(sets.board, ids, xyz, U, R.board_xyz));
R.n_board_nodes = numel(sets.board);
end

function q = fit_rigid(set, ids, xyz, U, c)
% Least-squares rigid motion [tx ty tz rx ry rz] of a node set about point c, per mode.
idx = ismember(ids, set);
r = xyz(idx, :) - c;
n = size(r, 1);
G = zeros(3 * n, 6);
G(1:3:end, 1) = 1; G(2:3:end, 2) = 1; G(3:3:end, 3) = 1;
G(1:3:end, 5) = r(:, 3);  G(1:3:end, 6) = -r(:, 2);
G(2:3:end, 4) = -r(:, 3); G(2:3:end, 6) = r(:, 1);
G(3:3:end, 4) = r(:, 2);  G(3:3:end, 5) = -r(:, 1);
nm = size(U, 3);
q = zeros(1, 6, nm);
for m = 1:nm
    u = U(idx, :, m).';
    q(1, :, m) = (G \ u(:)).';
end
end

function f = read_eigen(file)
txt = fileread(file);
i0 = strfind(txt, 'E I G E N V A L U E');
i1 = strfind(txt, 'P A R T I C I P A T I O N');
block = splitlines(txt(i0(1):i1(1) - 1));
f = [];
for k = 1:numel(block)
    v = sscanf(block{k}, '%f');
    if numel(v) == 5, f(v(1)) = v(4); end %#ok<AGROW>
end
end

function S = read_sets(file)
fid = fopen(file); c = onCleanup(@() fclose(fid));
S.seat = cell(1, 4); S.cell = []; board = zeros(0, 2);
cur = ''; lastnode = []; inmass = false;
while true
    l = fgetl(fid);
    if ~ischar(l), break; end
    if startsWith(l, '*')
        u = upper(strrep(l, ' ', ''));
        inmass = false; cur = '';
        if startsWith(u, '*NSET,NSET=SEAT'), cur = sprintf('seat%c', u(end));
        elseif startsWith(u, '*NSET,NSET=CELL'), cur = 'cell';
        elseif startsWith(u, '*ELEMENT,TYPE=MASS'), cur = 'massel';
        elseif startsWith(u, '*MASS,'), inmass = true;
        end
        continue
    end
    if inmass
        board(end + 1, :) = [lastnode sscanf(l, '%f')]; %#ok<AGROW>
        inmass = false;
    elseif strcmp(cur, 'massel')
        v = sscanf(strrep(l, ',', ' '), '%d');
        lastnode = v(2);
    elseif startsWith(cur, 'seat')
        i = str2double(cur(5));
        S.seat{i} = [S.seat{i} sscanf(strrep(l, ',', ' '), '%d')'];
    elseif strcmp(cur, 'cell')
        S.cell = [S.cell sscanf(strrep(l, ',', ' '), '%d')'];
    end
end
% the board is the largest group of equal smeared masses lying on the standoff tops (z about 4 to 7 mm)
meta = [erase(file, '.inp') '_meta.json'];
S.board = pick_board(board, meta, file);
end

function b = pick_board(mass, meta, file)
% The standoff nodes carry the board mass, smeared equally: 3.76 g in sim/fe, 5.93 g in sim/fe_extra.
if contains(file, 'M_free'), target = 5.93e-6; else, target = 3.76e-6; end
[vals, ~, g] = uniquetol(mass(:, 2), 1e-6);
tot = accumarray(g, mass(:, 2));
[err, k] = min(abs(tot - target));
assert(err < 0.02e-6, 'board mass group not found in %s (closest %.3f g)', meta, tot(k) * 1e6);
b = unique(mass(g == k, 1))';
fprintf('  board nodes: %d at %.3e t each\n', numel(b), vals(k));
end

function xyz = read_nodes(mesh, ids)
fid = fopen(mesh); c = onCleanup(@() fclose(fid));
while true
    l = fgetl(fid);
    assert(ischar(l), 'no *NODE block in %s', mesh);
    if startsWith(upper(strtrim(l)), '*NODE'), break; end
end
D = textscan(fid, '%f,%f,%f,%f', 'CollectOutput', true);
D = D{1};
[tf, loc] = ismember(ids, D(:, 1));
assert(all(tf), 'nodes missing from mesh');
xyz = D(loc, 2:4);
end
