function M = ht_build(p, mult)
%HT_BUILD  Thermal network of the whole aircraft: motors, pods, ESCs, board, VTX, companion,
%   camera, flow sensor, and the cell network of sim/thermal coupled in place of its board.
%   M = ht_build(p, mult)
%   p     from ht_params (possibly changed by ht_set)
%   mult  multiplicity of each motor group, e.g. 4 (all four alike) or [1 3] (one jammed)
%
%   Nodes per motor group (one copy, repeated mult times; links to shared nodes carry the
%   multiplicity on the shared side):
%     W winding copper, S stator steel, B base and bearing tube, R rotor (bell, magnets, shaft),
%     Ai air inside the bell, Pt PLA seat surface layer (0.4 mm under the base), Pb rest of the
%     PLA under the base, Pr pod annulus to r 8 mm with the arm roots, L motor leads, F the
%     ESC stage of that motor (three dual MOSFETs).
%   Shared nodes: PCB (flight board), VTX, BEC (5 V regulator), Xd (ESP32-S3 under its shield),
%     Xp (XIAO board), Cam (camera), Ck (PLA cradle cheeks), Fs (flow sensor); and the nodes
%     of th_network (cell, canopy strips, domes, bay air, saddles, frame plate), first in the list.
%   Boundary: room air and the floor, index N + 1, both at T_amb.
%
%   Link kinds: cd conduction (fixed G); rd radiation (K = sigma eps A, T^4); cv convection,
%   h evaluated in ht_rhs at the film temperature (forced and natural combined as a cube sum);
%   fl air flow (rho cp Vdot); fn fins (G set per segment); cn the cell network's own links.

SIG = 5.670374e-8;
addpath(fullfile(ht_root(), 'sim', 'thermal'));

% ------------------------------------------------------------- cell network (reused) --
pt = th_params('nominal');
pt.kR = p.kR; pt.h_out = p.h_out; pt.Vdot = p.Vdot_bay; pt.T_amb = p.T_amb_C;
pt.P_led = p.P_led;
gt = th_geometry(pt);
nt = th_network(pt, gt);
nc = nt.n;
M.th = struct('p', pt, 'g', gt, 'net', nt);

names = cell(nc, 1);
names{nt.ic} = 'cell';
for k = 1:nt.ns, names{nt.ik(k)} = sprintf('shell%d', k); end
names{nt.id} = 'domes'; names{nt.ia} = 'bayair'; names{nt.is} = 'saddle'; names{nt.iff} = 'plate';
C0 = nt.C(:); ck = zeros(nc, 1); ml = ones(nc, 1); grp = zeros(nc, 1);

% ------------------------------------------------------------------- node list --
gnames = {'W', 'S', 'B', 'R', 'Ai', 'Pt', 'Pb', 'Pr', 'L', 'F'};
ng = numel(mult);
gid = cell(ng, 1);
Apod = pi * (p.r_pod^2 - p.r_seat^2);                     % pod annulus beyond the seat
for g = 1:ng
    for k = 1:numel(gnames)
        names{end + 1, 1} = sprintf('%s%d', gnames{k}, g); %#ok<AGROW>
        gid{g}.(gnames{k}) = numel(names);
    end
    i = gid{g};
    Cg = zeros(numel(gnames), 1); kg = zeros(numel(gnames), 1);
    Cg(1) = p.m_cu * p.cp_cu + p.m_ins * p.cp_ins;                   kg(1) = 2;
    Cg(2) = p.m_fe * p.cp_fe;                                        kg(2) = 4;
    Cg(3) = p.m_base * p.cp_al;                                      kg(3) = 3;
    Cg(4) = p.m_bell * p.cp_al + p.m_mag * p.cp_mag + p.m_shaft * p.cp_st;   kg(4) = 3;
    Cg(5) = 1.18 * 1006 * p.V_air_int;                               kg(5) = 0;
    Cg(6) = p.rho_pla * p.A_seat * 0.4e-3 * 1250;                    kg(6) = 1;
    Cg(7) = p.rho_pla * p.A_seat * 1.2e-3 * 1250;                    kg(7) = 1;
    Cg(8) = p.rho_pla * (Apod * p.t_pod + 37e-9) * 1250;             kg(8) = 1;   % + arm roots
    Cg(9) = 3 * (p.lead_A * p.L_lead * 8960 * 385 + 11.6e-9 * 1150 * 1200);  kg(9) = 2;
    Cg(10) = p.C_fet;                                                kg(10) = 0;
    C0 = [C0; Cg]; ck = [ck; kg]; ml = [ml; mult(g) * ones(numel(gnames), 1)]; %#ok<AGROW>
    grp = [grp; g * ones(numel(gnames), 1)]; %#ok<AGROW>
    assert(i.F == numel(names));
