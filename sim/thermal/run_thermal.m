% RUN_THERMAL  18650 cell, PLA saddle and PLA canopy temperatures over a flight.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/thermal/run_thermal.m')"
%
% Lumped thermal network (th_network.m) solved for four load cases and three
% parameter bounds, with checks, a one-at-a-time sensitivity, a two-parameter
% sweep, the design changes and a free-air cross-check. Writes the CSV tables
% in sim/thermal/out/ and the two charts in docs/record/fig/. About 30 s.
% Nothing here is a measurement: every coefficient is a data sheet value, a
% calculation from one, or an estimate (th_params.m, README.md).

here = fileparts(mfilename('fullpath'));
addpath(here);
addpath(fullfile(th_root(), 'tools', 'figures'));
outdir = fullfile(here, 'out');
if ~exist(outdir, 'dir'), mkdir(outdir); end

cases  = {'hover', 'manoeuvre', 'bursts', 'swap'};
labels = {'7 A for 22 min', '8.4 A for 18 min', ...
          '7 A for 22 min, ten 24 A bursts of 2 s', ...
          'two 7 A flights, 10 min swap'};
bounds = {'best', 'nominal', 'worst'};
SIG = 5.670374e-8; R_SPEC = 0.017;              % ohm, data sheet DC impedance at 50 % SOC

% ============================================================ 1. base cases ==
R = cell(numel(cases), numel(bounds));
for c = 1:numel(cases)
    for b = 1:numel(bounds)
        R{c, b} = th_run(th_params(bounds{b}), th_cases(cases{c}));
    end
end

% ================================================================ 2. checks ==
% (a) energy balance: heat in = heat stored + heat to the room, within 1 %
% (b) the hand bounds bracket the simulated rise at the first landing:
%     upper  adiabatic, cell alone:   E / (m cp)
%     lower  bare cell in the same outside flow, one node:
%            (P / G) (1 - exp(-t G / C)),  G = (h_out + 4 sig eps T^3) A_cell
rows = {};
ok_energy = true; ok_bracket = true;
for c = 1:numel(cases)
    for b = 1:numel(bounds)
        o = R{c, b}; p = o.p; g = o.geom;
        tf = o.t_land1; E = o.adiabatic.E_flight1; C = p.m_cell * p.cp_cell;
        seg = o.seg; fl = [seg.fly]; first = 1:find(~fl, 1) - 1;
        E_hand = sum([seg(first).I].^2 .* [seg(first).dur]) * (p.kR * R_SPEC + p.R_con);
        G_bare = (p.h_out + 4 * SIG * p.eps * (p.T_amb + 273.15 + 10)^3) * (g.A_lat + g.A_end);
        rise_lo = E / tf / G_bare * (1 - exp(-tf * G_bare / C));
        clo = max(o.energy.closure, o.energy.closure_quad);
        ok_energy  = ok_energy  && clo < 0.01;
        ok_bracket = ok_bracket && o.adiabatic.sim_rise < o.adiabatic.rise ...
                                 && o.adiabatic.sim_rise > rise_lo;
        hot = max([o.Ts; o.Tkmax; o.Tgus], [], 1);         % hottest PLA against time
        k54 = find(hot >= p.lim_pla_hdt18, 1); t54 = NaN;
        if ~isempty(k54), t54 = o.t(k54) / 60; end
        Tsw = NaN; Tc2 = NaN;
        if strcmp(cases{c}, 'swap')
            ks = find(o.t == 32 * 60, 1);                 % the instant before the swap
            Tsw = max([o.Tkmax(ks), o.Ts(ks)]);           % warmest PLA the fresh cell meets
            Tc2 = max(o.Tc(o.t > 32 * 60));               % peak of the second cell
        end
        rows(end + 1, :) = {cases{c}, bounds{b}, p.T_amb, o.peak.Tc, o.peak.t_Tc / 60, ...
            o.peak.Ts, o.peak.Tk, o.peak.Tgus, o.peak.Tpla, ...
            p.lim_cell_C - o.peak.Tc, p.lim_surface_C - o.peak.Tc, ...
            p.lim_pla_hdt18 - o.peak.Tpla, p.lim_pla_hdt045 - o.peak.Tpla, ...
            E, o.adiabatic.sim_rise, o.adiabatic.rise, E_hand / C, rise_lo, ...
            100 * o.energy.closure, 100 * o.energy.closure_quad, Tsw, Tc2, t54}; %#ok<SAGROW>
    end
