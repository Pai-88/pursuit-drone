function drop_speed()
%DROP_SPEED  docs/record/fig/drop_speed.pdf and .png: hot-spot stress against impact speed, four attitudes.
%   Run from sim/fe_extra:   matlab -batch "drop_speed"
%   Reads work/drop_energy.json (energy method on the inertia-relief CalculiX cases) and work/drop_dyn_<case>.json
%   (dynamic model: contact on the held modes, then free flight). Per panel: the in-plane and the across-layer hot-spot
%   stress of the energy method (solid) and of the dynamic model (dashed), against the cited strength ranges: light band
%   from the low end to the central strength (first yield), darker band from the central to the high end (first
%   crack). Grey verticals: range-loss touchdown from the 0.5 m and the 1.0 m ceiling (flight simulation). Top axis:
%   the free-fall drop height of the same speed. One guard first: the first impact on the guard edge, and dotted the
%   feet that come down after the turn (planar model, no energy lost). Flat: open circles, the CalculiX direct time
%   integration of the same drop (work/drop_T_flat.json, dynamic_flat.py), when it has been run. Line labels sit
%   clear of the lines and the ceiling bars (lab_left); solid and dashed are told apart in the caption.

U = fx_util();
S = pf_style();
J = U.json('drop_energy.json');
st = J.strength_MPa;
att = {'flat', 'one_guard', 'corner', 'nose'};
dyn = {'M_flat', 'M_g1t10', 'M_corner', 'M_nose'};
names = {'flat, four feet', 'one guard first, 10 deg bank', 'corner first', 'nose first'};
ceil = [1.10 1.14; 1.42 1.47];
f = pf_figure(6.7, 5.7);
W = 0.395; Hh = 0.325;
pos = {[0.085 0.575 W Hh], [0.585 0.575 W Hh], [0.085 0.115 W Hh], [0.585 0.115 W Hh]};
xl = [0 3]; yl = [0 120];
inp1 = 0.82 * [1 1 1] + 0.18 * S.accent;
inp2 = 0.62 * [1 1 1] + 0.38 * S.accent;
acr1 = 0.90 * [1 1 1];
acr2 = 0.80 * [1 1 1];
hcm = [1 2 5 10 20 40];
for p = 1:4
    ax = pf_axes(f, pos{p});
    rows = J.curves.(att{p});
    v = [rows.v]';
    D = U.json(['drop_dyn_' dyn{p} '.json']);
    band(ax, xl, [st.across.low st.across.central], acr1);
    band(ax, xl, [st.across.central st.across.high], acr2);
    band(ax, xl, [st.inplane.low st.inplane.central], inp1);
    band(ax, xl, [st.inplane.central st.inplane.high], inp2);
    for c = 1:2
        fill(ax, [ceil(c, 1) ceil(c, 2) ceil(c, 2) ceil(c, 1)], [yl(1) yl(1) yl(2) yl(2)], S.mid, ...
            'EdgeColor', 'none', 'FaceAlpha', 0.55);
    end
    if strcmp(att{p}, 'one_guard')
        yi = [rows.inplane_guard]'; ya = [rows.across_guard]';
        plot(ax, v, [rows.inplane_feet]', ':', 'Color', S.accent, 'LineWidth', 1.1);
        plot(ax, v, [rows.across_feet]', ':', 'Color', S.ink, 'LineWidth', 1.1);
    else
        yi = [rows.inplane]'; ya = [rows.across]';
    end
    plot(ax, xl, xl * D.hot_per_mps.inplane.MPa, '--', 'Color', S.accent, 'LineWidth', 1.0);
    plot(ax, xl, xl * D.hot_per_mps.across.MPa, '--', 'Color', S.ink, 'LineWidth', 1.0);
    plot(ax, v, yi, '-', 'Color', S.accent, 'LineWidth', S.lw);
    plot(ax, v, ya, '-', 'Color', S.ink, 'LineWidth', S.lw);
    xlim(ax, xl); ylim(ax, yl);
    yticks(ax, 0:20:120);
    if mod(p, 2) == 0, yticklabels(ax, {}); end
    if p > 2, xlabel(ax, 'impact speed (m/s)'); end
    if mod(p, 2) == 1, ylabel(ax, 'hot-spot stress (MPa)'); end
    pf_label(ax, xl(2), yl(1), names{p}, S.ink, 'right', 'bottom', -4, 3);
    % drop height along the top
    ax2 = axes(f, 'Position', ax.Position, 'XAxisLocation', 'top', 'Color', 'none', 'XLim', xl, 'YTick', [], ...
        'YColor', 'none', 'Box', 'off', 'TickDir', 'out', 'FontName', S.font, 'FontSize', 7.5, 'XColor', S.dark, ...
        'LineWidth', 0.5, 'TickLength', [0.012 0.012]);
    xticks(ax2, sqrt(2 * 9.81 * hcm / 100));
    xticklabels(ax2, compose('%g', hcm));
    if p <= 2, xlabel(ax2, 'drop height (cm)', 'FontSize', S.fs); end
    if p == 1
        tf = fullfile(U.work, 'drop_T_flat.json');
        if isfile(tf)
            T = jsondecode(fileread(tf));
            vi = 0.5:0.5:2.0; va = 0.5:0.5:2.5;
            plot(ax, vi, vi * T.hot_per_mps.inplane.MPa, 'o', 'Color', S.accent, 'MarkerFaceColor', 'w', ...
                'MarkerSize', 4.5, 'LineWidth', 1.0);
            plot(ax, va, va * T.hot_per_mps.across.MPa, 'o', 'Color', S.ink, 'MarkerFaceColor', 'w', ...
                'MarkerSize', 4.5, 'LineWidth', 1.0);
        end
        lab_left(ax, v, yi, 'in-plane', S.accent, 84);
        pf_label(ax, xl(2), xl(2) * D.hot_per_mps.across.MPa, 'across', S.ink, 'left', 'middle', 3, 0);
        pf_label(ax, ceil(1, 1), 0, '0.5 m', S.dark, 'right', 'bottom', -2, 3);
        pf_label(ax, ceil(2, 2), 0, '1.0 m', S.dark, 'left', 'bottom', 2, 3);
    end
    if p == 2
        lab_left(ax, v, [rows.inplane_feet]', {'feet after', 'the turn'}, S.accent, 117);
    end
    if p == 4
        pf_label(ax, xl(2), mean([st.inplane.low st.inplane.central]), 'in-plane: yield', S.dark, 'right', 'middle', -3, 0);
        pf_label(ax, xl(2), mean([st.inplane.central st.inplane.high]), 'in-plane: crack', S.dark, 'right', 'middle', -3, 0);
        pf_label(ax, xl(2), mean([st.across.low st.across.central]), 'across: yield', S.dark, 'right', 'middle', -3, 0);
        pf_label(ax, xl(2), mean([st.across.central st.across.high]), 'across: crack', S.dark, 'right', 'middle', -3, 0);
    end
end
rec_export(f, 'drop_speed');
end


function band(ax, xl, yr, col)
fill(ax, [xl(1) xl(2) xl(2) xl(1)], [yr(1) yr(1) yr(2) yr(2)], col, 'EdgeColor', 'none');
end


function lab_left(ax, x, y, str, col, ytop)
% Label a line on its left: the text's top at ytop, its right end 3 pt clear of the line over the text's height.
% Set the axis limits first.
S = pf_style();
t = text(ax, x(1), ytop, str, 'Color', col, 'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', ...
    'FontName', S.font, 'FontSize', S.fs, 'Clipping', 'off');
e = t.Extent;                                   % [left bottom width height] in data units
xd = linspace(min(x), max(x), 4000);
yd = interp1(x(:), y(:), xd);
in = yd >= e(2) & yd <= ytop;
old = ax.Units; ax.Units = 'points'; pp = ax.Position; ax.Units = old;
t.Position = [min(xd(in)) - 3 / pp(3) * diff(ax.XLim), ytop, 0];
end
