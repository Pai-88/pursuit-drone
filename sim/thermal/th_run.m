function out = th_run(p, seg)
%TH_RUN  Integrate the thermal network over a load schedule.
%   out = th_run(p, seg)   p from th_params, seg from th_cases.
%
%   Stiff solver (ode15s): the air node and the 0.6 mm shell strips answer in
%   seconds, the cell in tens of minutes. Each constant-current segment is
%   integrated on its own, so the 2 s bursts are never stepped over.
%
%   Energy is booked by four extra states (heat made in the cell node, status
%   light and sun, net heat from the board, heat given to the room) and checked
%   against the heat stored in the node capacities. A second, independent
%   check integrates the boundary flows by trapezium from the saved 1 s output.

g = th_geometry(p);
net = th_network(p, g);
n = net.n;
Tamb = p.T_amb + 273.15;
y = [Tamb * ones(n, 1); 0; 0; 0; 0];
opts = odeset('RelTol', 1e-8, 'AbsTol', 1e-9, 'MaxStep', 20);

t0 = 0; Q0 = 0; t_land = -inf; U_removed = 0;
T = []; Y = []; Icur = []; Fly = []; Qmah = []; Tb = [];
for k = 1:numel(seg)
    s = seg(k);
    if s.swap                                   % fresh cell at room temperature
        U_removed = U_removed + net.C(net.ic) * (y(net.ic) - Tamb);
        y(net.ic) = Tamb; Q0 = 0;
    end
    if ~s.fly && (k == 1 || seg(k - 1).fly), t_land = t0; end
    d.I = s.I; d.t0 = t0; d.Q0 = Q0; d.fly = s.fly; d.t_land = t_land;
    sol = ode15s(@(t, yy) rhs(t, yy, p, net, d), [t0, t0 + s.dur], y, opts);
    tt = unique([t0:1:t0 + s.dur, t0 + s.dur]);
    if k > 1, tt = tt(2:end); end               % the joint belongs to the earlier segment
    yy = deval(sol, tt);
    T = [T, tt]; Y = [Y, yy];                                         %#ok<AGROW>
    Icur = [Icur, s.I * ones(size(tt))];                              %#ok<AGROW>
    Fly  = [Fly, s.fly * ones(size(tt))];                             %#ok<AGROW>
    Qmah = [Qmah, Q0 + s.I * (tt - t0) / 3.6];                        %#ok<AGROW>
    Tb   = [Tb, board_T(tt, p, d)];                                   %#ok<AGROW>
    y = sol.y(:, end); t0 = t0 + s.dur; Q0 = Q0 + s.I * s.dur / 3.6;
end

K0 = 273.15;
out.t = T; out.I = Icur; out.fly = logical(Fly); out.Q_mAh = Qmah;
out.Tc = Y(net.ic, :) - K0;                     % cell (can surface), C
out.Tk = Y(net.ik, :) - K0;                     % shell strips, C
out.Tkmax = max(out.Tk, [], 1);                 % hottest shell strip
out.Td = Y(net.id, :) - K0;
out.Ta = Y(net.ia, :) - K0;
out.Ts = Y(net.is, :) - K0;                     % saddle contact zone
out.Tf = Y(net.iff, :) - K0;
out.Tboard = Tb - K0;
out.Tgus = out.Tc - p.f_gus * (out.Tc - out.Tk(g.i_tangent, :));   % gusset tip PLA
if ~p.canopy_on                                 % no shell and no gussets to report
    out.Tkmax = nan(size(out.Tc)); out.Tgus = out.Tkmax;
end
out.geom = g; out.net = net; out.p = p; out.seg = seg;

% --------------------------------------------------------------- peak values --
[out.peak.Tc, i1] = max(out.Tc);       out.peak.t_Tc = T(i1);
out.peak.Ts   = max(out.Ts);
out.peak.Tk   = max(out.Tkmax);
out.peak.Tgus = max(out.Tgus);
out.peak.Tpla = max([out.peak.Ts, out.peak.Tk, out.peak.Tgus], [], 'omitnan');   % hottest PLA

