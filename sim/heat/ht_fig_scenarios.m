function ht_fig_scenarios(R, names, p)
%HT_FIG_SCENARIOS  docs/record/fig/heat_scenarios.pdf and .png
%   Temperatures against time for the bench, armed idle, hover at 0, 20 and 35 C, the flight and
%   powered soak at 25 C, ten 24 A bursts and repeated 24 A bursts. Nominal inputs.
%   House style: tools/figures/pf_*.m (Avenir 8.5 pt, accent and greys, labels at line ends).
S = pf_style();
f = pf_figure(6.70, 7.75);
P = {'bench',    'bench, props off, still air',   {'vtx', 'pcb', 'esp', 'camera', 'cell'};
     'idle',     'armed idle on the floor',       {'vtx', 'pcb', 'esp', 'camera', 'cell'};
     'hover0',   'hover at 0 C, then on the floor', {'seat', 'winding', 'fet', 'vtx', 'cell'};
     'hover20',  'hover at 20 C, then on the floor', {'seat', 'winding', 'fet', 'vtx', 'cell'};
     'hover35',  'hover at 35 C, then on the floor', {'seat', 'winding', 'fet', 'vtx', 'cell'};
     'soak25',   'hover at 25 C, then on the floor', {'seat', 'winding', 'fet', 'vtx', 'cell'};
     'bursts10', 'ten 24 A bursts, one every 2 min', {'seat', 'winding', 'fet', 'vtx', 'cell'};
     'bursts',   '24 A for 2 s in every 10 s, 5 min', {'seat', 'winding', 'fet', 'vtx', 'cell'}};
lab = struct('seat', 'PLA seat', 'winding', 'winding', 'fet', 'MOSFET', 'vtx', 'VTX', 'cell', 'cell', ...
             'pcb', 'board', 'esp', 'companion', 'camera', 'camera');
col = struct('seat', S.accent, 'winding', S.dark, 'fet', S.ink, 'vtx', S.mid, 'cell', S.mid, ...
             'pcb', S.dark, 'esp', S.ink, 'camera', S.mid);
sty = struct('seat', '-', 'winding', '-', 'fet', '-.', 'vtx', '-', 'cell', '--', 'pcb', '--', 'esp', ':', 'camera', ':');
lw  = struct('seat', 1.6, 'winding', 1.0, 'fet', 0.8, 'vtx', 1.0, 'cell', 1.0, 'pcb', 1.0, 'esp', 1.1, 'camera', 1.1);
x0 = [0.075, 0.575]; w = 0.255; h = 0.185; y0 = [0.790, 0.545, 0.300, 0.058];
for k = 1:size(P, 1)
    o = R{strcmp(names, P{k, 1})};
    c = 1 + mod(k - 1, 2); r = ceil(k / 2);
    ax = pf_axes(f, [x0(c), y0(r), w, h]);
    t = o.t / 60;
    keys = P{k, 3};
    ymax = 0;
    for j = 1:numel(keys), ymax = max(ymax, max(o.key.s.(keys{j}))); end
    ymin = min(cellfun(@(q) min(o.key.s.(q)), keys));
    yl1 = 10 * floor((ymin - 2) / 10);
    yl = [yl1, 10 * ceil((yl1 + (ymax - yl1) / 0.80) / 10)];   % top fifth kept for the case label
    xl = [0, t(end)];
    patch(ax, xl([1 2 2 1]), [p.lim.seat(1) p.lim.seat(1) p.lim.seat(2) p.lim.seat(2)], S.grid, 'EdgeColor', 'none');
    if ~isnan(o.t_land)
        tl = o.t_land / 60;
        plot(ax, [tl tl], [yl(1), yl(1) + 0.88 * diff(yl)], ':', 'Color', S.light, 'LineWidth', 0.8);   % stops under the case label
    end
    ye = zeros(1, numel(keys));
    for j = numel(keys):-1:1
        q = keys{j};
        plot(ax, t, o.key.s.(q), sty.(q), 'Color', col.(q), 'LineWidth', lw.(q));
        ye(j) = o.key.s.(q)(end);
    end
    xlim(ax, xl); ylim(ax, yl); ax.YGrid = 'on';
    nice_ticks(ax, xl);
    if r == 4, xlabel(ax, 'time (min)'); end
    if c == 1, ylabel(ax, 'temperature (C)'); end
    text(ax, xl(1), yl(2), ['  ' P{k, 2}], 'Color', S.ink, 'VerticalAlignment', 'top', 'FontSize', S.fs);
    labs = cellfun(@(q) sprintf('%s, peak %.0f', lab.(q), max(o.key.s.(q))), keys, 'UniformOutput', false);
    cl = cellfun(@(q) col.(q), keys, 'UniformOutput', false);
    pf_endlabels(ax, xl(2) * ones(1, numel(keys) + 1), [ye, mean(p.lim.seat)], ...
        [labs, {'PLA 55 to 60'}], [cl, {S.mid}], 9.5);
    if ~isnan(o.t_land)
        pf_label(ax, tl, yl(1) + 0.845 * diff(yl), 'landing', S.mid, 'left', 'middle', 2, 0);   % above the data, below the case label
    end
end
ht_export(f, 'heat_scenarios');
end

function nice_ticks(ax, xl)
span = xl(2) - xl(1);
st = [1 2 5 10 15 20 30 60];
s = st(find(span ./ st <= 6, 1));
if isempty(s), s = 60; end
xticks(ax, 0:s:xl(2));
end
