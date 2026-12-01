function ht_fig_limits(LT, p) %#ok<INUSD>
%HT_FIG_LIMITS  docs/record/fig/heat_limits.pdf and .png
%   Every limit against its peak: hottest normal case with nominal inputs (dot; the case is named
%   at the left), Monte Carlo 5th to 95th percentile at 25 C (bar), repeated 24 A bursts
%   (diamond), the limit (tick). At the right: margin of the nominal peak, and the peak with
%   every input at its hot bound at 35 C (arithmetic stack) and as a root sum square.
S = pf_style();
f = pf_figure(6.70, 4.90);
ax = pf_axes(f, [0.335 0.085 0.415 0.79]);
n = height(LT); xl = [0 200];
short = {'motor seat PLA', 'motor seat PLA', 'magnets, N grade', 'magnets, H grade', 'winding, class F', ...
         'MOSFET junction', 'VTX', 'board MCU', 'companion chip', 'companion chip', 'cell', ...
         'canopy, saddle PLA', 'camera cradle PLA'};
sc = containers.Map({'bench', 'idle', 'hover0', 'hover20', 'hover35', 'soak25', 'bursts10'}, ...
    {'bench', 'armed idle', 'hover 0 C', 'hover 20 C', 'hover 35 C', 'hover 25 C', 'ten bursts'});
lab = cell(n, 1);
for i = 1:n
    y = i;
    plot(ax, [LT.mc_p5_C(i) LT.mc_p95_C(i)], [y y], '-', 'Color', S.light, 'LineWidth', 5);
    plot(ax, LT.limit_C(i) * [1 1], y + [-0.36 0.36], '-', 'Color', S.ink, 'LineWidth', 1.6);
    rb = LT.repeated_bursts_peak_C(i);
    plot(ax, min(rb, xl(2)), y, 'd', 'Color', S.mid, 'MarkerSize', 4.5, 'LineWidth', 0.8);
    plot(ax, LT.peak_C(i), y, 'o', 'Color', S.accent, 'MarkerFaceColor', S.accent, 'MarkerSize', 5);
    m = LT.margin_K(i);
    fmt = '%.0f'; if abs(m) < 2, fmt = '%.1f'; end
    if m >= 0, ms = sprintf([fmt ' K under'], m); mc = S.ink; else, ms = sprintf([fmt ' K over'], -m); mc = S.accent; end
    text(ax, 207, y, ms, 'Color', mc, 'FontSize', S.fs, 'VerticalAlignment', 'middle', 'Clipping', 'off');
    text(ax, 274, y, sprintf('%.0f', LT.worst_stack_C(i)), 'Color', S.dark, 'FontSize', S.fs, ...
        'VerticalAlignment', 'middle', 'HorizontalAlignment', 'right', 'Clipping', 'off');
    text(ax, 303, y, sprintf('%.0f', LT.rss_stack_C(i)), 'Color', S.dark, 'FontSize', S.fs, ...
        'VerticalAlignment', 'middle', 'HorizontalAlignment', 'right', 'Clipping', 'off');
    nm = char(LT.scenario(i)); if isKey(sc, nm), nm = sc(nm); end
    lab{i} = sprintf('%s %d C, %s', short{i}, LT.limit_C(i), nm);
end
text(ax, 207, 0.15, 'margin', 'Color', S.mid, 'FontSize', S.fs - 0.5, 'VerticalAlignment', 'bottom', 'Clipping', 'off');
text(ax, 274, 0.15, 'all hot', 'Color', S.mid, 'FontSize', S.fs - 0.5, 'VerticalAlignment', 'bottom', ...
    'HorizontalAlignment', 'right', 'Clipping', 'off');
text(ax, 303, 0.15, 'rss', 'Color', S.mid, 'FontSize', S.fs - 0.5, 'VerticalAlignment', 'bottom', ...
    'HorizontalAlignment', 'right', 'Clipping', 'off');
set(ax, 'YDir', 'reverse', 'YTick', 1:n, 'YTickLabel', lab, 'TickLength', [0 0]);
ax.YAxis.Color = 'none'; ax.YAxis.TickLabelColor = S.ink;
xlim(ax, xl); ylim(ax, [0.4 n + 0.6]); ax.XGrid = 'on';
xticks(ax, 0:40:200);
xlabel(ax, 'temperature (C)');
key = {'dot: hottest normal case, nominal inputs      bar: Monte Carlo 5 to 95 %, 25 C      tick: limit', ...
       'diamond: repeated 24 A bursts      all hot: every input at its hot bound, 35 C      rss: root sum square'};
annotation(f, 'textbox', [0.01 0.92 0.98 0.075], 'String', key, 'EdgeColor', 'none', 'Color', S.mid, ...
    'FontName', S.font, 'FontSize', S.fs - 0.5, 'Margin', 0, 'VerticalAlignment', 'bottom', ...
    'HorizontalAlignment', 'left');
ht_export(f, 'heat_limits');
end