% ------------------------------------------------------------- energy balance --
E = Y(n + 1:n + 4, end);                        % generated, light + sun, from board, to room
out.energy.E_cell = E(1); out.energy.E_aux = E(2);
out.energy.E_board = E(3); out.energy.E_room = E(4);
out.energy.U_stored = net.C' * (Y(1:n, end) - Tamb) + U_removed;
out.energy.E_in = E(1) + E(2) + E(3);
out.energy.residual = out.energy.E_in - out.energy.E_room - out.energy.U_stored;
out.energy.closure = abs(out.energy.residual) / E(1);
% independent quadrature of the boundary flows from the 1 s samples
[qamb, qbrd] = boundary_flows(Y(1:n, :), Tb, Fly, Tamb, net);
out.energy.E_room_quad  = trapz(T, qamb);
out.energy.E_board_quad = trapz(T, qbrd);
out.energy.closure_quad = abs(E(1) + E(2) + out.energy.E_board_quad ...
    - out.energy.E_room_quad - out.energy.U_stored) / E(1);

% ------------------------------------------------- adiabatic bound, first flight --
kf = find(~out.fly, 1, 'first'); if isempty(kf), kf = numel(T); else, kf = kf - 1; end
out.adiabatic.E_flight1 = Y(n + 1, kf);
out.adiabatic.rise = out.adiabatic.E_flight1 / net.C(net.ic);       % cell alone, no loss
out.adiabatic.sim_rise = max(out.Tc(1:kf)) - p.T_amb;
out.t_land1 = T(kf);
end

% ============================================================================
function dy = rhs(t, y, p, net, d)
n = net.n;
Tamb = p.T_amb + 273.15;
Tx = [y(1:n); Tamb; board_T(t, p, d)];
L = net.link(2 - d.fly);
q = L.G .* (Tx(L.i) - Tx(L.j)) + L.K .* (Tx(L.i).^4 - Tx(L.j).^4);    % W, i to j
net_in = accumarray(L.j, q, [n + 2, 1]) - accumarray(L.i, q, [n + 2, 1]);
Q = d.Q0 + d.I * (t - d.t0) / 3.6;                                    % mAh drawn
q_cell = d.I^2 * (p.kR * p30b_polarisation(Q) + p.R_con);
on = d.fly && p.canopy_on;                      % status light and sun need the canopy
q_aux = on * (p.P_led * (1 - p.led_to_cell) * net.wled + p.P_sun * net.wsun);
q_aux(net.ic) = on * p.P_led * p.led_to_cell;
src = q_aux; src(net.ic) = src(net.ic) + q_cell;
dy = [(net_in(1:n) + src) ./ net.C; q_cell; sum(q_aux); -net_in(net.ibrd); net_in(net.iamb)];
end

function Tb = board_T(t, p, d)
% Flight board boundary: room + dT_board while flying, decaying after landing.
Tamb = p.T_amb + 273.15;
if d.fly
    Tb = Tamb + p.dT_board + 0 * t;
else
    Tb = Tamb + p.dT_board * exp(-(t - d.t_land) / p.tau_board);
end
end

function [qamb, qbrd] = boundary_flows(Tn, Tb, fly, Tamb, net)
% Heat to the room and from the board at every saved sample (W).
nt = size(Tn, 2); qamb = zeros(1, nt); qbrd = zeros(1, nt);
for k = 1:nt
    Tx = [Tn(:, k); Tamb; Tb(k)];
    L = net.link(2 - fly(k));
    q = L.G .* (Tx(L.i) - Tx(L.j)) + L.K .* (Tx(L.i).^4 - Tx(L.j).^4);
    qamb(k) = sum(q(L.j == net.iamb)) - sum(q(L.i == net.iamb));
    qbrd(k) = sum(q(L.i == net.ibrd)) - sum(q(L.j == net.ibrd));
end
end