end
S = cell2table(rows, 'VariableNames', {'case_name', 'bound', 'T_room_C', 'peak_cell_C', ...
    't_peak_min', 'peak_saddle_C', 'peak_shell_C', 'peak_gusset_C', 'peak_pla_C', ...
    'margin_cell_60C_K', 'margin_surface_80C_K', 'margin_pla_54C_K', 'margin_pla_57C_K', ...
    'E_flight1_J', 'rise_sim_K', 'rise_adiabatic_K', 'rise_adiabatic_hand_K', ...
    'rise_bare_cell_K', 'energy_closure_pct', 'energy_closure_quad_pct', ...
    'pla_at_swap_C', 'peak_cell2_C', 't_pla_54C_min'});
writetable(S, fullfile(outdir, 'summary.csv'));

% time series, long format, one row every 30 s (the solver output is every 1 s)
ts = {};
for c = 1:numel(cases)
    for b = 1:numel(bounds)
        o = R{c, b}; k = 1:30:numel(o.t); if k(end) ~= numel(o.t), k(end + 1) = numel(o.t); end %#ok<SAGROW>
        nk = numel(k);
        ts{end + 1} = table(repmat(string(cases{c}), nk, 1), repmat(string(bounds{b}), nk, 1), ...
            o.t(k)' / 60, o.I(k)', o.Tc(k)', o.Ts(k)', o.Tkmax(k)', o.Tgus(k)', o.Ta(k)', ...
            'VariableNames', {'case_name', 'bound', 't_min', 'I_A', 'T_cell_C', 'T_saddle_C', ...
            'T_shell_max_C', 'T_gusset_C', 'T_bay_air_C'}); %#ok<SAGROW>
    end
end
writetable(vertcat(ts{:}), fullfile(outdir, 'cell_temperature.csv'));

% ===================================================== 3. one-at-a-time swing ==
% hover case, every other parameter nominal
par = {'kR',              'cell resistance';
       'h_out',           'outside convection';
       'cp_cell',         'cell specific heat';
       'R_con',           'tab and lead resistance';
       'canopy_clear_mm', 'flank clearance';
       'eps',             'emissivity';
       'f_notch',         'notch window factor';
       'P_led',           'status light power';
       'm_cell',          'cell mass';
       'h_bay',           'bay convection';
       'Vdot',            'bay air exchange';
       'dT_board',        'board temperature';
       'T_amb',           'room temperature'};
pn = th_params('nominal'); pb = th_params('best'); pw = th_params('worst');
hov = th_cases('hover');
base = R{1, 2}.peak.Tc;
sw = zeros(size(par, 1), 4);
for k = 1:size(par, 1)
    f = par{k, 1};
    q = pn; q.(f) = pb.(f); a = th_run(q, hov);
    q = pn; q.(f) = pw.(f); z = th_run(q, hov);
    sw(k, :) = [pb.(f), pw.(f), a.peak.Tc, z.peak.Tc];
end
Sens = table(string(par(:, 1)), string(par(:, 2)), sw(:, 1), sw(:, 2), sw(:, 3), sw(:, 4), ...
    sw(:, 4) - sw(:, 3), 'VariableNames', {'field', 'parameter', 'value_best', 'value_worst', ...
    'peak_cell_best_C', 'peak_cell_worst_C', 'swing_K'});
is_coeff = ~strcmp(Sens.field, 'T_amb');           % the room is an operating condition
[~, order] = sort(Sens.swing_K .* is_coeff, 'descend');
Sens = [Sens(order(is_coeff(order)), :); Sens(~is_coeff, :)];
writetable(Sens, fullfile(outdir, 'sensitivity.csv'));
top = cellstr(Sens.field(1:2));

