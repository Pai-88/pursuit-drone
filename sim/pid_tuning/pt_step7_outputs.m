function pt_step7_outputs()
%PT_STEP7_OUTPUTS  Result tables, the proposed CLI file and the figures (docs/record/fig/pid_*.pdf and .png).
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
T = load(fullfile(S.out, 'tunes.mat'));
B = pt_bank(S, I.A);
Y = load(fullfile(S.out, 'yaw.mat'));
Sm = load(fullfile(S.out, 'simulink_results.mat'));
def = pt_default_tune(S);
Rd = pt_eval(S, B, def); Rf = pt_eval(S, B, T.first);
C = lag_curves(S, B, def, T);
write_results(S, B, def, T, Rd, Rf);
pt_write_cli(S, T, Y.Y);
fig_margins(S, B, C);
fig_disk(S, B, C);
fig_loop(S, B, def, T);
fig_time(S, Sm);
fig_noise(S, Sm);
fig_inertia(S, I.A);
for t = [{T.first}, T.table]       % the CLI file's commented option angle_p_gain 100, not proposed
    u = t{1}; u.level = 100;
    if isfield(u, 'lag_ms'), tm = round(B.tau * 1e3) >= u.lag_ms(1) & round(B.tau * 1e3) <= u.lag_ms(2); else, tm = true(size(B.tau)); end
    Rl = pt_eval(S, B, u, struct('tau', tm));
    fprintf('%s with angle_p_gain 100: %d of %d pass, worst attitude PM %.1f GM %.1f\n', u.name, Rl.n_pass, Rl.n, Rl.worst(3), Rl.worst(4));
end
fprintf('outputs written\n');
end

function C = lag_curves(S, B, def, T)
n = numel(B.tau);
names = {'def', 'first', 'table'};
for j = 1:3
    W = zeros(n, 9);
    for k = 1:n
        sel = struct('tau', B.tau == B.tau(k));
        switch names{j}
            case 'def', t = def;
            case 'first', t = T.first;
            case 'table', t = row(T, B.tau(k) * 1e3);
        end
        R = pt_eval(S, B, t, sel);
        W(k, :) = [R.worst(1:2) R.worst(4) R.worst(5:8) 100 * R.n_pass / R.n 100 * R.n_pass_disk / R.n];
    end
    C.(names{j}) = W;
end
end

function t = row(T, ms)
for k = 1:numel(T.table)
    if ms >= T.table{k}.lag_ms(1) && ms <= T.table{k}.lag_ms(2), t = T.table{k}; return; end
end
t = T.table{end};
end

function write_results(S, B, def, T, Rd, Rf)
fid = fopen(fullfile(S.out, 'results_table.csv'), 'w');
fprintf(fid, 'tune,band_ms,roll_PID,pitch_PID,corners,pass,disk_pass,stable,rate_PM,rate_GM,att_GM,disk_GM,disk_PM,fc_low_Hz,fc_high_Hz\n');
line(fid, 'Default', '10 to 60', def, Rd);
line(fid, 'One tune, largest set', '10 to 60', T.single, pt_eval(S, B, T.single));
line(fid, 'First-hover', '10 to 60', T.first, Rf);
line(fid, 'First-hover', '20 to 60', T.first, pt_eval(S, B, T.first, struct('tau', round(B.tau * 1e3) >= 20)));
line(fid, 'First-hover', '20 to 55', T.first, pt_eval(S, Bsub(B), T.first));
for k = 1:numel(T.table)
    t = T.table{k};
    tm = round(B.tau * 1e3) >= t.lag_ms(1) & round(B.tau * 1e3) <= t.lag_ms(2);
    line(fid, t.name, sprintf('%g to %g', t.lag_ms), t, pt_eval(S, B, t, struct('tau', tm)));
end
fclose(fid);
end

function Bq = Bsub(B)
Bq = B; Bq.tau = (20:5:55) * 1e-3;
end

function line(fid, name, band, t, R)
fprintf(fid, '%s,%s,%d/%d/%d,%d/%d/%d,%d,%d,%d,%d,%.1f,%.2f,%.2f,%.2f,%.1f,%.1f,%.1f\n', name, band, t.roll, t.pitch, R.n, R.n_pass, R.n_pass_disk, ...
    nnz(R.stable), R.worst(1), R.worst(2), R.worst(4), min(R.worst([5 7])), min(R.worst([6 8])), min(R.fc), max(R.fc));
