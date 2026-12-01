function th_fig_sensitivity(Sw, Sens, p)
%TH_FIG_SENSITIVITY  docs/record/fig/sim_th_sensitivity.pdf and .png
%   Left: peak cell temperature in the 7 A, 22 min case against the two most
%   influential coefficients, every other parameter nominal (25 C room).
%   Right: swing of the same peak when one coefficient at a time goes from its
%   best to its worst value.
%   Sw, Sens, p from run_thermal.m.

S = pf_style();
f = pf_figure(7.2, 3.6);

% ------------------------------------------------ peak against the top two --
ax = pf_axes(f, [0.070 0.205 0.270 0.755]);
xl = [min(Sw.v1), max(Sw.v1)];
yl = [35, 5 * ceil((max([Sw.nom(:); p.lim_cell_C]) + 3) / 5)];
patch(ax, xl([1 2 2 1]), [p.lim_pla_hdt18 p.lim_pla_hdt18 p.lim_pla_hdt045 p.lim_pla_hdt045], ...
      S.grid, 'EdgeColor', 'none');
plot(ax, xl, [p.lim_cell_C p.lim_cell_C], '--', 'Color', S.mid, 'LineWidth', 0.7);
col = {S.mid, S.accent, S.dark}; lw = [1.0, S.lw + 0.2, 1.0];
for i = [1 3 2]
    plot(ax, Sw.v1, Sw.nom(i, :), '-', 'Color', col{i}, 'LineWidth', lw(i));
end
xlim(ax, xl); ylim(ax, yl); ax.YGrid = 'on';
xlabel(ax, axis_name(Sw.f1, Sw.n1));
ylabel(ax, 'peak cell temperature (C)');
lab = cell(1, 3);
for i = 1:3, lab{i} = value_name(Sw.f2, Sw.v2(i)); end
pf_endlabels(ax, xl(2) * ones(1, 5), [Sw.nom(:, end)', mean([p.lim_pla_hdt18 p.lim_pla_hdt045]), ...
    p.lim_cell_C], [lab, {sprintf('PLA, %g to %g C', p.lim_pla_hdt18, p.lim_pla_hdt045), ...
    sprintf('cell, %g C', p.lim_cell_C)}], [col, {S.mid, S.mid}], 11);
text(ax, xl(1), yl(1), sprintf('  7 A for 22 min, %g C room', p.T_amb), 'Color', S.ink, ...
     'VerticalAlignment', 'bottom', 'FontSize', S.fs);

% --------------------------------------------------- one-at-a-time swings --
T = Sens(Sens.field ~= "T_amb", :);
n = height(T);
ax = pf_axes(f, [0.800 0.205 0.175 0.700]);
nomT = interp1(Sw.v1, Sw.nom(2, :), p.(Sw.f1));
lo = min(T.peak_cell_best_C, T.peak_cell_worst_C);
hi = max(T.peak_cell_best_C, T.peak_cell_worst_C);
xl2 = [2 * floor((min(lo) - 0.5) / 2), 2 * ceil((max(hi) + 0.5) / 2)];
plot(ax, [nomT nomT], [0.3, n + 0.7], '-', 'Color', S.light, 'LineWidth', 0.6);
for k = 1:n
    c = S.mid; if k <= 2, c = S.accent; end
    plot(ax, [lo(k) hi(k)], [k k], '-', 'Color', c, 'LineWidth', 4.0);
end
set(ax, 'YDir', 'reverse', 'YTick', 1:n, 'YTickLabel', cellstr(T.parameter), ...
    'TickLength', [0 0]);
ax.YAxis.Color = 'none'; ax.YAxis.TickLabelColor = S.ink;
xlim(ax, xl2); ylim(ax, [0.3, n + 0.7]); ax.XGrid = 'on';
xlabel(ax, 'peak cell temperature (C)');
text(ax, nomT, 0.3, sprintf('nominal, %.0f C', nomT), 'Color', S.mid, ...
     'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);

annotation(f, 'textbox', [0.070 0.006 0.6 0.05], 'String', ...
    'simulation, estimated coefficients', 'EdgeColor', 'none', 'Color', S.mid, ...
    'FontName', S.font, 'FontSize', S.fs - 0.5, 'VerticalAlignment', 'bottom', ...
    'Margin', 0);
th_export(f, 'sim_th_sensitivity');
end

function s = axis_name(field, fallback)
switch field
    case 'kR',      s = 'cell resistance multiplier';
    case 'h_out',   s = 'outside convection (W/(m^2 K))';
    case 'cp_cell', s = 'cell specific heat (J/(kg K))';
    case 'R_con',   s = 'tab and lead resistance (ohm)';
    otherwise,      s = fallback;
end
end

function s = value_name(field, v)
switch field
    case 'h_out',   s = sprintf('outside %g W/(m^2 K)', v);
    case 'kR',      s = sprintf('resistance x %g', v);
    case 'cp_cell', s = sprintf('%g J/(kg K)', v);
    case 'R_con',   s = sprintf('%.1f mOhm', v * 1e3);
    otherwise,      s = sprintf('%s %g', field, v);
end
end
