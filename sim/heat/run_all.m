% RUN_ALL  PURSUIT-1 heat study: every heat source, every scenario, network + 1D fin + 3D model.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/heat/run_all.m')"
%
% From the repository root. MATLAB and CalculiX are held to two threads each (shared machine).
% Steps:
%   1 film coefficients of the pod and arm; 1D fin model; 3D CalculiX model (pod3d.py: gmsh mesh of
%     frame_only.step round motor 1, steady and transient heat transfer, two meshes); the network's
%     mount conductance against both
%   2 every scenario of ht_scenarios with the nominal inputs (ht_params); jammed-rotor times and
%     disarm timing; heat budget and motor heat paths in hover; hottest room for each limit
%   3 checks: energy balance, steady state against the transient, solver tolerance, vendor
%     full-throttle point, hand bounds
%   4 one-at-a-time sensitivity (tornado) of the flight-and-soak case and of the bench
%   5 worst-case stacks at 35 C, every input on the side that heats the node in question
%   6 Monte Carlo (triangular inputs, OPT.nmc samples) of the flight-and-soak case and the bench
%   7 tables in sim/heat/out and the heat_ charts in docs/record/fig (vector PDF and 300 dpi PNG)
% Set RERUN_3D = true to remesh and resolve the 3D model; RERUN_MC = true to redo the Monte Carlo
% (otherwise out/mc.mat is reused when present).

maxNumCompThreads(2);
here = fileparts(mfilename('fullpath'));
addpath(here);
root = ht_root();
addpath(fullfile(root, 'tools', 'figures'));
addpath(fullfile(root, 'sim', 'thermal'));
outdir = fullfile(here, 'out'); workdir = fullfile(here, 'work');
if ~exist(outdir, 'dir'), mkdir(outdir); end
if ~exist(workdir, 'dir'), mkdir(workdir); end
if ~exist('RERUN_3D', 'var'), RERUN_3D = false; end
if ~exist('RERUN_MC', 'var'), RERUN_MC = false; end
if ~exist('NMC', 'var'), NMC = 2400; end
if ~exist('SKIP_FIGS', 'var'), SKIP_FIGS = false; end
OPT.nmc = NMC;
t_all = tic;
[p, U] = ht_params();
F = ht_cfd_flow(p);
fprintf('CFD speeds (scaled to %.1f g per rotor): bell %.1f m/s axial, %.1f m/s swirl; arm root %.1f m/s\n', ...
    p.mass_g / 4, F.u_bell_ax, F.u_bell_sw, mean(F.u_arm(F.r_mm <= 11)));

%% 1. pod and arm: shared film coefficients, 1D fin, 3D CalculiX, network
B = ht_pod_bc(p, F, fullfile(workdir, 'pod_bc.json'));
f3 = fullfile(workdir, 'pod3d.mat');
if RERUN_3D || ~isfile(f3)
    st = system(sprintf('cd "%s" && OMP_NUM_THREADS=2 python3 pod3d.py', here));
    if st ~= 0, error('run_all:pod3d', 'pod3d.py failed'); end
end
P3 = load(f3);
S3 = jsondecode(fileread(fullfile(outdir, 'pod3d_summary.json')));
FIN.fly = ht_fin1d(p, B, 'fly'); FIN.rest = ht_fin1d(p, B, 'rest');
[Gn.fly, thn.fly] = ht_mount_net(p, B, 'fly', F); [Gn.rest, thn.rest] = ht_mount_net(p, B, 'rest', F);
MC3 = table();
for md = {'fly', 'rest'}
    m = md{1};
    MC3 = [MC3; table(string(m), Gn.(m), FIN.(m).G, S3.main.(['G_' m '_W_per_K']), ...
        S3.coarse.(['G_' m '_W_per_K']), thn.(m)(2), FIN.(m).theta_rim, S3.main.(['probe_' m])(1), ...
        'VariableNames', {'mode', 'G_network_WK', 'G_fin1d_WK', 'G_3d_main_WK', 'G_3d_coarse_WK', ...
        'theta_rim_network', 'theta_rim_fin1d', 'theta_rim_3d'})]; %#ok<AGROW>
