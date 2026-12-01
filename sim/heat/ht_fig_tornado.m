function ht_fig_tornado(TOR, p)
%HT_FIG_TORNADO  docs/record/fig/heat_tornado.pdf and .png
%   One input at a time from its low to its high value (ht_params table U), all others nominal:
%   peak of the PLA motor seat (flight and powered soak, 25 C) and of the VTX (bench, steady,
%   25 C, where it is hottest in normal use). The 12 largest swings of each; bar from the peak at
%   the low input to the peak at the high input, accent where the high input is hotter.
S = pf_style();
f = pf_figure(6.70, 6.60);
pan = {'seat', 'f', 'PLA motor seat, hover then on the floor at 25 C', p.lim.seat(1);
       'vtx', 'b', 'VTX on the bench, steady, 25 C', p.lim.vtx};
pos = {[0.43 0.565 0.53 0.38], [0.43 0.075 0.53 0.38]};
for k = 1:2
    if pan{k, 2} == 'f'
        j = find(strcmp(TOR.KF, pan{k, 1})); lo = TOR.lo(:, j); hi = TOR.hi(:, j); b0 = TOR.base_f(j);
    else
        j = find(strcmp(TOR.KB, pan{k, 1})); lo = TOR.blo(:, j); hi = TOR.bhi(:, j); b0 = TOR.base_b(j);
    end
    sw = abs(hi - lo);
    [~, o] = sort(sw, 'descend'); o = o(1:12);
    ax = pf_axes(f, pos{k});
    xlo = min([lo(o); hi(o); b0]); xhi = max([lo(o); hi(o); b0]);
    xl = [floor(xlo - 1), ceil(xhi + 1)];
    nb = numel(o);
    plot(ax, [b0 b0], [0, nb + 1], '-', 'Color', S.light, 'LineWidth', 0.7);
    if pan{k, 4} > xl(1) && pan{k, 4} < xl(2)
        plot(ax, pan{k, 4} * [1 1], [0, nb + 1], '--', 'Color', S.mid, 'LineWidth', 0.7);
        text(ax, pan{k, 4}, 0.05, sprintf('limit %d C ', pan{k, 4}), 'Color', S.mid, ...
            'VerticalAlignment', 'top', 'HorizontalAlignment', 'right', 'FontSize', S.fs - 0.5);
    end
    lab = cell(numel(o), 1);
    for i = 1:numel(o)
        u = TOR.U(o(i));
        a = lo(o(i)); c = hi(o(i));
        plot(ax, [b0 a], [i i], '-', 'Color', S.light, 'LineWidth', 6.5);
        plot(ax, [b0 c], [i i], '-', 'Color', S.accent, 'LineWidth', 6.5);
        lab{i} = strtrim(sprintf('%s, %s to %s %s', u.label, num(u.lo), num(u.hi), unit(u.unit)));
    end
    set(ax, 'YDir', 'reverse', 'YTick', 1:numel(o), 'YTickLabel', lab, 'TickLength', [0 0]);
    ax.YAxis.Color = 'none'; ax.YAxis.TickLabelColor = S.ink;
    xlim(ax, xl); ylim(ax, [0, nb + 1]); ax.XGrid = 'on';
    xlabel(ax, 'peak temperature (C)');
    text(ax, b0, nb + 0.95, sprintf(' nominal %.1f', b0), 'Color', S.mid, 'HorizontalAlignment', 'left', ...
        'VerticalAlignment', 'bottom', 'FontSize', S.fs - 0.5);
    annotation(f, 'textbox', [0.43, pos{k}(2) + pos{k}(4) + 0.012, 0.56, 0.025], 'String', ...
        'blue: that input at its high value; grey: at its low value', 'EdgeColor', 'none', 'Color', S.mid, ...
        'FontName', S.font, 'FontSize', S.fs - 0.5, 'Margin', 0, 'VerticalAlignment', 'bottom', ...
        'HorizontalAlignment', 'right');
    annotation(f, 'textbox', [0.01, pos{k}(2) + pos{k}(4) + 0.012, 0.6, 0.025], 'String', pan{k, 3}, ...
        'EdgeColor', 'none', 'Color', S.ink, 'FontName', S.font, 'FontSize', S.fs, 'Margin', 0, ...
        'VerticalAlignment', 'bottom');
end
ht_export(f, 'heat_tornado');
end

function s = num(v)
if abs(v) >= 100 || v == round(v), s = sprintf('%g', round(v, 3)); else, s = sprintf('%.3g', v); end
end

function s = unit(u)
switch u
    case {'-', 'x'}, s = '';
    case 'W/(m2 K)', s = 'W/(m^2 K)';
    case 'cm3/s', s = 'cm^3/s';
    otherwise, s = u;
end
end

function h = ha(v, b0)
if v >= b0, h = 'left'; else, h = 'right'; end
end