end
shared = {'PCB', 'VTX', 'BEC', 'Xd', 'Xp', 'Cam', 'Ck', 'Fs'};
Cs = [p.C_pcb, p.C_vtx, p.C_bec, p.C_xd, p.C_xp, p.C_cam, p.C_ck, p.C_fs];
ks = [0 0 0 0 0 0 1 0];
for k = 1:numel(shared)
    names{end + 1, 1} = shared{k}; %#ok<AGROW>
    id.(shared{k}) = numel(names);
end
C0 = [C0; Cs(:)]; ck = [ck; ks(:)]; ml = [ml; ones(numel(shared), 1)]; grp = [grp; zeros(numel(shared), 1)];
N = numel(names);
room = N + 1;
id.cell = nt.ic; id.bayair = nt.ia; id.plate = nt.iff; id.saddle = nt.is; id.domes = nt.id;
id.shell = nt.ik; id.room = room;

% ----------------------------------------------------------------------- builders --
cd = zeros(0, 5);                       % i j G wi wj
rd = zeros(0, 5);                       % i j K wi wj
cv = struct('i', {}, 'j', {}, 'A', {}, 'ff', {}, 'Lf', {}, 'tagf', {}, 'L2', {}, 'tag2', {}, ...
            'nk', {}, 'Ln', {}, 'mf', {}, 'wi', {}, 'wj', {}, 'gnd', {});
fl = zeros(0, 5);                       % i j tag(1 = bell through-flow) wi wj  (Vdot set per segment)
fn = zeros(0, 6);                       % i j tag wi wj group  (G set per segment)
    function add_cd(i, j, G, wi, wj), cd(end + 1, :) = [i j G wi wj]; end
    function add_rd(i, j, eps_, A, wi, wj), rd(end + 1, :) = [i j SIG * eps_ * A wi wj]; end
    function add_cv(i, j, A, ff, Lf, tagf, L2, tag2, nk, Ln, mf, wi, wj, gnd)
        cv(end + 1) = struct('i', i, 'j', j, 'A', A, 'ff', ff, 'Lf', Lf, 'tagf', tagf, 'L2', L2, ...
            'tag2', tag2, 'nk', nk, 'Ln', Ln, 'mf', mf, 'wi', wi, 'wj', wj, 'gnd', gnd);
    end
% forced kinds: 0 none, 1 plate (u, L), 2 cylinder (u, D), 3 rotating bell (omega, D) combined
% with an axial plate flow (u2, L2), 4 fixed h (value per segment), 5 rotor-stator gap,
% 6 conduction across a still air gap to the floor (k / gap, ground only).
% velocity tags (set per segment in ht_rhs): 1 bell omega relative to the swirl, 2 bell axial
% flow, 3 pod edge flow, 4 pod wake, 5 motor leads, 6 core (board), 7 under the plate,
% 8 nose (camera), 9 bell inside h, 10 rotor omega (gap), 11 base flow.