% ============================================= 4. sweep of the two strongest ==
v1 = linspace(min(pb.(top{1}), pw.(top{1})), max(pb.(top{1}), pw.(top{1})), 14);
v2 = [pb.(top{2}), pn.(top{2}), pw.(top{2})];
Sw.nom = zeros(numel(v2), numel(v1)); Sw.worst = Sw.nom;
for i = 1:numel(v2)
    for j = 1:numel(v1)
        q = pn; q.(top{1}) = v1(j); q.(top{2}) = v2(i); o = th_run(q, hov);
        Sw.nom(i, j) = o.peak.Tc;
        q = pw; q.(top{1}) = v1(j); q.(top{2}) = v2(i); o = th_run(q, hov);
        Sw.worst(i, j) = o.peak.Tc;
    end
end
Sw.v1 = v1; Sw.v2 = v2; Sw.f1 = top{1}; Sw.f2 = top{2};
Sw.n1 = char(Sens.parameter(1)); Sw.n2 = char(Sens.parameter(2));
[a1, a2] = ndgrid(v2, v1);
writetable(table(a2(:), a1(:), Sw.nom(:), Sw.worst(:), 'VariableNames', ...
    {top{1}, top{2}, 'peak_cell_others_nominal_C', 'peak_cell_others_worst_C'}), ...
    fullfile(outdir, 'sweep.csv'));

% ======================================================== 5. design changes ==
% Each change is applied alone to the hover case at the nominal and the worst
% bound. "Hottest PLA" is the warmest of saddle contact, shell and gusset tip.
A_SUN = 0.0204 * 0.0845;                         % canopy plan area, m2 (checks_canopy.json)
win = @(q) setf(setf(q, 'window_len_mm', 10.6 + 24), 'roof_open_len_mm', 24);
awg = @(q) setf(q, 'R_con', q.R_con - 0.37 * lead_part(q));
chg = {'as designed',                              @(q) q;
       'no canopy fitted',                         @(q) setf(q, 'canopy_on', false);
       'skirt vents three times larger',           @(q) setf(setf(q, 'Vdot', 3 * q.Vdot), 'Vdot_rest', 3 * q.Vdot_rest);
       'flank windows, 24 mm more per side',       @(q) setf(q, 'window_len_mm', 10.6 + 24);
       'flank and roof windows, 24 mm per side',   win;
       '18 AWG leads inside the canopy',           awg;
       'foam pads at saddles and gusset tips',     @(q) pads(q);
       'windows, 18 AWG leads and pads together',  @(q) pads(awg(win(q)));
       'black canopy in sun, 800 W/m2',            @(q) setf(q, 'P_sun', 0.9 * 800 * A_SUN);
       'pale canopy in sun, 800 W/m2',             @(q) setf(q, 'P_sun', 0.3 * 800 * A_SUN)};
D = cell(size(chg, 1), 7);
for k = 1:size(chg, 1)
    on = th_run(chg{k, 2}(pn), hov); ow = th_run(chg{k, 2}(pw), hov);
    D(k, :) = {chg{k, 1}, on.peak.Tc, on.peak.Tpla, ow.peak.Tc, ow.peak.Tpla, ...
               on.peak.Tc - R{1, 2}.peak.Tc, ow.peak.Tc - R{1, 3}.peak.Tc};
end
Dc = cell2table(D, 'VariableNames', {'change', 'peak_cell_nominal_C', 'peak_pla_nominal_C', ...
    'peak_cell_worst_C', 'peak_pla_worst_C', 'delta_cell_nominal_K', 'delta_cell_worst_K'});
Dc.delta_pla_nominal_K = Dc.peak_pla_nominal_C - Dc.peak_pla_nominal_C(1);
Dc.delta_pla_worst_K   = Dc.peak_pla_worst_C - Dc.peak_pla_worst_C(1);
writetable(Dc, fullfile(outdir, 'design_changes.csv'));

% the same three load cases flown with no canopy
nc = {};
for c = 1:3
    for b = 1:numel(bounds)
        o = th_run(setf(th_params(bounds{b}), 'canopy_on', false), th_cases(cases{c}));
        nc(end + 1, :) = {cases{c}, bounds{b}, o.peak.Tc, o.peak.Ts, ...
            o.peak.Tc - R{c, b}.peak.Tc}; %#ok<SAGROW>
    end
