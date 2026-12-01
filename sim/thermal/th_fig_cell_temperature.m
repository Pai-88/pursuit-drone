function th_fig_cell_temperature(R, labels)
%TH_FIG_CELL_TEMPERATURE  docs/record/fig/sim_th_cell_temperature.pdf and .png
%   Cell surface temperature against time for the four load cases, each at the
%   best, nominal and worst parameter bound, with the limits drawn in. Each
%   panel runs to the last landing; the 10 min on the ground after it is in
%   sim/thermal/out/cell_temperature.csv.
%   R, labels from run_thermal.m.
%   House style: tools/figures/pf_*.m.

S = pf_style();
p = R{1, 2}.p;
col = {S.mid, S.accent, S.dark};                 % best, nominal, worst
lw  = [1.0, S.lw + 0.2, 1.0];
name = {'best', 'nominal', 'worst'};

tmax = 0;
for c = 1:size(R, 1), for b = 1:3, tmax = max(tmax, max(R{c, b}.Tc)); end, end
yl = [15, 5 * ceil((tmax + 4) / 5)];

f = pf_figure(7.2, 6.0);
pos = {[0.070 0.585 0.300 0.385], [0.560 0.585 0.300 0.385], ...
       [0.070 0.105 0.300 0.385], [0.560 0.105 0.300 0.385]};
for c = 1:4
    ax = pf_axes(f, pos{c});
    o = R{c, 2};
    kend = find(o.fly, 1, 'last');               % last sample in flight
    xl = [0, o.t(kend) / 60];
    is_swap = any([o.seg.swap]);
    % limits: PLA heat deflection band, cell discharge range, can surface limit
    patch(ax, xl([1 2 2 1]), [p.lim_pla_hdt18 p.lim_pla_hdt18 p.lim_pla_hdt045 p.lim_pla_hdt045], ...
          S.grid, 'EdgeColor', 'none');
    plot(ax, xl, [p.lim_cell_C p.lim_cell_C], '--', 'Color', S.mid, 'LineWidth', 0.7);
    show80 = yl(2) > p.lim_surface_C;
    if show80
        plot(ax, xl, [p.lim_surface_C p.lim_surface_C], ':', 'Color', S.mid, 'LineWidth', 0.9);
    end
    if is_swap                                    % landing and swap, kept clear of the caption
        plot(ax, [22 22], [yl(1), yl(2) - 9], ':', 'Color', S.light, 'LineWidth', 0.8);
        plot(ax, [32 32], [yl(1), yl(2) - 9], ':', 'Color', S.light, 'LineWidth', 0.8);
    end
    yend = zeros(1, 3);
    for b = [1 3 2]                               % nominal drawn last, on top
        r = R{c, b}; k = 1:kend; t = r.t(k) / 60; T = r.Tc(k);
        if is_swap                                % break the line where the cell is changed
            j = find(r.t > 32 * 60, 1); t = [t(1:j-1), NaN, t(j:end)]; T = [T(1:j-1), NaN, T(j:end)];
        end
        plot(ax, t, T, '-', 'Color', col{b}, 'LineWidth', lw(b));
        yend(b) = r.Tc(kend);
    end
    xlim(ax, xl); ylim(ax, yl);
    ax.YGrid = 'on';
    if c > 2, xlabel(ax, 'time (min)'); end
    if mod(c, 2) == 1, ylabel(ax, 'cell surface temperature (C)'); end
    text(ax, xl(1), yl(2), ['  ' labels{c}], 'Color', S.ink, 'VerticalAlignment', 'top', ...
         'FontSize', S.fs);
    if is_swap
        pf_label(ax, 22, yl(1), 'landing', S.mid, 'right', 'bottom', -3, 2);
        pf_label(ax, 32, yl(1), 'fresh cell', S.mid, 'left', 'bottom', 3, 2);
    end
    % series and limits labelled at the right edge
    ylab = [yend, mean([p.lim_pla_hdt18 p.lim_pla_hdt045]), p.lim_cell_C];
    slab = {sprintf('%s, %.0f C', name{1}, yend(1)), sprintf('%s, %.0f C', name{2}, yend(2)), ...
            sprintf('%s, %.0f C', name{3}, yend(3)), ...
            sprintf('PLA, %g to %g C', p.lim_pla_hdt18, p.lim_pla_hdt045), ...
            sprintf('cell, %g C', p.lim_cell_C)};
    clab = [col, {S.mid, S.mid}];
    if show80
        ylab(end + 1) = p.lim_surface_C; slab{end + 1} = sprintf('can max, %g C', p.lim_surface_C); %#ok<AGROW>
        clab{end + 1} = S.mid; %#ok<AGROW>
    end
    pf_endlabels(ax, xl(2) * ones(size(ylab)), ylab, slab, clab, 10.5);
end
annotation(f, 'textbox', [0.070 0.004 0.6 0.03], 'String', ...
    'simulation, estimated coefficients', 'EdgeColor', 'none', 'Color', S.mid, ...
    'FontName', S.font, 'FontSize', S.fs - 0.5, 'VerticalAlignment', 'bottom', ...
    'Margin', 0);
th_export(f, 'sim_th_cell_temperature');
end
