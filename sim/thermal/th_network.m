function net = th_network(p, g)
%TH_NETWORK  Nodes, heat capacities and links of the lumped thermal network.
%   net = th_network(p, g)   p from th_params, g from th_geometry.
%
%   Nodes (states, K):
%     1            cell (one lump; reported as the can surface temperature)
%     2 to ns+1    canopy shell strips, skirt to ridge (both sides lumped)
%     ns+2         canopy ends: the two domes and the wall beyond the cell ends
%     ns+3         air under the canopy (bay air between cell, board and plate)
%     ns+4         saddle contact zone (top 5 mm of both PLA saddle walls)
%     ns+5         frame core plate
%   Boundaries (prescribed): n+1 room air and surroundings, n+2 flight board.
%
%   A link carries q = G (Ti - Tj) + K (Ti^4 - Tj^4) from node i to node j.
%   net.link(1) is used with the rotors running, net.link(2) with them stopped.

SIG = 5.670374e-8;
ns = g.ns;
ic = 1; ik = 1 + (1:ns); id = ns + 2; ia = ns + 3; is = ns + 4; iff = ns + 5;
n = ns + 5; iamb = n + 1; ibrd = n + 2;
eeff = 1 / (2 / p.eps - 1);                    % two grey surfaces facing each other

% ------------------------------------------------------------ heat capacities --
C = zeros(n, 1);
C(ic)  = p.m_cell * p.cp_cell;
C(ik)  = g.m_canopy * p.cp_pla * (2 * g.w * g.Lc) / g.A_shell;
C(id)  = g.m_canopy * p.cp_pla * g.A_d / g.A_shell;
C(ia)  = p.rho_air * p.cp_air * g.V_air;
C(is)  = g.m_saddle * p.cp_pla;
C(iff) = g.m_frame * p.cp_pla;

% saddle contact: wrap, Kapton, pad and a dry contact in series
G_cs = p.contact_frac * g.A_saddle / (sum(p.pad_t ./ p.pad_k) + 1 / p.h_contact);
G_sf = 2 * p.k_pla * g.sad_Ax / g.sad_L;       % both walls down to the plate

modes = struct('h_o', {p.h_out, p.h_rest}, 'h_b', {p.h_bay, p.h_bay_rest}, ...
               'Vdot', {p.Vdot, p.Vdot_rest});
for m = 1:2
    h_o = modes(m).h_o; h_b = modes(m).h_b;
    L = zeros(0, 4);                           %#ok<*AGROW> rows: i, j, G, K
    if p.canopy_on
        % cell to each strip across its air gap (still air, conduction) and by radiation
        L = [L; ic * ones(ns, 1), ik', p.k_air * g.Scond, SIG * eeff * g.Arad];
        % strip to the room: convection and radiation from the outer face
        L = [L; ik', repmat(iamb, ns, 1), h_o * g.A, SIG * p.eps * g.A];
        % strip to strip along the wall
        L = [L; ik(1:end-1)', ik(2:end)', p.k_pla * g.tw * g.Llat ./ g.dcc, zeros(ns - 1, 1)];
        % cell flank seen through the open strap notches
        L = [L; ic, iamb, p.f_notch * h_o * g.A_notch, SIG * p.eps * p.f_notch * g.A_notch];
        % cell end faces to the domes, domes to the room and to the bay air
        L = [L; ic, id, p.k_air * g.A_end / g.g_end, SIG * eeff * g.A_end];
        L = [L; id, iamb, h_o * g.A_d, SIG * p.eps * g.A_d];
        L = [L; id, ia, h_b * g.A_d, 0];
    else
        % no canopy: the cell sides and ends face the room directly; the shell
        % nodes are parked on the room temperature
        L = [L; ic, iamb, h_o * g.A_c_open, SIG * p.eps * g.A_c_open];
        L = [L; ik', repmat(iamb, ns, 1), h_o * g.A, zeros(ns, 1)];
        L = [L; id, iamb, h_o * g.A_d, 0];
    end
    % air under the canopy
    L = [L; ic, ia, h_b * g.A_cbot, 0];
    L = [L; ia, iamb, p.rho_air * p.cp_air * modes(m).Vdot, 0];
    L = [L; ia, iff, h_b * g.A_f_top, 0];
    L = [L; ibrd, ia, h_b * g.A_brd, 0];
    % cell underside to the board and to the plate (still-air gap and radiation)
    L = [L; ic, ibrd, p.k_air * g.A_cb / g.g_cb, SIG * eeff * g.A_cb];
    L = [L; ic, iff,  p.k_air * g.A_cf / g.g_cf, SIG * eeff * g.A_cf];
    % saddles: contact patch, fin to the bay air, conduction to the plate
    hs = h_b + 5;                              % convection plus linearised radiation
    mfin = sqrt(hs * g.sad_P / (p.k_pla * g.sad_Ax));
    G_sa = 2 * sqrt(hs * g.sad_P * p.k_pla * g.sad_Ax) * tanh(mfin * g.sad_L);
    L = [L; ic, is, G_cs, 0; is, ia, G_sa, 0; is, iff, G_sf, 0];
    % frame plate to the room; board to the plate across the standoff gap
    L = [L; iff, iamb, h_o * g.A_f_ext, SIG * p.eps * g.A_f_ext];
    L = [L; ibrd, iff, p.k_air * g.A_brd / g.g_bf, SIG * eeff * g.A_brd];
    link(m).i = L(:, 1); link(m).j = L(:, 2); link(m).G = L(:, 3); link(m).K = L(:, 4);
end

% heat sources that are not the cell
wled = zeros(n, 1); wled(ik(g.i_ridge)) = 1 / numel(g.i_ridge);   % LED strip under the ridge
roof = ik(g.nf + 1:ns);
wsun = zeros(n, 1); wsun(roof) = g.A(g.nf + 1:ns) / sum(g.A(g.nf + 1:ns));

net.n = n; net.ns = ns; net.C = C; net.link = link;
net.ic = ic; net.ik = ik; net.id = id; net.ia = ia; net.is = is; net.iff = iff;
net.iamb = iamb; net.ibrd = ibrd; net.wled = wled; net.wsun = wsun;
net.G_cs = G_cs;
end
