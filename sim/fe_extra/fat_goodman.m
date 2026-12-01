function fat_goodman()
%FAT_GOODMAN  docs/record/fig/fat_goodman.pdf and .png: mean stress against amplitude, both over the tensile strength.
%   Run from sim/fe_extra:   matlab -batch "fat_goodman"
%   Reads work/fatigue.json. Lines of constant life for the design S-N curve of Ezeh and Susmel (2019), probability of
%   survival over 90 %: Goodman (solid, the rule the lives use) and the paper's maximum-stress rule within its tested
%   load ratios up to 0.3 (dashed). Points: the load blocks at the hot spot of the spoke roots (in-plane, circles) and of
%   the arm roots (across the layers, squares), stresses over the strength of that direction at room temperature,
%   amplitudes damage-equivalent over the speed band of each block; the spoke-root climb-band point is repeated with
%   the strength of 45 and 50 C (Grasso et al. 2018), open circles.

U = fx_util();
S = pf_style();
R = U.json('fatigue.json');
Ns = [1e4 1e6 1e8 1e10];
sA = @(N) 0.1 * (2e6 ./ N) .^ (1 / 5.5);           % design amplitude at R = -1, over UTS
xl = [-0.15 0.6]; yl = [0 0.30];
f = pf_figure(5.6, 3.7);
ax = pf_axes(f, [0.11 0.14 0.60 0.82]);
ye = zeros(1, numel(Ns));
for k = 1:numel(Ns)
    a = sA(Ns(k));
    plot(ax, [xl(1) 0 0.65 * a xl(2)], [a a 0.35 * a 0.35 * a], '--', 'Color', S.mid, 'LineWidth', 0.8);
    plot(ax, [xl(1) 0 1], [a a 0], '-', 'Color', S.dark, 'LineWidth', 0.9);
    ye(k) = a * (1 - xl(2));
end
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
pf_endlabels(ax, xl(2) * ones(1, 5), [ye 0.35 * sA(1e4)], ...
    {'10^{4} cycles', '10^{6} cycles', '10^{8} cycles', '10^{10} cycles', 'maximum-stress rule'}, ...
    {S.dark, S.dark, S.dark, S.dark, S.mid}, 10);
spots = {'spoke_roots', 'arm_roots'}; cols = {S.accent, S.ink}; mk = {'o', 's'};
order = {'climb', 'height loop', 'idle 1/rev', 'manoeuvre 1/rev', '1/rev', '2/rev'};
for s = 1:2
    B = R.hot_spot_cycles.(spots{s}).blocks;
    uts = B.uts_MPa;
    for k = 1:numel(order)
        b = B.(matlab.lang.makeValidName(order{k}));
        plot(ax, b.sigma_mean / uts, b.sigma_amp / uts, mk{s}, 'Color', cols{s}, 'MarkerFaceColor', cols{s}, ...
            'MarkerSize', 4.5);
    end
end
b = R.hot_spot_cycles.spoke_roots.blocks.manoeuvre1_rev;
uts = R.hot_spot_cycles.spoke_roots.blocks.uts_MPa;
pf_label(ax, b.sigma_mean / uts, b.sigma_amp / uts, 'climb band 1/rev', S.accent, 'left', 'middle', 6, 0);
a = R.hot_spot_cycles.arm_roots.blocks.climb;
pf_label(ax, a.sigma_mean / 27, a.sigma_amp / 27, 'climb', S.ink, 'right', 'middle', -5, 0);
% temperature: the spoke-root climb-band point with the strength at 45 and 50 C
Tr = R.inputs.grasso_T(:); Rr = R.inputs.grasso_ratio(:);
for T = [45 50]
    r = interp1(Tr, Rr, T) / interp1(Tr, Rr, 23);
    x = b.sigma_mean / (uts * r); y = b.sigma_amp / (uts * r);
    plot(ax, x, y, 'o', 'Color', S.accent, 'MarkerFaceColor', 'w', 'MarkerSize', 4.5, 'LineWidth', 1.0);
    pf_label(ax, x, y, sprintf('climb band 1/rev at %d C', T), S.accent, 'left', 'middle', 6, 0);
end
% the constant-life lines run under the point labels: a white ground keeps the text clean
tx = findobj(ax, 'Type', 'text');
for k = 1:numel(tx)
    if ischar(tx(k).String) && startsWith(tx(k).String, 'climb')
        set(tx(k), 'BackgroundColor', 'w', 'Margin', 0.5);
    end
end
xlabel(ax, 'mean stress / tensile strength (-)');
ylabel(ax, 'stress amplitude / tensile strength (-)');
pf_label(ax, 0.22, yl(2), {'circles: spoke roots, in-plane', 'squares: arm roots, across the layers', ...
    'other blocks: below 0.01'}, S.dark, 'left', 'top', 0, -4);
rec_export(f, 'fat_goodman');
end
