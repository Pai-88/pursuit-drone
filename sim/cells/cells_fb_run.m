function Rz = cells_fb_run()
%CELLS_FB_RUN  Hover endurance of the final build on two GNB 1050 mAh 1S LiHV packs (Simscape Battery).
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "maxNumCompThreads(2); addpath('sim/cells'); cells_fb_run"
%
%   Network (Simscape): two Battery Equivalent Circuit cells, each through its own branch (pack lead and A30 pigtail,
%   mated A30, 20 A fuse, carrier copper) onto VBAT, then the shared carrier copper and the Matrix factory lead to the
%   Matrix battery pads, where a constant-power load stands for hover (motors plus avionics). Each case runs until the
%   pad voltage has passed the 3.15 V landing threshold; the throttle-cap and landing times are read from the simlog
%   as the first crossing plus the firmware's 2 s hold. Writes out_fb/cells_fb_results.csv, out_fb/cells_fb_runs.mat
%   and fig_fb/cells_fb_hover.{png,pdf}. Scripts here only set up runs and read the simlog.

C = cells_fb_inputs();
addpath(C.here);
mdl = build_model(C);

Pb = C.P_hover;
P15 = 4*C.P_motor_n15 + C.P_av;
Pmk = 4*C.P_motor_mark + C.P_av;
% id, label, soc0 at 4.35 V or 4.20 V, power, capacity factor, resistance factor
K = {
 'base',    'baseline',                                         Pb,       1.0, 1;
 'p+10',    'hover power +10 %',                                1.10*Pb,  1.0, 1;
 'p-10',    'hover power -10 %',                                0.90*Pb,  1.0, 1;
 'cap90',   'pack capacity 90 %',                               Pb,       0.9, 1;
 'r2',      'pack resistance x 2',                              Pb,       1.0, 2;
 'n15',     'motor power on the T^1.5 law from the 50 % row',   P15,      1.0, 1;
 'mark',    'motor power at the 4.2 g/W pass mark',             Pmk,      1.0, 1};
charge = {'4.35', C.soc0_435; '4.20', C.soc0_420};

Rc = {};
for k = 1:size(K,1)
    for c = 1:size(charge,1)
        r = struct('id', K{k,1}, 'label', K{k,2}, 'charge', charge{c,1});
        Rc{end+1} = orderfields(run_case(mdl, C, r, charge{c,2}, K{k,3}, K{k,4}, K{k,5})); %#ok<AGROW>
    end
end
r = struct('id', 'tbl420', 'label', 'catalogue OCV curve read at 4.20 V', 'charge', '4.20');
Rc{end+1} = orderfields(run_case(mdl, C, r, C.soc0_420_table, Pb, 1.0, 1));
for k = 2:numel(Rc)
    if ~isequal(fieldnames(Rc{k}), fieldnames(Rc{1}))
        fprintf('field mismatch in run %d: %s | %s\n', k, strjoin(fieldnames(Rc{k}).', ','), strjoin(fieldnames(Rc{1}).', ','));
    end
end
Rz = [Rc{:}];

save(fullfile(C.outdir, 'cells_fb_runs.mat'), 'Rz', 'C');
fid = fopen(fullfile(C.outdir, 'cells_fb_results.csv'), 'w');
fprintf(fid, 'id,label,charge_v,soc0,power_w,capacity_ah,r_factor,v0_pad,i0_a,t_cap_min,t_land_min,soc_cap,soc_land,i_cap_a,i_land_a,wh_to_land,charge_err_pct\n');
for i = 1:numel(Rz)
    r = Rz(i);
    fprintf(fid, '%s,"%s",%s,%.4f,%.3f,%.4f,%g,%.4f,%.3f,%.2f,%.2f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f\n', r.id, r.label, r.charge, ...
        r.soc0, r.P, r.cap, r.rf, r.v0, r.i0, r.t_cap/60, r.t_land/60, r.soc_cap, r.soc_land, r.i_cap, r.i_land, r.wh_land, r.charge_err);
end
fclose(fid);
for i = 1:numel(Rz)
    r = Rz(i);
    fprintf('%-7s %s V  P %.2f W  cap %.3f Ah  R x%g: to 3.30 V %.2f min, to 3.15 V %.2f min (SOC %.1f / %.1f %%), check %.3f %%\n', ...
        r.id, r.charge, r.P, r.cap, r.rf, r.t_cap/60, r.t_land/60, 100*r.soc_cap, 100*r.soc_land, r.charge_err);
end
plot_base(C, Rz);
end

% =====================================================================================================================
function r = run_case(mdl, C, r, soc0, P, capf, rf)
cap = C.cap_Ah*capf;
for b = {'cell1', 'cell2'}
    blk = [mdl '/' b{1}];
    set_param(blk, 'BatteryCapacity', num2str(cap, 8), 'R0', mat2str(rf*C.R0*[1 1]), 'R1', mat2str(rf*C.R1*[1 1]), ...
        'stateOfCharge', num2str(soc0, 8));
