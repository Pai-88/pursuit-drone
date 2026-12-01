function fat_sn()
%FAT_SN  docs/record/fig/fat_sn.pdf and .png: S-N curves of printed PLA with the operating points of the arms.
%   Run from sim/fe_extra:   matlab -batch "fat_sn"
%   Curves: the design curve of Ezeh and Susmel (2019) for PLA printed flat, maximum stress 0.1 UTS at 2e6 cycles,
%   negative inverse slope 5.5, probability of survival over 90 %, for the in-plane strength (45 MPa) and the
%   across-layer strength (27 MPa); the median curve (0.17 UTS) for the in-plane strength; the in-plane design curve
%   with the strength of 45 and 50 C (Grasso et al. 2018). Points: each load block at the hot spot of the spoke roots
%   and of the arm roots, as the Goodman-equivalent fully reversed amplitude (damage-equivalent over its speed band)
%   at the cycles it gathers in 1000 flights.

U = fx_util();
S = pf_style();
R = U.json('fatigue.json');
N = logspace(2, 12, 200)';
curve = @(uts, r) r * uts * (2e6 ./ N) .^ (1 / 5.5);
Tr = R.inputs.grasso_T(:); Rr = R.inputs.grasso_ratio(:);
r23 = interp1(Tr, Rr, 23);
r45 = interp1(Tr, Rr, 45) / r23; r50 = interp1(Tr, Rr, 50) / r23;

f = pf_figure(5.6, 3.8);
ax = pf_axes(f, [0.11 0.14 0.60 0.82]);
set(ax, 'XScale', 'log', 'YScale', 'log');
xl = [1e2 1e12]; yl = [3e-3 60];
plot(ax, N, curve(45, 0.17), '--', 'Color', S.accent, 'LineWidth', 0.8);
plot(ax, N, curve(45 * r45, 0.10), '-', 'Color', S.mid, 'LineWidth', 0.8);
plot(ax, N, curve(45 * r50, 0.10), '-', 'Color', S.light, 'LineWidth', 0.9);
plot(ax, N, curve(27, 0.10), '-', 'Color', S.ink, 'LineWidth', S.lw);
plot(ax, N, curve(45, 0.10), '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.XGrid = 'on'; ax.YGrid = 'on';
xticks(ax, 10 .^ (2:2:12));
xticklabels(ax, {'100', '10^4', '10^6', '10^8', '10^{10}', '10^{12}'});
yticks(ax, [0.01 0.1 1 10]);
yticklabels(ax, {'0.01', '0.1', '1', '10'});
xlabel(ax, 'cycles; points at the cycles of 1000 flights');
ylabel(ax, 'stress amplitude, fully reversed equivalent (MPa)');
spots = {'spoke_roots', 'arm_roots'};
cols = {S.accent, S.ink};
mk = {'o', 's'};
order = {'climb', 'height loop', 'idle 1/rev', 'manoeuvre 1/rev', '1/rev', '2/rev'};
short = {'climb', 'height loop', 'idle', 'climb band 1/rev', '1/rev', '2/rev'};
for s = 1:2
    B = R.hot_spot_cycles.(spots{s}).blocks;
    for k = 1:numel(order)
        fn = matlab.lang.makeValidName(order{k});
        b = B.(fn);
        n = b.n_per_flight * 1000;
        y = max(b.sigma_eq_goodman, yl(1) * 1.05);
        plot(ax, n, y, mk{s}, 'Color', cols{s}, 'MarkerFaceColor', cols{s}, 'MarkerSize', 4.5);
        if s == 1
            if strcmp(order{k}, 'manoeuvre 1/rev')
                pf_label(ax, n, y, short{k}, cols{s}, 'right', 'top', -4, -3);
                % the 50 C curve runs under this label: a white ground keeps the text clean
                set(findobj(ax, 'Type', 'text', 'String', short{k}), 'BackgroundColor', 'w', 'Margin', 0.5);
            elseif strcmp(order{k}, '2/rev')
                pf_label(ax, n, y, short{k}, cols{s}, 'right', 'bottom', -4, 3);
            else
                pf_label(ax, n, y, short{k}, cols{s}, 'left', 'top', 4, -3);
            end
        end
    end
end
c1 = curve(45, 0.17); c2 = curve(45, 0.10); c3 = curve(27, 0.10); c4 = curve(45 * r45, 0.10); c5 = curve(45 * r50, 0.10);
pf_endlabels(ax, xl(2) * ones(1, 5), [c1(end) c2(end) c3(end) c4(end) c5(end)], ...
    {'in-plane, median', 'in-plane, 90 % survive', 'across the layers, 90 %', 'in-plane at 45 C', 'in-plane at 50 C'}, ...
    {S.accent, S.accent, S.ink, S.mid, S.mid}, 10);
pf_label(ax, xl(1), yl(1), {'circles: spoke roots, in-plane', ...
    'squares: arm roots, across the layers, at the same cycles'}, S.dark, 'left', 'bottom', 4, 3);
rec_export(f, 'fat_sn');
end