for g = 1:ng
    i = gid{g}; m = mult(g);
    % ---- motor inside
    add_cd(i.W, i.S, p.G_ws, 1, 1);
    add_cd(i.S, i.B, p.G_sb, 1, 1);
    add_cd(i.R, i.B, p.G_brg, 1, 1);
    add_cd(i.R, room, p.G_prop, 1, m);
    add_cv(i.S, i.R, p.A_gap, 5, p.delta_gap, 10, p.r_gap, 0, 0, 0, 1, 1, 1, 0);
    add_cv(i.W, i.Ai, p.A_end, 4, 0, 9, 0, 0, 0, 0, 1, 1, 1, 0);
    add_cv(i.S, i.Ai, p.A_sint, 4, 0, 9, 0, 0, 0, 0, 1, 1, 1, 0);
    add_cv(i.R, i.Ai, p.A_bin, 4, 0, 9, 0, 0, 0, 0, 1, 1, 1, 0);
    fl(end + 1, :) = [i.Ai room 1 1 m]; %#ok<AGROW>
    % ---- motor outside
    add_cv(i.R, room, p.A_bout, 3, p.D_bell, 1, p.L_bell, 2, 1, p.D_bell, p.k_bell, 1, m, 0);
    add_rd(i.R, room, p.eps_bell, p.A_bout, 1, m);
    add_cv(i.B, room, p.A_base_exp, 1, 3e-3, 11, 0, 0, 1, 3e-3, 1, 1, m, 0);
    add_rd(i.B, room, p.eps_bell, p.A_base_exp, 1, m);
    % ---- mount: base to PLA, PLA layers, pod annulus, arms
    add_cd(i.B, i.Pt, p.h_c * p.A_seat, 1, 1);
    add_cd(i.B, i.Pb, p.G_screw, 1, 1);
    add_cd(i.Pt, i.Pb, p.k_pla * p.A_seat / 0.8e-3, 1, 1);
    rm = (p.r_seat + p.r_pod) / 2;
    add_cd(i.Pt, i.Pr, p.k_rad * 2 * pi * p.k_pla * 0.4e-3 / log(rm / p.r_seat), 1, 1);
    add_cd(i.Pb, i.Pr, p.k_rad * 2 * pi * p.k_pla * 1.2e-3 / log(rm / p.r_seat), 1, 1);
    A_pb = p.A_seat;                                       % pod underside below the seat
    add_cv(i.Pb, room, A_pb, 1, 2 * p.r_seat, 4, 0, 0, 3, 2 * p.r_seat, p.k_jet, 1, m, 0);
    add_rd(i.Pb, room, p.eps_pla, A_pb, 1, m);
    A_top = Apod + pi * 2 * p.r_pod * p.t_pod;             % annulus top and rim edge
    add_cv(i.Pr, room, A_top, 1, p.r_pod - p.r_seat, 3, 0, 0, 2, p.r_pod - p.r_seat, p.k_jet, 1, m, 0);
    add_cv(i.Pr, room, Apod, 1, p.r_pod - p.r_seat, 4, 0, 0, 3, p.r_pod - p.r_seat, p.k_jet, 1, m, 0);
    add_rd(i.Pr, room, p.eps_pla, A_top + Apod, 1, m);
    fn(end + 1, :) = [i.Pr room 1 1 m g]; %#ok<AGROW>   % keel and three spokes as fins
    % ---- leads: Joule heat, copper conduction to the winding and to the board socket
    Gcu = 3 * 390 * p.lead_A / (p.L_lead / 2);
    add_cd(i.W, i.L, Gcu, 1, 1);
    add_cd(i.L, id.PCB, Gcu, 1, m);
    Alead = 3 * pi * p.lead_D * p.L_lead;
    add_cv(i.L, room, Alead, 2, p.lead_D, 5, 0, 0, 4, p.lead_D, 1, 1, m, 0);
    add_rd(i.L, room, 0.9, Alead, 1, m);
    % ---- ESC stage to the board
    add_cd(i.F, id.PCB, 1 / p.Rth_jb, 1, m);
end

% ---- board
add_cv(id.PCB, room, p.A_brd_open, 1, p.board_w, 6, 0, 0, 2, 6e-3, p.h_brd, 1, 1, 0);
add_rd(id.PCB, room, p.eps_pcb, p.A_brd_open, 1, 1);
add_cd(id.PCB, id.plate, p.G_so, 1, 1);
fn(end + 1, :) = [id.PCB room 2 1 1 0];                     % battery pigtail pair as fins
add_cd(id.VTX, id.PCB, 1 / p.Rth_vtx, 1, 1);
add_cv(id.VTX, room, p.A_vtx_open, 1, 8e-3, 6, 0, 0, 2, 4e-3, p.h_brd, 1, 1, 0);
add_rd(id.VTX, room, 0.9, p.A_vtx_open, 1, 1);
add_cd(id.BEC, id.PCB, 1 / p.Rth_bec, 1, 1);
% ---- companion
add_cd(id.Xd, id.Xp, 1 / p.Rth_xd, 1, 1);
add_cd(id.Xp, id.plate, p.G_xm, 1, 1);
add_cv(id.Xd, room, p.A_xd, 1, 11e-3, 7, 0, 0, 3, 3e-3, p.h_under, 1, 1, 0);
add_cv(id.Xd, room, p.A_xd, 6, p.gap_xiao, 0, 0, 0, 0, 0, 1, 1, 1, 1);
add_rd(id.Xd, room, 0.9, p.A_xd, 1, 1);
A_xbot = 21e-3 * 17.8e-3 - p.A_xd;
add_cv(id.Xp, room, p.A_xp, 1, 21e-3, 7, 0, 0, 1, 3.5e-3, p.h_under, 1, 1, 0);
add_cv(id.Xp, room, A_xbot, 6, p.gap_xiao, 0, 0, 0, 0, 0, 1, 1, 1, 1);
add_rd(id.Xp, room, 0.9, p.A_xp, 1, 1);
% ---- camera and cradle
add_cv(id.Cam, room, p.A_cam, 2, 14e-3, 8, 0, 0, 1, 14e-3, p.h_under, 1, 1, 0);
add_rd(id.Cam, room, 0.9, p.A_cam, 1, 1);
add_cd(id.Cam, id.Ck, p.G_cam_cradle, 1, 1);
add_cv(id.Ck, room, p.A_ck, 1, 10e-3, 8, 0, 0, 1, 10e-3, p.h_under, 1, 1, 0);
add_rd(id.Ck, room, p.eps_pla, p.A_ck, 1, 1);
add_cd(id.Ck, id.plate, p.k_pla * 12e-6 / 15e-3, 1, 1);
% ---- flow sensor
add_cd(id.Fs, id.plate, p.G_fs_mount, 1, 1);
add_cv(id.Fs, room, p.A_fs, 1, 36e-3, 7, 0, 0, 3, 6e-3, p.h_under, 1, 1, 0);
add_cv(id.Fs, room, 468e-6, 6, p.gap_flow, 0, 0, 0, 0, 0, 1, 1, 1, 1);
add_rd(id.Fs, room, 0.9, p.A_fs, 1, 1);