end
set_param([mdl '/load'], 'P', num2str(P, 8));
tstop = 1.25*soc0*2*cap*3600*3.75/P + 120;
set_param(mdl, 'StopTime', num2str(tstop));
out = sim(mdl, 'ReturnWorkspaceOutputs', 'on');
L = out.get('simlog');
t = L.load.v.series.time; v = L.load.v.series.values('V'); i = L.load.i.series.values('A');
s1 = L.cell1.stateOfCharge.series.values; s2 = L.cell2.stateOfCharge.series.values;
vt = L.cell1.batteryVoltage.series.values('V');
soc = (s1 + s2)/2;
r.soc0 = soc0; r.P = P; r.cap = cap; r.rf = rf;
r.t = t; r.v = v; r.i = i; r.soc = soc; r.vt = vt;
r.v0 = v(1); r.i0 = i(1);
[r.t_cap, r.soc_cap, r.i_cap] = crossing(t, v, soc, i, C.v_cap, C.hold);
[r.t_land, r.soc_land, r.i_land] = crossing(t, v, soc, i, C.v_land, C.hold);
q = cumtrapz(t, i);                                     % A s drawn by the load
e = cumtrapz(t, v.*i)/3600;                             % Wh delivered at the pads
r.wh_land = interp1(t, e, min(r.t_land, t(end)));
dq = 2*cap*3600*(soc0 - soc(end));                      % A s taken from the two cells by their state of charge
r.charge_err = 100*(q(end) - dq)/dq;                    % charge balance check, percent
end

function [tc, sc, ic] = crossing(t, v, soc, i, vth, hold)
k = find(v < vth, 1);
if isempty(k) || k == 1, tc = NaN; sc = NaN; ic = NaN; return; end
u = (vth - v(k-1))/(v(k) - v(k-1));
t1 = t(k-1) + u*(t(k) - t(k-1));
tc = t1 + hold;
sc = interp1(t, soc, min(tc, t(end))); ic = interp1(t, i, min(tc, t(end)));
end

function mdl = build_model(C)
mdl = 'cells_fb_two_packs';
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(C.modeldir, [mdl '.slx']);
if isfile(f), delete(f); end
new_system(mdl); load_system(mdl);
cellblk = sprintf('batt_lib/Cells/Battery Equivalent\nCircuit');
R = 'fl_lib/Electrical/Electrical Elements/Resistor';
G = 'fl_lib/Electrical/Electrical Elements/Electrical Reference';
add_block(sprintf('nesl_utility/Solver\nConfiguration'), [mdl '/solver'], 'Position', [40 300 90 340]);
add_block(G, [mdl '/gnd'], 'Position', [160 380 200 420]);
e = enumeration('simscape.battery.enum.cells.RCPairs'); nm = string(e);
fprintf('RCPairs members: %s\n', strjoin(nm, ', '));
j = find(contains(lower(nm), '1') | contains(lower(nm), 'one'), 1);
for b = 1:2
    blk = sprintf('%s/cell%d', mdl, b);
    add_block(cellblk, blk, 'Position', [150 60+150*(b-1) 220 120+150*(b-1)]);
    set_param(blk, 'SOCBreakpoints', mat2str(C.soc), 'OpenCircuitVoltage', mat2str(C.ocv, 6), ...
        'ResistanceSOCBreakpoints', '[0 1]', 'R0', mat2str(C.R0*[1 1]), ...
        'RCPairs', ['simscape.battery.enum.cells.RCPairs.' char(nm(j))], 'R1', mat2str(C.R1*[1 1]), ...
        'Tau1', mat2str(C.tau1*[1 1]), 'BatteryCapacity', num2str(C.cap_Ah), 'BatteryCapacity_unit', 'A*hr', ...
        'stateOfCharge_specify', 'on', 'stateOfCharge_priority', 'High', 'stateOfCharge', '1', ...
        'ThermalModel', 'simscape.battery.enum.cells.BatteryThermalModel.TemperatureIndependent');
    add_block(R, sprintf('%s/Rb%d', mdl, b), 'Position', [300 70+150*(b-1) 340 90+150*(b-1)], ...
        'R', num2str(C.R_branch, 8), 'R_unit', 'Ohm');
end
add_block(R, [mdl '/Rs'], 'Position', [420 140 460 160], 'R', num2str(C.R_shared, 8), 'R_unit', 'Ohm');
if ~isfile(fullfile(C.here, 'fbload_lib.slx'))
    here0 = pwd; cd(C.here); ssc_build('fbload'); cd(here0);
end
load_system('fbload_lib');
lb = find_system('fbload_lib', 'SearchDepth', 1, 'Type', 'Block');
add_block(lb{1}, [mdl '/load'], 'Position', [540 130 600 190]);
set_param([mdl '/load'], 'P', num2str(C.P_hover, 8), 'vmin', '1');
% wiring: cell + (LConn1) -> branch -> VBAT -> shared -> load +; cell -, load -, solver -> ground
for b = 1:2
    add_line(mdl, sprintf('cell%d/LConn1', b), sprintf('Rb%d/LConn1', b), 'autorouting', 'on');
    add_line(mdl, sprintf('Rb%d/RConn1', b), 'Rs/LConn1', 'autorouting', 'on');
    add_line(mdl, sprintf('cell%d/RConn1', b), 'gnd/LConn1', 'autorouting', 'on');