end

function f = newfig(w, h)
f = figure('Visible', 'off', 'Theme', 'light', 'Color', 'w', 'Units', 'centimeters', 'Position', [2 2 w h]);
end

function savefig_(S, f, name)
exportgraphics(f, fullfile(S.fig, [name '.pdf']), 'ContentType', 'vector');
exportgraphics(f, fullfile(S.fig, [name '.png']), 'Resolution', 200);
close(f);
end

function style(ax, xl, yl)
grid(ax, 'on'); box(ax, 'on');
xlabel(ax, xl); ylabel(ax, yl);
set(ax, 'FontSize', 9);
end

function fig_margins(S, B, C)
f = newfig(17, 11); tiledlayout(f, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
x = B.tau * 1e3;
cols = {[0.2 0.2 0.2], [0 0.447 0.741], [0.85 0.325 0.098]};
lab = {'Default', 'First-hover tune', 'Table row for the measured lag'};
items = {1, 'Worst rate phase margin, deg', 45; 2, 'Worst rate gain margin, dB', 6; 3, 'Worst attitude gain margin, dB', 6; 8, 'Corners meeting 45 deg and 6 dB, %', []};
for k = 1:4
    ax = nexttile; hold(ax, 'on');
    v = {C.def(:, items{k, 1}), C.first(:, items{k, 1}), C.table(:, items{k, 1})};
    for j = 1:3, plot(ax, x, v{j}, '-o', 'Color', cols{j}, 'LineWidth', 1.3, 'MarkerSize', 4); end
    if ~isempty(items{k, 3}), yline(ax, items{k, 3}, 'k--', 'limit'); end
    style(ax, 'Motor lag, ms', items{k, 2});
    if k == 1, legend(ax, lab, 'Location', 'southwest', 'FontSize', 7); end
end
savefig_(S, f, 'pid_margins_vs_lag');
end

function fig_disk(S, B, C)
f = newfig(17, 6.5); tiledlayout(f, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
x = B.tau * 1e3;
cols = {[0.2 0.2 0.2], [0 0.447 0.741], [0.85 0.325 0.098]};
lab = {'Default', 'First-hover tune', 'Table row for the measured lag'};
ax = nexttile; hold(ax, 'on');
plot(ax, x, min(C.def(:, [4 6]), [], 2), '-o', 'Color', cols{1}, 'LineWidth', 1.3, 'MarkerSize', 4);
plot(ax, x, min(C.first(:, [4 6]), [], 2), '-o', 'Color', cols{2}, 'LineWidth', 1.3, 'MarkerSize', 4);
plot(ax, x, min(C.table(:, [4 6]), [], 2), '-o', 'Color', cols{3}, 'LineWidth', 1.3, 'MarkerSize', 4);
yline(ax, 6, 'k--', 'limit'); style(ax, 'Motor lag, ms', 'Worst disk gain margin, dB');
legend(ax, lab, 'Location', 'southwest', 'FontSize', 7);
ax = nexttile; hold(ax, 'on');
plot(ax, x, min(C.def(:, [5 7]), [], 2), '-o', 'Color', cols{1}, 'LineWidth', 1.3, 'MarkerSize', 4);
plot(ax, x, min(C.first(:, [5 7]), [], 2), '-o', 'Color', cols{2}, 'LineWidth', 1.3, 'MarkerSize', 4);
plot(ax, x, min(C.table(:, [5 7]), [], 2), '-o', 'Color', cols{3}, 'LineWidth', 1.3, 'MarkerSize', 4);
yline(ax, 45, 'k--', 'limit'); style(ax, 'Motor lag, ms', 'Worst disk phase margin, deg');
savefig_(S, f, 'pid_disk_margins');
end

function fig_loop(S, B, def, T)
f = newfig(17, 11); tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
fq = logspace(log10(1), log10(600), 1500)';
[La, ~] = pt_lti(S, B, def, 0.030); [Lb, ~] = pt_lti(S, B, T.first, 0.030);
ha = squeeze(freqresp(La, 2 * pi * fq)); hb = squeeze(freqresp(Lb, 2 * pi * fq));
ax = nexttile; hold(ax, 'on');
semilogx(ax, fq, 20 * log10(abs(ha)), 'Color', [0.2 0.2 0.2], 'LineWidth', 1.2);
semilogx(ax, fq, 20 * log10(abs(hb)), 'Color', [0 0.447 0.741], 'LineWidth', 1.2);
yline(ax, 0, 'k:'); xline(ax, 117.8, 'r:'); xline(ax, 128, 'r:');
set(ax, 'XScale', 'log'); xlim(ax, [1 600]); style(ax, 'Frequency, Hz', 'Rate loop gain, dB');
legend(ax, 'Default', 'First-hover tune', 'Location', 'southwest', 'FontSize', 7);
title(ax, 'Two packs, roll, curve a, motor lag 30 ms', 'FontWeight', 'normal', 'FontSize', 9);
ax = nexttile; hold(ax, 'on');
semilogx(ax, fq, unwrap(angle(ha)) * 180 / pi, 'Color', [0.2 0.2 0.2], 'LineWidth', 1.2);
semilogx(ax, fq, unwrap(angle(hb)) * 180 / pi, 'Color', [0 0.447 0.741], 'LineWidth', 1.2);
yline(ax, -180, 'k:'); xline(ax, 117.8, 'r:'); xline(ax, 128, 'r:');
set(ax, 'XScale', 'log'); xlim(ax, [1 600]); style(ax, 'Frequency, Hz', 'Phase, deg');
savefig_(S, f, 'pid_open_loop');
end

function fig_time(S, Sm)
tr = Sm.traces;
f = newfig(17, 13); tiledlayout(f, 3, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
names = {'step', '10 deg command'; 'gust', '3 mN m gust for 0.25 s'; 'sat', '25 deg command and gust, 2 % motor headroom'};
for k = 1:3
    q = tr.(names{k, 1});
    ax = nexttile; hold(ax, 'on');
    plot(ax, q.t, q.cmd(:), 'k:'); plot(ax, q.t, q.attA(:), 'Color', [0.2 0.2 0.2]); plot(ax, q.t, q.attB(:), 'Color', [0 0.447 0.741]);
    xlim(ax, [0.8 3.5]); style(ax, 'Time, s', 'Attitude, deg'); title(ax, names{k, 2}, 'FontWeight', 'normal', 'FontSize', 9);
    if k == 1, legend(ax, 'Command', 'Default', 'First-hover tune', 'Location', 'southeast', 'FontSize', 7); end
    ax = nexttile; hold(ax, 'on');
    plot(ax, q.t, q.mixA(:), 'Color', [0.2 0.2 0.2]); plot(ax, q.t, q.mixB(:), 'Color', [0 0.447 0.741]);
    xlim(ax, [0.8 3.5]); style(ax, 'Time, s', 'PID sum');
end
savefig_(S, f, 'pid_time_response');
end

function fig_noise(S, Sm)
R = Sm.Res;
q = strcmp({R.scen}, 'noise');
R = R(q);
lags = unique([R.lag_ms]);
v = zeros(numel(lags), 3);
for k = 1:numel(lags)
    a = R([R.lag_ms] == lags(k) & strcmp({R.tune}, 'first'));
    b = R([R.lag_ms] == lags(k) & strcmp({R.tune}, 'table'));
    v(k, :) = [a.A.noise_pct a.B.noise_pct b.B.noise_pct];
end
f = newfig(12, 7);
ax = axes(f); bar(ax, categorical(string(lags) + " ms", string(lags) + " ms"), v);
style(ax, 'Motor lag', 'Motor command noise, % rms');
legend(ax, 'Default', 'First-hover tune', 'Table row for that lag', 'Location', 'northwest', 'FontSize', 7);
savefig_(S, f, 'pid_motor_noise');
end

function fig_inertia(S, A)
g = A.case(1).groups;
names = strrep({g.name}, 'vision (camera, MaixCAM, range)', 'vision');
names = strrep(names, 'wiring, strap and small parts', 'wiring, small parts');
vals = [[g.Ixx]; [g.Iyy]]' * 1e5;
f = newfig(14, 7.5);
ax = axes(f);
bar(ax, categorical(names, names), vals);
style(ax, '', 'Inertia, 10^{-5} kg m^2');
legend(ax, 'Roll, Ixx', 'Pitch, Iyy', 'Location', 'northeast', 'FontSize', 7);
savefig_(S, f, 'pid_inertia_breakdown');
end