% ------------------------------------------- the cell network's links, board remapped --
for md = 1:2
    L = nt.link(md);
    i = L.i; j = L.j; G = L.G; K = L.K;
    i(i == nt.iamb) = room; j(j == nt.iamb) = room;
    toB = (i == nt.ibrd & j == nt.ia) | (j == nt.ibrd & i == nt.ia);
    G(toB) = G(toB) * p.f_cov;                     % board top outside the cell is in cv above
    % th_geometry sizes the board at the 30 mm placeholder outline (params.json aio_outline);
    % BetaFPV lists 25.5 mm: face links scale with the area, the cell-to-board strip with the width
    sA = (p.board_w / (gt.A_brd^0.5))^2;
    onB = i == nt.ibrd | j == nt.ibrd; toC = (i == nt.ic & j == nt.ibrd) | (j == nt.ic & i == nt.ibrd);
    G(onB & ~toC) = G(onB & ~toC) * sA; K(onB & ~toC) = K(onB & ~toC) * sA;
    G(toC) = G(toC) * sqrt(sA); K(toC) = K(toC) * sqrt(sA);
    i(i == nt.ibrd) = id.PCB; j(j == nt.ibrd) = id.PCB;
    cn(md).i = i; cn(md).j = j; cn(md).G = G; cn(md).K = K; %#ok<AGROW>
end

% ----------------------------------------------------------------------- pack --
M.names = names; M.N = N; M.room = room; M.C0 = C0; M.ck = ck; M.mult = ml; M.grp = grp;
M.gid = gid; M.id = id; M.mult_g = mult; M.ng = ng;
M.cd = cd; M.rd = rd; M.fl = fl; M.fn = fn; M.cn = cn;
M.cv = cv;
f = @(nm) [cv.(nm)]';
M.cvA = f('A'); M.cvi = f('i'); M.cvj = f('j'); M.cvff = f('ff'); M.cvLf = f('Lf');
M.cvtagf = f('tagf'); M.cvL2 = f('L2'); M.cvtag2 = f('tag2'); M.cvnk = f('nk'); M.cvLn = f('Ln');
M.cvmf = f('mf'); M.cvwi = f('wi'); M.cvwj = f('wj'); M.cvgnd = f('gnd');
% the group each convective link belongs to (0 shared), for the per-group velocities
cg = zeros(numel(cv), 1);
for k = 1:numel(cv), if M.cvi(k) <= N, cg(k) = grp(M.cvi(k)); end, end
M.cvg = cg;
M.Apod = Apod;
M.fnpig = find(fn(:, 3) == 2);
% cell open-circuit voltage and effective resistance against charge drawn (P30B data sheet curves)
Qg = (0:20:2700)';
[Rg, ~, Vg] = arrayfun(@(q) p30b_polarisation(q, 7), Qg);
M.bat.Q = Qg; M.bat.R = Rg; M.bat.Voc = Vg;
end
