function [src, I_b, V_b, X] = ht_src(T, Q, M, p, S, cal)
%HT_SRC  Heat generated in every node (W per copy), cell current and board voltage.
%   [src, I_b, V_b, X] = ht_src(T, Q, M, p, S, cal)
%   Cell: open-circuit voltage and effective resistance R(Q) from the digitised P30B data sheet
%   curves (sim/thermal/p30b_polarisation.m), board voltage V_b = Voc - I (kR R + R_path), the
%   current found by fixed point on the power drawn. Cell heat I^2 (kR R + R_con) as sim/thermal.
%   Motor group g (current I_m through the winding, both leads, two socket pins, two FETs):
%     hover, idle: I_m set by the torque (ht_seg); burst: I_m = cell share / 0.70 duty;
%     locked: I_on = d V_b / R_loop(T), driven a share f_on of the time; off: none.
%   Copper resistance rises 0.393 %/K, R_ds(on) 0.4 %/K.
N = M.N; G = M.gid; ng = M.ng;
src = zeros(N, 1);
Voc = interp1(M.bat.Q, M.bat.Voc, min(max(Q, M.bat.Q(1)), M.bat.Q(end)));
Rc = p.kR * interp1(M.bat.Q, M.bat.R, min(max(Q, M.bat.Q(1)), M.bat.Q(end)));
Rtot = Rc + p.R_path;
aC = p.alpha_cu;
T_pcb = T(M.id.PCB);

% avionics, drawn whatever the motors do
P5 = S.vtx * p.P_vtx + p.P_xiao + p.P_cam + p.P_flow + S.P_led;
P_av = p.P_fc + P5 / p.eta_bec;

% loop resistances of each group at its present temperatures
Rw = zeros(ng, 1); Rl = Rw; Rcn = Rw; Rf = Rw;
for g = 1:ng
    Rw(g) = p.R_mot * (1 - p.f_lead) * (1 + aC * (T(G{g}.W) - 293.15));
    Rl(g) = p.R_mot * p.f_lead * (1 + aC * (T(G{g}.L) - 293.15));
    Rcn(g) = 2 * p.R_conn * (1 + aC * (T_pcb - 293.15));
    Rf(g) = 2 * p.R_ds * (1 + p.tc_ds * (T(G{g}.F) - 298.15));
end
Rloop = Rw + Rl + Rcn + Rf;
burst = any(strcmp(S.mode, 'burst'));

V_b = Voc - 7 * Rtot;
I2 = zeros(ng, 1); Isw = zeros(ng, 1); Pe = zeros(ng, 1);
for it = 1:4
    for g = 1:ng
        switch S.mode{g}
            case {'hover', 'idle', 'fixed'}
                I = S.I_m(g);
                I2(g) = I^2; Isw(g) = ht_psw(p, V_b, I);
                Pe(g) = S.n(g) / p.Kv * I + I^2 * Rloop(g) + Isw(g);
            case 'burst'
                Ib_g = (p.I_burst_cell - P_av / V_b) / sum(M.mult_g);
                I = Ib_g / p.d_cap;
                I2(g) = I^2; Isw(g) = ht_psw(p, V_b, I);
                Pe(g) = V_b * Ib_g;
            case 'locked'
                Ion = S.d(g) * V_b / Rloop(g);
                I2(g) = S.f_on(g) * Ion^2; Isw(g) = S.f_on(g) * ht_psw(p, V_b, Ion);
                Pe(g) = I2(g) * Rloop(g) + Isw(g);
            otherwise
                I2(g) = 0; Isw(g) = 0; Pe(g) = 0;
        end
    end
    P_tot = sum(M.mult_g(:) .* (Pe + p.P_escmcu)) + P_av;
    if burst
        I_b = p.I_burst_cell;
    else
        disc = max(Voc^2 - 4 * Rtot * P_tot, 0);
        I_b = (Voc - sqrt(disc)) / (2 * Rtot);
    end
    V_b = Voc - I_b * Rtot;
end

% ---------------------------------------------------------------- node heat --
Pconn = 0;
for g = 1:ng
    i = G{g};
    src(i.W) = I2(g) * Rw(g);
    src(i.L) = I2(g) * Rl(g);
    src(i.F) = I2(g) * Rf(g) + Isw(g) + p.P_escmcu;
    Pconn = Pconn + M.mult_g(g) * I2(g) * Rcn(g);
    Pnl = S.Pnl(g);
    src(i.S) = p.f_fe * Pnl;
    src(i.R) = (p.f_rot + 0.5 * p.f_brg) * Pnl;
    src(i.B) = 0.5 * p.f_brg * Pnl;
end
nt = M.th.net;
src(M.id.cell) = I_b^2 * (Rc + M.th.p.R_con) + 0.5 * S.P_led;
src(nt.ik) = src(nt.ik) + 0.5 * S.P_led * nt.wled(nt.ik);
qw = I_b^2 * p.pig_R / 2 / 0.07;                         % W per metre in each pigtail wire
th = qw / S.pig_hP;                                      % far-field rise of the wire, K
src(M.id.PCB) = I_b^2 * p.R_pcb + p.P_fc + Pconn + S.Gfn(M.fnpig) * th;
src(M.id.VTX) = S.vtx * (p.P_vtx - p.P_rf);
src(M.id.BEC) = P5 * (1 / p.eta_bec - 1);
Ix = p.P_xiao / 4.6;
Pd2 = p.V_d2 * Ix; Pchip = (p.P_xiao - Pd2) * p.eta_xreg;
src(M.id.Xd) = Pchip;
src(M.id.Xp) = p.P_xiao - Pchip;
src(M.id.Cam) = p.P_cam;
src(M.id.Fs) = p.P_flow;

if nargout > 3
    X.Voc = Voc; X.Rc = Rc; X.P_tot = P_tot; X.P_av = P_av; X.Pe = Pe; X.I2 = I2;
    X.Rloop = Rloop; X.Pconn = Pconn; X.I_m = sqrt(I2);
end
end
