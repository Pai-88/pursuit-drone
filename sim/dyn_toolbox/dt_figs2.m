function dt_figs2()
%DT_FIGS2  Record figures of the landing screen: docs/record/fig/dyn_tb_landing_*, and the Simscape diagrams.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(fullfile(root, 'tools', 'figures'), fullfile(root, 'tools', 'figures', 'record'));
set(groot, 'DefaultFigureVisible', 'off');
q = load(fullfile(here, 'out', 'study2.mat')); R = q.R;
St = pf_style();
soles = {'tape4', 'tape5', 'tape6', 'eva5'};
names = {'4 mm tape', '5 mm tape', '6 mm tape', '5 mm EVA'};
cols = {St.mid, St.dark, St.ink, St.accent};

% ---- force against foam compression
fig = pf_figure(5.6, 3.3);
ax = pf_axes(fig, [0.10 0.15 0.70 0.81]);
for s = 1:4
    L = dt_foam_law(soles{s}, 60.3);
    k = L.foam_mm <= L.t_mm;
    plot(ax, L.foam_mm(k), L.F_N(k), '-', 'Color', cols{s}, 'LineWidth', St.lw);
    plot(ax, L.limit_mm, L.F_at_limit_N, 'o', 'Color', cols{s}, 'MarkerFaceColor', 'w', 'MarkerSize', 4.5);
end
xl = [0 5]; yl = [0 45]; xlim(ax, xl); ylim(ax, yl); ax.XGrid = 'on'; ax.YGrid = 'on';
patch(ax, xl([1 2 2 1]), [27 27 37 37], St.grid, 'EdgeColor', 'none', 'FaceAlpha', 0.7);
ax.Children = ax.Children([2:end 1]);
text(ax, 0.08, 32, '27 to 37 N, quoted frame band', 'Color', St.dark, 'VerticalAlignment', 'middle');
xlabel(ax, 'foam compression (mm)'); ylabel(ax, 'force on one foot (N)');
ye = zeros(1, 4);
for s = 1:4
    L = dt_foam_law(soles{s}, 60.3);
    ye(s) = min(interp1(L.foam_mm, L.F_N, min(xl(2), L.foam_mm(end))), yl(2) - 2);
end
pf_endlabels(ax, xl(2) * ones(1, 4), [40 36 32 24], names, cols, 10);
pf_label(ax, xl(2), yl(1), 'open circles: foam bottoms', St.dark, 'right', 'bottom', -3, 3);
rec_export(fig, 'dyn_tb_landing_law');

% ---- force against time at the range-loss touchdown
fig = pf_figure(6.4, 3.1);
ax = pf_axes(fig, [0.09 0.16 0.38 0.80]);
ax2 = pf_axes(fig, [0.57 0.16 0.27 0.80]);
for s = 1:4
    r = pick(R, soles{s}, 1.44, 0);
    t0 = min(r.t_contact_ms);
    plot(ax, r.t * 1e3 - t0, r.F(:, 1), '-', 'Color', cols{s}, 'LineWidth', St.lw);
end
xlim(ax, [0 14]); ylim(ax, [0 26]); ax.YGrid = 'on';
xlabel(ax, 'time from touchdown (ms)'); ylabel(ax, 'force on one foot (N)');
pf_label(ax, 14, 26, 'flat, 1.44 m/s', St.dark, 'right', 'top', 0, 0);
rt = pick(R, 'tape6', 1.0, 10);
t0 = min(rt.t_contact_ms);
fc = {St.accent, St.dark, St.ink, St.mid};
for i = 1:4
    plot(ax2, rt.t * 1e3 - t0, rt.F(:, i), '-', 'Color', fc{i}, 'LineWidth', 1.0);
end
xlim(ax2, [0 40]); ylim(ax2, [0 max(rt.peak_N) * 1.15]); ax2.YGrid = 'on';
xlabel(ax2, 'time from first touchdown (ms)');
pf_label(ax2, 40, max(rt.peak_N) * 1.15, '6 mm tape, 10 deg, 1.0 m/s', St.dark, 'right', 'top', 0, 0);
yy = rt.peak_N;
pf_endlabels(ax2, 40 * ones(1, 4), yy, {'foot 1', 'foot 2', 'foot 3', 'foot 4'}, fc, 9);
rec_export(fig, 'dyn_tb_landing_time');

% ---- peak foot force
fig = pf_figure(6.4, 3.1);
ax = pf_axes(fig, [0.10 0.16 0.72 0.80]);
cs = [0.5 0; 1.0 0; 1.44 0; 1.0 10];
Y = zeros(4, 4); Bm = false(4, 4);
for s = 1:4
    for k = 1:4
        r = pick(R, soles{s}, cs(k, 1), cs(k, 2));
        Y(k, s) = r.peak_foot_N; Bm(k, s) = r.bottomed_any;
    end
end
yl = [0 52];
patch(ax, [0.4 4.6 4.6 0.4], [27 27 37 37], St.grid, 'EdgeColor', 'none');
h = bar(ax, 1:4, Y, 1, 'EdgeColor', 'w');
for s = 1:4, h(s).FaceColor = cols{s}; end
xlim(ax, [0.4 4.6]); ylim(ax, yl); ax.YGrid = 'on';
set(ax, 'XTick', 1:4, 'XTickLabel', {'flat 0.5 m/s', 'flat 1.0 m/s', 'flat 1.44 m/s', '10 deg, 1.0 m/s'});
ylabel(ax, 'peak force on one foot (N)');
for s = 1:4
    x = h(s).XEndPoints;
    for k = 1:4
        lbl = sprintf('%.0f', Y(k, s)); if Bm(k, s), lbl = [lbl '*']; end %#ok<AGROW>
        text(ax, x(k), Y(k, s) + 0.5, lbl, 'Color', St.ink, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', St.fs - 1);
    end
end
pf_label(ax, 0.4, 37, '27 to 37 N, quoted frame band', St.dark, 'left', 'bottom', 3, 1);
pf_label(ax, 4.6, yl(2), '* foam bottomed', St.dark, 'right', 'top', 0, 0);
pf_endlabels(ax, 4.6 * ones(1, 4), [34 28 22 16], names, cols, 10);
rec_export(fig, 'dyn_tb_landing_peaks');

% ---- block diagrams from Simulink
load_system(fullfile(here, 'pursuit_landing.slx'));
out = fullfile(root, 'docs', 'record', 'fig');
diagram('pursuit_landing', fullfile(out, 'dyn_tb_slx_model'));
diagram('pursuit_landing/Foot 1', fullfile(out, 'dyn_tb_slx_foot'));
close_system('pursuit_landing', 0);
end

function r = pick(R, sole, v, tilt)
k = find(strcmp({R.sole}, sole) & [R.v] == v & [R.tilt_deg] == tilt & strcmp({R.tag}, 'main'), 1);
r = R(k);
end

function diagram(sys, base)
tmp = [tempname '.pdf'];
print(['-s' sys], '-dpdf', tmp);
b = '/opt/homebrew/bin/';
[st, msg] = system(sprintf('%spdfcrop --margins 8 "%s" "%s.pdf"', b, tmp, base));
assert(st == 0, '%s', msg);
[st, msg] = system(sprintf('%spdftoppm -r 300 -png -singlefile "%s.pdf" "%s"', b, base, base));
assert(st == 0, '%s', msg);
delete(tmp);
end