end
writetable(MC3, fullfile(outdir, 'mount_check.csv'));
% calibration: the radial PLA links of the network scaled so its hover mount conductance equals 3D
p_uncal = p;
kfit = fzero(@(s) ht_mount_net(setfield(p, 'k_rad', s), B, 'fly', F) - S3.main.G_fly_W_per_K, [0.2 20]); %#ok<SFLD>
p.k_rad = kfit;
[Gc.fly, thc.fly] = ht_mount_net(p, B, 'fly', F); [Gc.rest, thc.rest] = ht_mount_net(p, B, 'rest', F);
MC3.G_network_calibrated_WK = [Gc.fly; Gc.rest];
MC3.theta_rim_network_calibrated = [thc.fly(2); thc.rest(2)];
writetable(MC3, fullfile(outdir, 'mount_check.csv'));
fprintf(['mount, hover: network %.2f, 1D fin %.2f, 3D %.2f (coarse %.2f) mW/K; radial links x %.2f; ' ...
    'at rest calibrated network %.2f against 3D %.2f mW/K\n'], 1e3 * Gn.fly, 1e3 * FIN.fly.G, ...
    1e3 * S3.main.G_fly_W_per_K, 1e3 * S3.coarse.G_fly_W_per_K, kfit, 1e3 * Gc.rest, 1e3 * S3.main.G_rest_W_per_K);

%% 2. scenarios, nominal inputs
SC = ht_scenarios();
R = cell(numel(SC), 1);
for k = 1:numel(SC)
    tic; R{k} = ht_sim(p, SC(k), F); fprintf('%-12s %5.1f s\n', SC(k).name, toc);
end
names = {SC.name};
r_ = @(nm) R{strcmp(names, nm)};
KEYS = {'seat', 'winding', 'stator', 'magnets', 'base', 'leads', 'fet', 'pcb', 'vtx', 'bec', 'esp', ...
        'xiao', 'camera', 'cradle', 'flow', 'cell', 'canopy', 'saddle', 'bayair', 'plate'};
rows = cell(numel(SC), numel(KEYS));
for k = 1:numel(SC)
    for j = 1:numel(KEYS), rows{k, j} = R{k}.key.peak.(KEYS{j}); end
end
TS = cell2table(rows, 'VariableNames', strcat('peak_', KEYS, '_C'));
TS = [table(string(names'), string({SC.label}'), cellfun(@(x) x.t_land / 60, R), ...
      cellfun(@(x) x.energy.closure, R), 'VariableNames', {'scenario', 'label', 't_land_min', 'energy_closure'}), TS];
