function R = ht_sim(p, sc, F, opt)
%HT_SIM  Integrate one scenario of the heat network (ode15s, one call per segment).
%   R = ht_sim(p, sc, F)          sc from ht_scenarios, F from ht_cfd_flow
%   R = ht_sim(p, sc, F, opt)     opt.dt_out output spacing (s, default 2), opt.rtol
%   R.t (s), R.T (N x nt, C), R.Q (mAh), R.I_b (A), R.V_b (V), R.seg (index of each sample),
%   R.M (network), R.peak (struct of peaks), R.energy (closure check), R.t_land (s or NaN).
if nargin < 4, opt = struct(); end
if ~isfield(opt, 'dt_out'), opt.dt_out = 2; end
if ~isfield(opt, 'rtol'), opt.rtol = 1e-5; end
M = ht_build(p, sc.mult);
cal = ht_motor_cal(p);
N = M.N;
T0 = sc.seg(1).Tamb_C + 273.15;
y = [T0 * ones(N, 1); sc.Q0; 0; 0];
U0 = ht_energy(M, y(1:N));
JP = jpattern(M);
t0 = 0; t_land = NaN;
tt = []; YY = []; SG = [];
landed = false;
for k = 1:numel(sc.seg)
    s = sc.seg(k);
    hov = strcmp(s.air, 'fly') && all(strcmp({s.motor.mode}, 'hover'));
    if landed && strcmp(s.air, 'fly'), continue; end   % flight over: go on to the ground
    if hov && ~strcmp(s.until, 'landing'), s.until = 'landing'; end
    if isfield(s, 'Tjump') && ~isempty(s.Tjump) && s.Tjump
        y(1:N) = s.Tamb_C + 273.15;                      % (not used: kept for completeness)
    end
    S = ht_seg(s, M, p, cal, F);
    atol = [1e-3 * ones(N, 1); 1e-3; 1e-2; 1e-2];
    o = odeset('RelTol', opt.rtol, 'AbsTol', atol, 'MaxStep', S.maxstep, 'JPattern', JP);
    dur = s.dur;
    if strcmp(s.until, 'landing')
        o = odeset(o, 'Events', @(t, yy) land_event(t, yy, M, p, S, cal));
    end
    sol = ode15s(@(t, yy) ht_rhs(t, yy, M, p, S, cal), [t0, t0 + dur], y, o);
    te = sol.x(end);
    if strcmp(s.until, 'landing') && isfield(sol, 'xe') && ~isempty(sol.xe)
        t_land = sol.xe(end); landed = true;
    end
    dto = min(opt.dt_out, max((te - t0) / 200, 0.005));
    if isfield(s, 'dt_out') && ~isempty(s.dt_out), dto = s.dt_out; end
    ts = unique([t0:dto:te, te]);
    if k > 1, ts = ts(2:end); end
    Ys = deval(sol, ts);
    tt = [tt, ts]; YY = [YY, Ys]; SG = [SG, k * ones(size(ts))]; %#ok<AGROW>
    y = sol.y(:, end); t0 = te;
end
R.t = tt; R.T = YY(1:N, :) - 273.15; R.Q = YY(N + 1, :); R.seg = SG;
R.M = M; R.p = p; R.sc = sc; R.cal = cal; R.t_land = t_land;
% current and voltage at the samples, and the energy books
nt = numel(tt); R.I_b = zeros(1, nt); R.V_b = zeros(1, nt);
Scache = cell(numel(sc.seg), 1);
for k = 1:numel(sc.seg), Scache{k} = ht_seg(sc.seg(k), M, p, cal, F); end
for j = 1:nt
    [~, R.I_b(j), R.V_b(j)] = ht_src(YY(1:N, j), YY(N + 1, j), M, p, Scache{SG(j)}, cal);
end
Uend = ht_energy(M, y(1:N));
R.energy.E_gen = y(N + 2); R.energy.E_room = y(N + 3); R.energy.dU = Uend - U0;
R.energy.closure = abs(R.energy.E_gen - R.energy.E_room - R.energy.dU) / max(R.energy.E_gen, eps);
R.key = ht_keys(R);
end

% ------------------------------------------------------------------------------------
function [v, term, dir] = land_event(~, y, M, p, S, cal)
[~, ~, V] = ht_src(y(1:M.N), y(M.N + 1), M, p, S, cal);
v = V - p.V_land; term = 1; dir = -1;
end

function JP = jpattern(M)
N = M.N;
I = [M.cd(:, 1); M.rd(:, 1); M.cvi; M.fl(:, 1); M.fn(:, 1); M.cn(1).i; M.cn(2).i];
J = [M.cd(:, 2); M.rd(:, 2); M.cvj; M.fl(:, 2); M.fn(:, 2); M.cn(1).j; M.cn(2).j];
k = I <= N & J <= N;
I = I(k); J = J(k);
A = sparse([I; J; (1:N)'], [J; I; (1:N)'], 1, N + 3, N + 3);
% sources depend on the resistive nodes of every group, the board and the charge
dep = [M.id.PCB; N + 1];
for g = 1:M.ng, dep = [dep; M.gid{g}.W; M.gid{g}.L; M.gid{g}.F]; end %#ok<AGROW>
srcn = find(M.C0 > 0);
A(srcn, dep) = 1;
A(N + 1, dep) = 1;
A(N + 2:N + 3, :) = 1;
JP = spones(A);
end
