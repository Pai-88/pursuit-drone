function ht_fig_montecarlo(MC, TOR, p)
%HT_FIG_MONTECARLO  docs/record/fig/heat_montecarlo.pdf and .png
%   Distribution of peak temperatures over the Monte Carlo draws (triangular inputs, ht_mc):
%   the flight to the landing threshold and 30 min powered soak at 25 C, and the bench at steady
%   state (VTX panel). Each panel: histogram, the nominal run (thin line), the limit (dashed),
%   the 5th, 50th and 95th percentiles and the share of draws over the limit.
S = pf_style();
f = pf_figure(6.70, 6.10);
P = {'F', 'seat', 'PLA motor seat', p.lim.seat(1);
     'F', 'winding', 'winding', p.lim.enamel(1);
     'F', 'magnets', 'magnets', p.lim.magnet(1);
     'F', 'fet', 'MOSFET junction', p.lim.fet;
     'F', 'pcb', 'flight board', p.lim.pcb;
     'F', 'vtx', 'VTX in flight', p.lim.vtx;
     'B', 'vtx', 'VTX on the bench', p.lim.vtx;
     'F', 'esp', 'companion chip', p.lim.esp(1);
     'F', 'cell', 'cell', p.lim.cell};
w = 0.255; h = 0.225; x0 = [0.075 0.405 0.735]; y0 = [0.735 0.41 0.085];
n = sum(~MC.fail);
for k = 1:size(P, 1)
    if P{k, 1} == 'F'
        j = strcmp(MC.KF, P{k, 2}); v = MC.F(:, j); b0 = TOR.base_f(strcmp(TOR.KF, P{k, 2}));
    else
        j = strcmp(MC.KB, P{k, 2}); v = MC.B(:, j); b0 = TOR.base_b(strcmp(TOR.KB, P{k, 2}));
    end
    v = v(isfinite(v));
    c = 1 + mod(k - 1, 3); r = ceil(k / 3);
    ax = pf_axes(f, [x0(c), y0(r), w, h]);
    lim = P{k, 4};
    q = ht_prc(v, [5 50 95]);
    lo = min([q(1) - 0.25 * (q(3) - q(1)); min(v)]); hi = max([v; lim + 2]);
    edges = linspace(lo, hi, 36);
    cnt = histcounts(v, edges);
    cnt = cnt / numel(v) * 100;
    for b = 1:numel(cnt)
        cc = S.light; if edges(b) >= lim, cc = S.accent; end
        patch(ax, edges([b b + 1 b + 1 b]), [0 0 cnt(b) cnt(b)], cc, 'EdgeColor', 'w', 'LineWidth', 0.3);
    end
    yl = [0, max(cnt) * 2.1];
    plot(ax, [b0 b0], [0 1.12 * max(cnt)], '-', 'Color', S.dark, 'LineWidth', 0.7);
    plot(ax, [lim lim], [0 1.12 * max(cnt)], '--', 'Color', S.ink, 'LineWidth', 0.8);
    xlim(ax, [edges(1), edges(end)]); ylim(ax, yl);
    if c == 1, ylabel(ax, 'share of draws (%)'); end
    xlabel(ax, 'peak (C)');
    pex = 100 * mean(v > lim);
    s1 = sprintf('%s', P{k, 3});
    s2 = sprintf('5, 50, 95 %%: %.0f, %.0f, %.0f', q);
    s3 = sprintf('over %d C: %.1f %%', lim, pex);
    if pex > 0 && pex < 0.1, s3 = sprintf('over %d C: under 0.1 %%', lim); end
    text(ax, edges(1), yl(2), {['  ' s1], ['  ' s2], ['  ' s3]}, 'Color', S.ink, ...
        'VerticalAlignment', 'top', 'FontSize', S.fs - 0.5);
end
ht_export(f, 'heat_montecarlo');
end