writetable(TS, fullfile(outdir, 'scenarios.csv'));
for k = 1:numel(SC)                                % time series every 10 s (every sample below 200 s)
    o = R{k}; t = o.t;
    if t(end) > 200, keep = [true, diff(floor(t / 10)) > 0]; else, keep = true(size(t)); end
    V = struct2table(structfun(@(v) v(keep)', o.key.s, 'UniformOutput', false));
    V = [table(t(keep)', o.I_b(keep)', o.V_b(keep)', 'VariableNames', {'t_s', 'I_cell_A', 'V_board_V'}), V];
    writetable(V, fullfile(outdir, sprintf('timeseries_%s.csv', SC(k).name)));
end

% locked rotor: times from the crash (t = 600 s) to each limit
LK = {'locked_cap', 'locked30', 'locked70', 'locked70d5'};
LIM = {'seat', 55; 'seat', 60; 'magnets', 80; 'magnets', 120; 'winding', 155; 'winding', 180; 'fet', 150; 'leads', 150};
rows = {};
for k = 1:numel(LK)
    o = r_(LK{k}); t = o.t - 600; g1 = o.key.g1;
    for j = 1:size(LIM, 1)
        v = g1.(LIM{j, 1}); i = find(v >= LIM{j, 2} & t >= 0, 1);
        tt = NaN; if ~isempty(i), tt = t(i); end
        rows(end + 1, :) = {LK{k}, LIM{j, 1}, LIM{j, 2}, tt, max(v(t >= 0))}; %#ok<SAGROW>
    end
end
TL = cell2table(rows, 'VariableNames', {'scenario', 'node', 'limit_C', 't_after_crash_s', 'peak_C'});
writetable(TL, fullfile(outdir, 'locked_rotor.csv'));
% disarm timing, start limit ignored, 70 % drive: disarm when the 2.3 s recovery ends, or later
rows = {};
for td = [0.01 2 2.7 5]
    sd = ht_scenarios({'locked70d5'}); sd.seg(3).dur = td;
    od = ht_sim(p, sd, F); g1 = od.key.g1; aft = od.t >= 600;
    rows(end + 1, :) = {2.3 + td, max(g1.seat(aft)), max(g1.winding(aft)), max(g1.magnets(aft)), ...
        max(g1.leads(aft)), max(g1.fet(aft))}; %#ok<SAGROW>
end
writetable(cell2table(rows, 'VariableNames', {'disarm_after_crash_s', 'seat_peak_C', 'winding_peak_C', ...
    'magnets_peak_C', 'leads_peak_C', 'fet_peak_C'}), fullfile(outdir, 'locked_disarm.csv'));

%% 2b. heat budget at hover, 25 C, mid-flight (t = 540 s), and the motor's heat paths at steady hover
oh = r_('soak25'); [~, jh] = min(abs(oh.t - 540)); calh = ht_motor_cal(p);
Sh = ht_seg(oh.sc.seg(1), oh.M, p, calh, F);
[src, Ib, Vb, X] = ht_src(oh.T(:, jh) + 273.15, oh.Q(jh), oh.M, p, Sh, calh);
gh = oh.M.gid{1}; idh = oh.M.id; mg = oh.M.mult_g(1);
Pfet = mg * src(gh.F); Pcu = Ib^2 * p.R_pcb; Ppig = src(idh.PCB) - Pcu - p.P_fc - X.Pconn;
[Ts, ~] = ht_steady(oh.M, p, Sh, calh, 1000);
Tx = [Ts; Sh.Tamb]; Mm = oh.M;
qd = Mm.cd(:, 3) .* (Tx(Mm.cd(:, 1)) - Tx(Mm.cd(:, 2)));
hc = ht_hcv(Mm, Sh, Tx); qc = hc .* Mm.cvA .* (Tx(Mm.cvi) - Tx(Mm.cvj));
air = ht_air(Sh.Tamb); qf = air.rho * air.cp * Sh.Vdot .* (Tx(Mm.fl(:, 1)) - Tx(Mm.fl(:, 2)));
sci = ht_scenarios({'idle'}); Si = ht_seg(sci.seg(2), oh.M, p, calh, F);
BUD = {'idle operating point (DShot idle)', 'rotor speed', Si.n(1), 'rpm';
       'idle operating point (DShot idle)', 'winding current per motor', Si.I_m(1), 'A';
       'idle operating point (DShot idle)', 'no-load loss per motor', Si.Pnl(1), 'W';
       'hover operating point', 'cell current', Ib, 'A';
       'hover operating point', 'board voltage', Vb, 'V';
       'hover operating point', 'winding current per motor', X.I_m(1), 'A';
       'hover operating point', 'electrical power per motor drive', X.Pe(1), 'W';
       'hover operating point', 'shaft power per motor, 25 C (calibration)', calh.Pshaft_h, 'W';
       'hover operating point', 'implied figure of merit (calibration)', calh.FM, '';
       'per motor', 'winding copper', src(gh.W), 'W';
       'per motor', 'stator iron', src(gh.S), 'W';
       'per motor', 'rotor: magnets, windage, half the bearings', src(gh.R), 'W';
       'per motor', 'base: half the bearings', src(gh.B), 'W';
       'per motor', 'motor total', src(gh.W) + src(gh.S) + src(gh.R) + src(gh.B), 'W';
       'per motor', 'leads', src(gh.L), 'W';
       'per motor', 'ESC stage with its MCU', src(gh.F), 'W';
       'per motor', 'socket pins and solder joints', X.Pconn / mg, 'W';
       'flight board', 'four ESC stages', Pfet, 'W';
       'flight board', 'socket pins and solder joints', X.Pconn, 'W';
       'flight board', 'VTX', src(idh.VTX), 'W';
       'flight board', 'flight controller and receiver', p.P_fc, 'W';
       'flight board', '5 V regulator', src(idh.BEC), 'W';
       'flight board', 'board copper', Pcu, 'W';
       'flight board', 'battery pigtail', Ppig, 'W';
       'flight board', 'board total', Pfet + src(idh.PCB) + src(idh.VTX) + src(idh.BEC), 'W';
       'other', 'cell', src(idh.cell), 'W';
       'other', 'companion chip and XIAO board', src(idh.Xd) + src(idh.Xp), 'W';
       'other', 'camera', src(idh.Cam), 'W';
       'other', 'flow sensor', src(idh.Fs), 'W';
       'steady hover, per motor', 'base to PLA seat (contact)', qd(Mm.cd(:, 1) == gh.B & Mm.cd(:, 2) == gh.Pt), 'W';
       'steady hover, per motor', 'base to PLA under the base (screws)', qd(Mm.cd(:, 1) == gh.B & Mm.cd(:, 2) == gh.Pb), 'W';
       'steady hover, per motor', 'bell outer convection', qc(Mm.cvi == gh.R & Mm.cvj == Mm.room), 'W';
       'steady hover, per motor', 'air drawn through the bell', qf(1), 'W';
       'steady hover, per motor', 'bell radiation', sum(Mm.rd(Mm.rd(:, 1) == gh.R, 3) .* (Tx(gh.R)^4 - Sh.Tamb^4)), 'W';
       'steady hover, per motor', 'rotor to the prop', qd(Mm.cd(:, 1) == gh.R & Mm.cd(:, 2) == Mm.room), 'W';
       'steady hover, per motor', 'stator to rotor across the gap', qc(Mm.cvi == gh.S & Mm.cvj == gh.R), 'W'};
writetable(cell2table(BUD, 'VariableNames', {'group', 'item', 'value', 'unit'}), fullfile(outdir, 'heat_budget.csv'));

%% 2c. hottest room for each limit, flight and soak: linear in room temperature between the runs at
% 0, 20, 25 and 35 C (beyond 35 C, extended along the 25 to 35 C slope)
HR = {'seat', 55; 'seat', 60; 'vtx', 80; 'pcb', 85; 'esp', 65; 'cell', 60; 'canopy', 54; 'cradle', 55};
Tr_ = [0 20 25 35]; nr_ = {'hover0', 'hover20', 'soak25', 'hover35'};
rows = {};
for k = 1:size(HR, 1)
    if strcmp(HR{k, 1}, 'canopy')
        pk = cellfun(@(s) max(r_(s).key.peak.canopy, r_(s).key.peak.saddle), nr_);
    else
        pk = cellfun(@(s) r_(s).key.peak.(HR{k, 1}), nr_);
    end
    rows(end + 1, :) = {HR{k, 1}, HR{k, 2}, interp1(pk, Tr_, HR{k, 2}, 'linear', 'extrap'), pk(1), pk(2), ...
        pk(3), pk(4)}; %#ok<SAGROW>
end
writetable(cell2table(rows, 'VariableNames', {'node', 'limit_C', 'hottest_room_C', 'peak_at_0C', 'peak_at_20C', ...
    'peak_at_25C', 'peak_at_35C'}), fullfile(outdir, 'hottest_room.csv'));

%% 3. checks
CH = {};
clo = cellfun(@(x) x.energy.closure, R);
CH(end + 1, :) = {'energy balance, all runs', sprintf('largest closure error %.1e of the heat made', max(clo)), max(clo) < 1e-3};
o = r_('vendor'); [~, i3] = min(abs(o.t - 3));
CH(end + 1, :) = {'vendor full-throttle point, 10.8 A for 3 s from 25 C (vendor 63 to 82 C, GF2015 70 C)', ...
    sprintf('winding %.1f C, stator %.1f C, bell %.1f C', o.key.s.winding(i3), o.key.s.stator(i3), o.key.s.magnets(i3)), ...
    o.key.s.winding(i3) > 45 && o.key.s.winding(i3) < 90};
p0 = ht_set(p, 'f_lead', 0); o0 = ht_sim(p0, ht_scenarios({'vendor'}), F); [~, i3] = min(abs(o0.t - 3));
VEN0 = o0.key.s.winding(i3);
CH(end + 1, :) = {'vendor point with all 68 mOhm in the winding (lead share 0)', sprintf('winding %.1f C', VEN0), true};
% adiabatic hand bound, vendor point: (I^2 R_w + iron) t / (C_W + C_S)
Cws = p.m_cu * p.cp_cu + p.m_ins * p.cp_ins + p.m_fe * p.cp_fe;
Pw = 10.8^2 * p.R_mot * (1 - p.f_lead) + p.f_fe * p.Pnl_hover * (44300 / p.n_hover_rpm)^p.Pnl_exp;
CH(end + 1, :) = {'hand bound, vendor point, winding and stator adiabatic', ...
    sprintf('%.1f K rise in 3 s (model winding %.1f K, stator %.1f K)', Pw * 3 / Cws, ...
    o.key.s.winding(i3) - 25, o.key.s.stator(i3) - 25), true};
% steady state against the end of a long hover with the charge held
sc_ = ht_scenarios({'soak25'}); M = ht_build(p, 4); cal = ht_motor_cal(p);
Sx = ht_seg(sc_.seg(1), M, p, cal, F);
[Tst, sinfo] = ht_steady(M, p, Sx, cal, 1000);
sc_.seg = sc_.seg(1); sc_.seg.dur = 4 * 3600; sc_.seg.until = 'none';
yy = [298.15 * ones(M.N, 1); 1000; 0; 0];
opts = odeset('RelTol', 1e-7, 'AbsTol', 1e-5, 'MaxStep', 60);
Sxx = Sx; solx = ode15s(@(t, y) [ht_rhs(t, y, M, p, Sxx, cal) .* [ones(M.N, 1); 0; 1; 1]], [0 4 * 3600], yy, opts);
dmax = max(abs(solx.y(1:M.N, end) - Tst));
CH(end + 1, :) = {'steady hover (Newton) against 4 h of transient with the charge held at 1000 mAh', ...
    sprintf('largest difference %.2e K over %d nodes (%d Newton steps)', dmax, M.N, sinfo.iter), dmax < 0.05};
% solver tolerance
o1 = r_('soak25'); o2 = ht_sim(p, ht_scenarios({'soak25'}), F, struct('rtol', 1e-8, 'dt_out', 2));
d = max(abs(cellfun(@(k) o1.key.peak.(k) - o2.key.peak.(k), KEYS)));
CH(end + 1, :) = {'solver tolerance 1e-5 against 1e-8, flight and soak', sprintf('largest peak change %.3f K', d), d < 0.1};
% 3D mesh sensitivity and 3D against the network and the 1D fin
dm = abs(S3.coarse.G_fly_W_per_K / S3.main.G_fly_W_per_K - 1);
CH(end + 1, :) = {'3D mount conductance, coarse mesh against main', sprintf('%.1f %% (main %d nodes, coarse %d)', ...
    100 * dm, S3.main.nodes, S3.coarse.nodes), dm < 0.10};
CH(end + 1, :) = {'mount conductance in hover: network / 1D fin / 3D', sprintf('%.2f / %.2f / %.2f mW/K', ...
    1e3 * Gn.fly, 1e3 * FIN.fly.G, 1e3 * S3.main.G_fly_W_per_K), true};
% calibration against 3D: rest case, and what it moved
dG = Gc.rest / S3.main.G_rest_W_per_K - 1;
CH(end + 1, :) = {'calibrated network mount at rest against 3D (calibrated in hover only)', ...
    sprintf('%.2f against %.2f mW/K (%+.0f %%)', 1e3 * Gc.rest, 1e3 * S3.main.G_rest_W_per_K, 100 * dG), abs(dG) < 0.3};
o3 = ht_sim(p_uncal, ht_scenarios({'soak25'}), F);
dseat = o1.key.peak.seat - o3.key.peak.seat;
CH(end + 1, :) = {'seat peak, flight and soak: calibrated network minus uncalibrated', ...
    sprintf('%+.2f K (radial links x %.2f)', dseat, kfit), abs(dseat) < 2};
CHT = cell2table(CH, 'VariableNames', {'check', 'result', 'pass'});
writetable(CHT, fullfile(outdir, 'checks.csv'));
disp(CHT);

%% 4. tornado: one input at a time, low and high
KF = {'seat', 'winding', 'magnets', 'fet', 'pcb', 'vtx', 'esp', 'cell', 'canopy', 'saddle', 'cradle', 'leads'};
KB = {'vtx', 'pcb', 'fet', 'esp', 'camera', 'cradle', 'cell'};
base_f = cellfun(@(k) o1.key.peak.(k), KF);
[Tb0, ~] = bench_steady(p, F); base_b = cellfun(@(k) Tb0.(k), KB);
nU = numel(U);
TOR.lo = zeros(nU, numel(KF)); TOR.hi = TOR.lo; TOR.blo = zeros(nU, numel(KB)); TOR.bhi = TOR.blo;
for k = 1:nU
    for side = {'lo', 'hi'}
        pk = ht_set(p, U(k).name, U(k).(side{1}));
        o = ht_sim(pk, ht_scenarios({'soak25'}), F);
        TOR.(side{1})(k, :) = cellfun(@(x) o.key.peak.(x), KF);
        Tb = bench_steady(pk, F);
        TOR.(['b' side{1}])(k, :) = cellfun(@(x) Tb.(x), KB);
    end
    fprintf('tornado %2d/%d %s\n', k, nU, U(k).name);
end
TOR.KF = KF; TOR.KB = KB; TOR.base_f = base_f; TOR.base_b = base_b; TOR.U = U;
rows = {};
for k = 1:nU
    for j = 1:numel(KF)
        rows(end + 1, :) = {'flight and soak', U(k).name, U(k).label, KF{j}, base_f(j), TOR.lo(k, j), TOR.hi(k, j), ...
            abs(TOR.hi(k, j) - TOR.lo(k, j))}; %#ok<SAGROW>
    end
    for j = 1:numel(KB)
        rows(end + 1, :) = {'bench, steady', U(k).name, U(k).label, KB{j}, base_b(j), TOR.blo(k, j), TOR.bhi(k, j), ...
            abs(TOR.bhi(k, j) - TOR.blo(k, j))}; %#ok<SAGROW>
    end
end
writetable(cell2table(rows, 'VariableNames', {'case', 'input', 'label', 'node', 'nominal_C', 'at_low_C', ...
    'at_high_C', 'swing_K'}), fullfile(outdir, 'tornado.csv'));

%% 5. worst-case stacks at 35 C: every input on the side that heated that node in the tornado
WS = struct();
for j = 1:numel(KF)
    pw = p;
    for k = 1:nU
        if TOR.hi(k, j) >= TOR.lo(k, j), v = U(k).hi; else, v = U(k).lo; end
        pw = ht_set(pw, U(k).name, v);
    end
    o = ht_sim(pw, ht_scenarios({'hover35'}), F);
    WS.(KF{j}) = o.key.peak.(KF{j});
end
for j = 1:numel(KB)
    pw = p;
    for k = 1:nU
        if TOR.bhi(k, j) >= TOR.blo(k, j), v = U(k).hi; else, v = U(k).lo; end
        pw = ht_set(pw, U(k).name, v);
    end
    pw.T_amb_C = 35;
    Tb = bench_steady(pw, F, 35);
    WS.(['bench_' KB{j}]) = Tb.(KB{j});
end
% root-sum-square stack of the one-at-a-time swings above the nominal, for comparison
for j = 1:numel(KF)
    up = max(max(TOR.hi(:, j), TOR.lo(:, j)) - base_f(j), 0);
    WS.(['rss_' KF{j}]) = r_('hover35').key.peak.(KF{j}) + sqrt(sum(up.^2));
end
for j = 1:numel(KB)
    up = max(max(TOR.bhi(:, j), TOR.blo(:, j)) - base_b(j), 0);
    WS.(['rss_bench_' KB{j}]) = base_b(j) + 10 + sqrt(sum(up.^2));      % 35 C room: +10 K
end
writetable(struct2table(WS), fullfile(outdir, 'worst_stack.csv'));
disp(WS);

%% 5b. design changes, nominal inputs otherwise
% (the motors are already soldered to their socket pins as built, BUILD.md section 4: no plug contact left)
DCH = {'board convection doubled (about four times the air speed over it)', {'h_brd'}, {2};
       'VTX at its lowest DC draw (0.45 W)', {'P_vtx'}, {0.45};
       'board convection doubled and the lowest VTX draw together', {'h_brd', 'P_vtx'}, {2, 0.45};
       'insulating washer under each motor (0.5 mm glass epoxy)', {'h_c'}, {1 / (1 / p.h_c + 0.5e-3 / 0.30)}};
rows = {};
for k = 1:size(DCH, 1)
    pd = p;
    for m = 1:numel(DCH{k, 2}), pd.(DCH{k, 2}{m}) = DCH{k, 3}{m}; end
    for scn = {'hover20', 'soak25', 'hover35'}
        o = ht_sim(pd, ht_scenarios(scn), F); ob = r_(scn{1});
        rows(end + 1, :) = {DCH{k, 1}, scn{1}, o.key.peak.seat, o.key.peak.seat - ob.key.peak.seat, ...
            o.key.peak.pcb, o.key.peak.pcb - ob.key.peak.pcb, o.key.peak.vtx, o.key.peak.vtx - ob.key.peak.vtx, ...
            o.key.peak.fet, o.key.peak.fet - ob.key.peak.fet, o.key.peak.cell, o.key.peak.cell - ob.key.peak.cell}; %#ok<SAGROW>
    end
    Tb = bench_steady(pd, F);
    rows(end + 1, :) = {DCH{k, 1}, 'bench, steady', NaN, NaN, Tb.pcb, Tb.pcb - base_b(strcmp(KB, 'pcb')), ...
        Tb.vtx, Tb.vtx - base_b(strcmp(KB, 'vtx')), Tb.fet, Tb.fet - base_b(strcmp(KB, 'fet')), Tb.cell, ...
        Tb.cell - base_b(strcmp(KB, 'cell'))}; %#ok<SAGROW>
end
pd = p; pd.vtx_bench_off = true; Tb = bench_steady(pd, F);
rows(end + 1, :) = {'VTX in pit mode on the bench (PA off, 0.25 W left, est)', 'bench, steady', NaN, NaN, Tb.pcb, ...
    Tb.pcb - base_b(strcmp(KB, 'pcb')), Tb.vtx, Tb.vtx - base_b(strcmp(KB, 'vtx')), Tb.fet, ...
    Tb.fet - base_b(strcmp(KB, 'fet')), Tb.cell, Tb.cell - base_b(strcmp(KB, 'cell'))};
DC = cell2table(rows, 'VariableNames', {'change', 'case', 'seat_C', 'seat_change_K', 'board_C', 'board_change_K', ...
    'vtx_C', 'vtx_change_K', 'fet_C', 'fet_change_K', 'cell_C', 'cell_change_K'});
writetable(DC, fullfile(outdir, 'design_changes.csv'));
disp(DC);

%% 6. Monte Carlo
fmc = fullfile(outdir, 'mc.mat');
if RERUN_MC || ~isfile(fmc)
    MC = ht_mc(p, U, F, OPT.nmc, KF, KB);
    save(fmc, '-struct', 'MC');
else
    MC = load(fmc);
end
rows = {};
for j = 1:numel(KF)
    v = MC.F(:, j); v = v(isfinite(v));
    rows(end + 1, :) = {'flight and soak, 25 C', KF{j}, base_f(j), ht_prc(v, 5), ht_prc(v, 50), ht_prc(v, 95), ...
        ht_prc(v, 99), numel(v)}; %#ok<SAGROW>
end
for j = 1:numel(KB)
    v = MC.B(:, j); v = v(isfinite(v));
    rows(end + 1, :) = {'bench, steady, 25 C', KB{j}, base_b(j), ht_prc(v, 5), ht_prc(v, 50), ht_prc(v, 95), ...
        ht_prc(v, 99), numel(v)}; %#ok<SAGROW>
end
TMC = cell2table(rows, 'VariableNames', {'case', 'node', 'nominal_C', 'p5_C', 'p50_C', 'p95_C', 'p99_C', 'n'});
writetable(TMC, fullfile(outdir, 'mc_summary.csv'));
X = array2table([MC.X, MC.F, MC.B], 'VariableNames', [{U.name}, strcat('flight_', KF), strcat('bench_', KB)]);
writetable(X, fullfile(outdir, 'mc_samples.csv'));
% rank correlation of each input with each output
RC = ht_spearman(MC.X, [MC.F, MC.B]);
writetable(array2table(RC, 'VariableNames', [strcat('flight_', KF), strcat('bench_', KB)], ...
    'RowNames', {U.name}), fullfile(outdir, 'mc_rank_correlation.csv'), 'WriteRowNames', true);

%% 6b. per scenario: hottest node, and the node nearest its limit
LIMN = {'seat', p.lim.seat(1); 'magnets', p.lim.magnet(1); 'winding', p.lim.enamel(1); 'fet', p.lim.fet; ...
        'vtx', p.lim.vtx; 'pcb', p.lim.pcb; 'esp', p.lim.esp(1); 'cell', p.lim.cell; 'canopy', p.lim.canopy; ...
        'cradle', p.lim.cradle; 'leads', 150};
rows = {};
for k = 1:numel(SC)
    o = R{k}; t0 = 0; if startsWith(SC(k).name, 'locked'), t0 = 600; end
    pk = cellfun(@(q) max(o.key.s.(q)(o.t >= t0)), LIMN(:, 1));
    mg = cell2mat(LIMN(:, 2)) - pk;
    [~, ih] = max(pk); [~, im] = min(mg);
    v = o.key.s.(LIMN{im, 1}); i = find(v >= LIMN{im, 2} & o.t >= t0, 1); tl = NaN;
    if ~isempty(i), tl = o.t(i) - t0; end
    rows(end + 1, :) = {SC(k).name, SC(k).label, LIMN{ih, 1}, pk(ih), LIMN{ih, 2}, LIMN{im, 1}, pk(im), ...
        LIMN{im, 2}, mg(im), tl, o.t_land / 60, o.energy.closure}; %#ok<SAGROW>
end
TSS = cell2table(rows, 'VariableNames', {'scenario', 'label', 'hottest_node', 'hottest_peak_C', 'its_limit_C', ...
    'tightest_node', 'tightest_peak_C', 'tightest_limit_C', 'tightest_margin_K', 't_to_limit_s', ...
    't_land_min', 'energy_closure'});
writetable(TSS, fullfile(outdir, 'scenario_summary.csv'));
disp(TSS(:, {'scenario', 'hottest_node', 'hottest_peak_C', 'tightest_node', 'tightest_peak_C', 'tightest_margin_K', 't_to_limit_s'}));

%% 7. limits table
LT = ht_limits_table(p, R, names, MC, KF, KB, WS, TL);
writetable(LT, fullfile(outdir, 'limits.csv'));
disp(LT(:, {'component', 'limit_C', 'scenario', 'peak_C', 'margin_K'}));
inp = struct2table(U(:));
writetable(inp, fullfile(outdir, 'inputs.csv'));

%% 8. charts
if SKIP_FIGS, return; end
ht_fig_network(p);
ht_fig_scenarios(R, names, p);
ht_fig_locked(R, names, p);
ht_fig_pod(P3, r_('soak25'), p);
ht_fig_arm(FIN, P3, S3, struct('fly', Gn.fly, 'rest', Gn.rest, 'cal_fly', Gc.fly, 'cal_rest', Gc.rest), p);
ht_fig_tornado(TOR, p);
ht_fig_montecarlo(MC, TOR, p);
ht_fig_limits(LT, p);
fprintf('run_all done in %.1f min\n', toc(t_all) / 60);

% ------------------------------------------------------------------------------------------
function [Tb, info] = bench_steady(p, F, Ta)
% Bench case at steady state (props off, still air, on its feet, VTX on, avionics on).
% p.vtx_bench_off: VTX in pit mode, its DC draw cut to 0.25 W (est: synthesiser and OSD path on).
if nargin < 3, Ta = 25; end
if isfield(p, 'vtx_bench_off') && p.vtx_bench_off, p.P_vtx = 0.25; p.P_rf = 0; end
sc = ht_scenarios({'bench'}); sc.seg.Tamb_C = Ta;
M = ht_build(p, 4); cal = ht_motor_cal(p);
S = ht_seg(sc.seg, M, p, cal, F);
[T, info] = ht_steady(M, p, S, cal, 500, (Ta + 273.15 + 20) * ones(M.N, 1));
id = M.id; C = T - 273.15;
Tb.vtx = C(id.VTX); Tb.pcb = C(id.PCB); Tb.fet = C(M.gid{1}.F); Tb.esp = C(id.Xd); Tb.camera = C(id.Cam);
Tb.cradle = C(id.Ck); Tb.cell = C(id.cell); Tb.bec = C(id.BEC);
end