end
add_line(mdl, 'Rs/RConn1', 'load/LConn1', 'autorouting', 'on');
add_line(mdl, 'load/RConn1', 'gnd/LConn1', 'autorouting', 'on');
add_line(mdl, 'solver/RConn1', 'gnd/LConn1', 'autorouting', 'on');
% end of run: pad voltage at or below v_stop stops the simulation (after the 3.15 V landing threshold)
nb = @(lib, re) find_system(lib, 'Regexp', 'on', 'SearchDepth', 2, 'LookUnderMasks', 'all', 'Name', re);
load_system('simulink');
b1 = nb('nesl_utility', '^PS-Simulink\s*Converter$'); b2 = nb('simulink', '^Compare\s*To\s*Constant$');
b3 = nb('simulink', '^Stop\s*Simulation$');
add_block(b1{1}, [mdl '/ps2sl'], 'Position', [640 220 670 240]);
try, set_param([mdl '/ps2sl'], 'Unit', 'V'); catch, end
add_block(b2{1}, [mdl '/cmp'], 'Position', [700 215 760 245], 'relop', '<=', 'const', num2str(C.v_stop));
add_block(b3{1}, [mdl '/stop'], 'Position', [800 215 830 245]);
add_line(mdl, 'load/RConn2', 'ps2sl/LConn1', 'autorouting', 'on');
add_line(mdl, 'ps2sl/1', 'cmp/1', 'autorouting', 'on');
add_line(mdl, 'cmp/1', 'stop/1', 'autorouting', 'on');
set_param(mdl, 'SolverType', 'Variable-step', 'Solver', 'ode23t', 'MaxStep', '1', 'RelTol', '1e-5', ...
    'SimscapeLogType', 'all', 'SimscapeLogName', 'simlog', 'StopTime', '60');
save_system(mdl, f);
% polarity check: a short run must discharge the cells at a positive pad voltage
out = sim(mdl, 'ReturnWorkspaceOutputs', 'on', 'StopTime', '5');
Lg = out.get('simlog');
v = Lg.load.v.series.values('V'); s = Lg.cell1.stateOfCharge.series.values;
fprintf('polarity check: pad %.4f V, cell SOC %.6f to %.6f\n', v(end), s(1), s(end));
assert(v(end) > 3 && s(end) < s(1), 'cell port polarity is reversed');
end

function plot_base(C, Rz)
b435 = Rz(strcmp({Rz.id}, 'base') & strcmp({Rz.charge}, '4.35'));
b420 = Rz(strcmp({Rz.id}, 'base') & strcmp({Rz.charge}, '4.20'));
f = figure('Color', 'w', 'Position', [100 100 900 700]);
try, theme(f, 'light'); catch, end
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
h1 = plot(ax, b435.t/60, b435.v, '-', 'LineWidth', 1.4);
h2 = plot(ax, b420.t/60, b420.v, '-', 'LineWidth', 1.4);
plot(ax, b435.t/60, b435.vt, ':', 'Color', h1.Color, 'LineWidth', 1.0);
plot(ax, b420.t/60, b420.vt, ':', 'Color', h2.Color, 'LineWidth', 1.0);
yline(ax, C.v_cap, '--', '3.30 V throttle cap', 'LabelHorizontalAlignment', 'left');
yline(ax, C.v_land, '--', '3.15 V landing', 'LabelHorizontalAlignment', 'left');
xm = ceil(max(b435.t_land, b420.t_land)/60) + 1;
xlim(ax, [0 xm]); ylim(ax, [3.0 4.35]);
ylabel(ax, 'voltage (V)');
legend(ax, {'4.35 V charge, Matrix pads', '4.20 V charge, Matrix pads', '4.35 V charge, pack terminals', ...
    '4.20 V charge, pack terminals'}, 'Location', 'northeast');
ax2 = nexttile(tl); hold(ax2, 'on'); grid(ax2, 'on'); box(ax2, 'on');
plot(ax2, b435.t/60, 100*b435.soc, '-', 'LineWidth', 1.4);
plot(ax2, b420.t/60, 100*b420.soc, '-', 'LineWidth', 1.4);
xlim(ax2, [0 xm]); ylim(ax2, [0 100]);
xlabel(ax2, 'time in hover (min)'); ylabel(ax2, 'state of charge (%)');
legend(ax2, {'4.35 V charge', '4.20 V charge'}, 'Location', 'northeast');
base = fullfile(C.figdir, 'cells_fb_hover');
exportgraphics(f, [base '.png'], 'Resolution', 200, 'BackgroundColor', 'white');
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white');
close(f);
fprintf('wrote %s.png and .pdf\n', base);
end
