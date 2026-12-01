function drop_ladder()
%DROP_LADDER  docs/record/fig/drop_ladder.pdf and .png: the drop ladder for a spare frame, with the predicted heights.
%   Run from sim/fe_extra:   matlab -batch "drop_ladder"
%   Reads work/ladder.json (prep_ladder.py). One row per block of the plan, in the order flown; dots are the planned
%   drop heights (the ladder stops at the first crack); the bar is the predicted range on that surface: light from
%   first yield to first crack, dark from first crack to crack near certain. Grey verticals: the drop height that
%   matches a range-loss touchdown from the 0.5 m and the 1.0 m ceiling (flight simulation).

U = fx_util();
S = pf_style();
L = U.json('ladder.json');
P = L.plan;
n = numel(P);
f = pf_figure(6.7, 3.7);
ax = pf_axes(f, [0.30 0.14 0.66 0.70]);
set(ax, 'XScale', 'log');
xl = [0.2 40]; yl = [0.12 n + 0.6];
row = (n:-1:1)';
c05 = L.ceiling_cm.x0_5M; c10 = L.ceiling_cm.x1_0M;
fill(ax, [c05(1) c05(2) c05(2) c05(1)], [yl(1) yl(1) yl(2) yl(2)], S.mid, 'EdgeColor', 'none', 'FaceAlpha', 0.35);
fill(ax, [c10(1) c10(2) c10(2) c10(1)], [yl(1) yl(1) yl(2) yl(2)], S.mid, 'EdgeColor', 'none', 'FaceAlpha', 0.35);
light = 0.70 * [1 1 1] + 0.30 * S.accent;
for i = 1:n
    p = P(i);
    y = row(i);
    pr = p.predicted_yield_crack_certain_cm;
    fill(ax, [pr(1) pr(2) pr(2) pr(1)], y + 0.22 * [-1 -1 1 1], light, 'EdgeColor', 'none');
    fill(ax, [pr(2) pr(3) pr(3) pr(2)], y + 0.22 * [-1 -1 1 1], S.accent, 'EdgeColor', 'none', 'FaceAlpha', 0.85);
    h = p.heights_cm(:);
    [hu, ~, ic] = unique(h);
    for k = 1:numel(hu)
        m = sum(ic == k);
        yy = y + 0.12 * ((1:m) - (m + 1) / 2);
        plot(ax, hu(k) * ones(1, m), yy, 'o', 'Color', S.ink, 'MarkerFaceColor', S.ink, 'MarkerSize', 3);
    end
end
xlim(ax, xl); ylim(ax, yl);
ax.XGrid = 'on'; ax.XMinorGrid = 'off';
xticks(ax, [0.25 0.5 1 2 5 10 20]);
xticklabels(ax, {'0.25', '0.5', '1', '2', '5', '10', '20'});
xlabel(ax, 'drop height, lowest point to floor (cm)');
labels = cell(n, 1);
for i = 1:n
    labels{i} = sprintf('%s  %s, %s', P(i).code, P(i).surface, P(i).attitude);
end
rec_rowlabels(ax, row, labels, repmat({S.ink}, n, 1));
pf_label(ax, c05(1), yl(1), '0.5 m ceiling', S.dark, 'right', 'bottom', -2, 2);
pf_label(ax, c10(2), yl(1), '1.0 m ceiling', S.dark, 'left', 'bottom', 2, 2);
% impact speed along the top
ax2 = axes(f, 'Position', ax.Position, 'XAxisLocation', 'top', 'YAxisLocation', 'right', 'Color', 'none', ...
    'XScale', 'log', 'XLim', xl, 'YTick', [], 'YColor', 'none', 'Box', 'off', 'TickDir', 'out', ...
    'FontName', S.font, 'FontSize', S.fs, 'XColor', S.ink, 'LineWidth', 0.6, 'TickLength', [0.012 0.012]);
vt = [0.25 0.5 1 1.5 2];
xticks(ax2, vt .^ 2 / (2 * 9.81) * 100);
xticklabels(ax2, compose('%g', vt));
xlabel(ax2, 'impact speed (m/s)');
rec_export(f, 'drop_ladder');
end
