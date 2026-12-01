function S = ht_seg(seg, M, p, cal, F)
%HT_SEG  Per-segment state of the network: air speeds, motor operating points, fin conductances.
%   S = ht_seg(seg, M, p, cal, F)
%   seg  one segment of a scenario (ht_scenarios): Tamb_C, air ('fly' | 'idle' | 'still'),
%        ground (true on the floor or bench), vtx, motor(g).mode ('off' | 'idle' | 'hover' |
%        'burst' | 'locked'), motor(g).d, motor(g).f_on
%   F    slipstream speeds from ht_cfd_flow
%   Speeds round a rotor scale with its speed (fixed geometry); the shared speeds round the
%   body (board, under the plate, camera) scale with the mean rotor speed and are zero on the
%   ground with the rotors stopped.
S.Tamb = seg.Tamb_C + 273.15;
a = ht_air(S.Tamb);
S.rho = a.rho;
S.cnmode = 1 + ~strcmp(seg.air, 'fly');           % cell network: 1 rotors running, 2 stopped
S.ground = logical(seg.ground);
S.vtx = logical(seg.vtx);
S.P_led = p.P_led * strcmp(seg.air, 'fly') + 0.05 * ~strcmp(seg.air, 'fly');   % GROUND pattern dim
dens = sqrt(p.rho_ref / S.rho);
ng = M.ng;
S.mode = cell(ng, 1); S.n = zeros(ng, 1); S.I_m = zeros(ng, 1); S.Pnl = zeros(ng, 1);
S.d = zeros(ng, 1); S.f_on = zeros(ng, 1);
for g = 1:ng
    mo = seg.motor(g);
    S.mode{g} = mo.mode;
    switch mo.mode
        case 'hover'
            n = cal.n_h * dens; E = n / p.Kv;
            Pnl = p.Pnl_hover * (n / cal.n_h)^p.Pnl_exp;
            S.n(g) = n; S.Pnl(g) = Pnl;
            S.I_m(g) = (cal.Pshaft_h * dens + Pnl) / E;
        case 'burst'
            n = cal.n_h * p.burst_speed_fac;
            S.n(g) = n; S.Pnl(g) = p.Pnl_hover * (n / cal.n_h)^p.Pnl_exp;
        case 'idle'
            V = 3.9 * p.d_idle;
            f = @(n) V - n / p.Kv - cal.R_loop25 * (cal.c_p * n.^3 + p.Pnl_hover * (n / cal.n_h).^p.Pnl_exp) ...
                ./ (n / p.Kv);
            n = fzero(f, [50, cal.n_h]);
            S.n(g) = n; S.Pnl(g) = p.Pnl_hover * (n / cal.n_h)^p.Pnl_exp;
            S.I_m(g) = (cal.c_p * n^3 + S.Pnl(g)) / (n / p.Kv);
        case 'locked'
            S.d(g) = mo.d; S.f_on(g) = mo.f_on;
        case 'fixed'                                    % given current and speed (vendor check)
            S.n(g) = mo.n; S.I_m(g) = mo.I;
            S.Pnl(g) = p.Pnl_hover * (mo.n / cal.n_h)^p.Pnl_exp;
        case 'off'
        otherwise
            error('ht_seg:mode', 'unknown motor mode %s', mo.mode);
    end
end
s = S.n / cal.n_h;                                   % speed ratio of each group
sm = sum(M.mult_g(:) .* s(:)) / sum(M.mult_g);       % mean over the four rotors
if strcmp(seg.air, 'still'), sm = 0; end

% ------------------------------------------------------ convective link velocities --
nl = numel(M.cvA);
U = zeros(nl, 1); U2 = zeros(nl, 1);
for k = 1:nl
    g = M.cvg(k); sg = 0; ng_ = 0;
    if g > 0, sg = s(g); ng_ = S.n(g); end
    w = ng_ * 2 * pi / 60;
    switch M.cvtagf(k)
        case 1, U(k) = max(w - sg * F.u_bell_sw / (p.D_bell / 2), 0.3 * w);
        case 2, U(k) = sg * F.u_bell_ax;
        case 3, U(k) = 0.6 * sg * F.u_pod_edge;
        case 4, U(k) = sg * F.u_wake;
        case 5, U(k) = sg * p.u_lead;
        case 6, U(k) = sm * p.u_core;
        case 7, U(k) = sm * p.u_under;
        case 8, U(k) = sm * p.u_nose;
        case 9, U(k) = p.k_int * p.h_int0 * sg^0.8 + 5;
        case 10, U(k) = w;
        case 11, U(k) = 0.5 * sg * F.u_pod_edge;
    end
    if M.cvtag2(k) == 2, U2(k) = sg * F.u_bell_ax; end
end
S.cvU = U; S.cvU2 = U2;

% ----------------------------------------------------------- bell through-flow --
nf = size(M.fl, 1); S.Vdot = zeros(nf, 1);
for k = 1:nf
    g = M.grp(M.fl(k, 1));
    S.Vdot(k) = p.k_int * p.Vdot_vent0 * s(g) + 2e-7;
end

% ------------------------------------------------------------------- fins --
Tf = S.Tamb + 10;
nfn = size(M.fn, 1); S.Gfn = zeros(nfn, 1);
for k = 1:nfn
    switch M.fn(k, 3)
        case 1                                          % keel and three spokes of group g
            g = M.fn(k, 6);
            ua = s(g) * mean(F.u_arm(F.r_mm <= 11));
            hs = p.k_jet * cube(ht_conv('cyl', ua, 1.2e-3, Tf), ht_conv('nat', 10, 1.2e-3, Tf, 4));
            hk = p.k_jet * cube(ht_conv('plate', ua, 4e-3, Tf), ht_conv('nat', 10, 4e-3, Tf, 1));
            fin = @(h, P, A) sqrt(h * P * p.k_pla * A) * tanh(sqrt(h * P / (p.k_pla * A)) * p.L_arm);
            S.Gfn(k) = 3 * fin(hs, p.P_spoke, p.A_spoke) + fin(hk, p.P_keel, p.A_keel);
        case 2                                          % battery pigtail, two wires
            hp = p.h_brd * cube(ht_conv('cyl', sm * p.u_core, p.pig_D, Tf), ht_conv('nat', 10, p.pig_D, Tf, 4));
            S.pig_hP = hp * pi * p.pig_D;
            S.Gfn(k) = 2 * sqrt(S.pig_hP * 390 * p.pig_A);
    end
end
S.maxstep = seg.maxstep;
end

function h = cube(a, b)
h = (a.^3 + b.^3).^(1/3);
end