end
Nc = cell2table(nc, 'VariableNames', {'case_name', 'bound', 'peak_cell_C', 'peak_saddle_C', ...
    'delta_cell_K'});
writetable(Nc, fullfile(outdir, 'no_canopy.csv'));

% hottest room in which each bound keeps the hottest PLA at 54 C and the cell at 60 C
room = zeros(numel(bounds), 2);
for b = 1:numel(bounds)
    q = th_params(bounds{b});
    f54 = @(Ta) getfield(th_run(setf(q, 'T_amb', Ta), hov), 'peak', 'Tpla') - q.lim_pla_hdt18;
    f60 = @(Ta) getfield(th_run(setf(q, 'T_amb', Ta), hov), 'peak', 'Tc') - q.lim_cell_C;     
    room(b, :) = [fzero(f54, [-20 60]), fzero(f60, [-20 60])];
end
Room = table(string(bounds'), room(:, 1), room(:, 2), 'VariableNames', ...
    {'bound', 'room_for_pla_54C', 'room_for_cell_60C'});
writetable(Room, fullfile(outdir, 'room_limit.csv'));

% predicted bench-gate trace: can temperature rise over the room, hover case
tg = [5 10 15 20 22 27 32] * 60;
Gt = table(tg' / 60, 'VariableNames', {'t_min'});
for b = 1:numel(bounds)
    o = R{1, b};
    Gt.(['rise_' bounds{b} '_K']) = interp1(o.t, o.Tc, tg)' - o.p.T_amb;
end
writetable(Gt, fullfile(outdir, 'gate_trace.csv'));
ratio_man = (R{2, 2}.peak.Tc - R{2, 2}.p.T_amb) / (R{1, 2}.peak.Tc - R{1, 2}.p.T_amb);

% strip count: twice as many shell strips, nominal hover
q = pn; q.n_flank = 2 * pn.n_flank; q.n_roof = 2 * pn.n_roof;
conv_dT = getfield(th_run(q, hov), 'peak', 'Tc') - base;

% ============================================================ 6. cross-check ==
X = th_crosscheck();
xr = cell(numel(X), 8);
for k = 1:numel(X)
    xr(k, :) = {X(k).name, X(k).I, X(k).T_room, X(k).Q_end, X(k).T_ref, ...
                X(k).T_sim(1), X(k).T_sim(2), X(k).T_sim(3)};
end
Xc = cell2table(xr, 'VariableNames', {'reference', 'I_A', 'T_room_C', 'Q_end_mAh', ...
    'T_published_C', 'T_sim_best_C', 'T_sim_nominal_C', 'T_sim_worst_C'});
writetable(Xc, fullfile(outdir, 'crosscheck.csv'));

% heat paths out of the cell at the first landing, hover case
HP = heat_paths(R(1, :), bounds);
writetable(HP, fullfile(outdir, 'heat_paths.csv'));

% ================================================================= 7. charts ==
th_fig_cell_temperature(R, labels);
th_fig_sensitivity(Sw, Sens, R{1, 2}.p);

% ================================================================= 8. report ==
fprintf('\n== peaks, C (room: best 20, nominal 25, worst 30) ==\n');
disp(S(:, {'case_name', 'bound', 'peak_cell_C', 'peak_saddle_C', 'peak_shell_C', ...
           'peak_gusset_C', 'margin_cell_60C_K', 'margin_pla_54C_K', 'margin_pla_57C_K'}));
fprintf('== checks ==\n');
disp(S(:, {'case_name', 'bound', 'rise_bare_cell_K', 'rise_sim_K', 'rise_adiabatic_K', ...
           'rise_adiabatic_hand_K', 'energy_closure_pct', 'energy_closure_quad_pct'}));
fprintf('energy balance within 1 %%: %s\n', mat2str(ok_energy));
fprintf('bare cell < simulation < adiabatic at the first landing: %s\n', mat2str(ok_bracket));
fprintf('twice the shell strips moves the nominal hover peak by %+.3f K\n', conv_dT);
fprintf('\n== minutes until the hottest PLA reaches 54 C (NaN: never) ==\n');
disp(S(:, {'case_name', 'bound', 'peak_pla_C', 't_pla_54C_min'}));
fprintf('== swap case ==\n');
disp(S(strcmp(S.case_name, 'swap'), {'bound', 'peak_cell_C', 'pla_at_swap_C', 'peak_cell2_C'}));
fprintf('== predicted gate trace: can rise over the room, hover (K) ==\n'); disp(Gt);
fprintf('rise in the 8.4 A case over rise in the hover case, nominal: %.3f\n', ratio_man);
fprintf('== one-at-a-time swing of the peak cell temperature, hover, nominal %.1f C ==\n', base);
disp(Sens);
fprintf('== design changes, hover ==\n'); disp(Dc);
fprintf('== no canopy fitted, all load cases ==\n'); disp(Nc);
fprintf('== hottest room that keeps the limits, hover ==\n'); disp(Room);
fprintf('== free-air cross-check ==\n'); disp(Xc);
fprintf('== heat paths out of the cell at landing, hover ==\n'); disp(HP);
if ~(ok_energy && ok_bracket)
    error('run_thermal:check', 'a check failed: see the tables above');
end

% ============================================================================
function q = setf(q, f, v)
q.(f) = v;
end

function r = lead_part(q)
% 20 AWG lead share of R_con for the bound in hand: 2.8, 3.9 or 5.0 mOhm
% (th_params.m). 18 AWG has 0.63 of the resistance, so 0.37 of this is saved.
r = interp1([4.4 6.6 11.0], [2.8 3.9 5.0], q.R_con * 1e3) * 1e-3;
end

function q = pads(q)
% 1 mm closed-cell silicone foam (0.06 W/(m K), est) between the can and the
% PLA at both saddles and under each gusset tip. Gusset: 1 x 1 mm pad adds
% 16700 K/W in front of the web: f = (2500 + 16700) / (16800 + 16700).
q.pad_t = [q.pad_t, 1.0e-3]; q.pad_k = [q.pad_k, 0.06];
q.f_gus = (2500 + 16700) / (16800 + 16700);
end

function HP = heat_paths(Rrow, bounds)
% Where the cell heat goes at the first landing (W), for each bound.
names = {'shell strips'; 'strap notch windows'; 'end domes'; 'bay air'; ...
         'saddles'; 'board (negative: board heats the cell)'; 'frame plate'; ...
         'stored in the cell'; 'made in the cell node'};
V = zeros(numel(names), numel(Rrow));
for b = 1:numel(Rrow)
    o = Rrow{b}; net = o.net; p = o.p; n = net.n;
    k = find(o.t == o.t_land1, 1);
    Tx = [o.Tc(k); o.Tk(:, k); o.Td(k); o.Ta(k); o.Ts(k); o.Tf(k); p.T_amb; o.Tboard(k)] + 273.15;
    L = net.link(1);
    q = L.G .* (Tx(L.i) - Tx(L.j)) + L.K .* (Tx(L.i).^4 - Tx(L.j).^4);
    fromc = L.i == net.ic;
    V(1, b) = sum(q(fromc & ismember(L.j, net.ik)));
    V(2, b) = sum(q(fromc & L.j == net.iamb));
    V(3, b) = sum(q(fromc & L.j == net.id));
    V(4, b) = sum(q(fromc & L.j == net.ia));
    V(5, b) = sum(q(fromc & L.j == net.is));
    V(6, b) = sum(q(fromc & L.j == net.ibrd));
    V(7, b) = sum(q(fromc & L.j == net.iff));
    Q = o.Q_mAh(k);
    V(9, b) = o.I(k)^2 * (p.kR * p30b_polarisation(Q) + p.R_con) + p.P_led * p.led_to_cell;
    V(8, b) = V(9, b) - sum(V(1:7, b));
    assert(n == numel(Tx) - 2);
end
HP = array2table(V, 'VariableNames', strcat('W_', bounds));
HP = addvars(HP, string(names), 'Before', 1, 'NewVariableNames', 'path');
end
