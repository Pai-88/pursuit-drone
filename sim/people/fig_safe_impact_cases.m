function fig_safe_impact_cases(P, K)
%FIG_SAFE_IMPACT_CASES  docs/record/fig/safe_impact_cases.pdf and .png
%   Left: kinetic energy of each impact case (bar to the central speed, whisker to the upper speed) against the
%   guard's elastic limit and the published energy limits (14.9 to 45 J). Right: peak force on the forehead, the
%   guard ring (or one foot) in series with the head (accent) and the rigid bound once the guard has cracked
%   (dark), against the guard's strength, the ISO/TS 15066 pain-onset forces (face to forehead) and the nasal and
%   skull fracture forces. House style: tools/figures/pf_*.m.

S = pf_style();
n = numel(K);
lab = {'drift, trim error, no flow', 'follow, the person stops', 'follow fault, 12 deg, 3 m', ...
       'same, person walking at it', 'range-loss landing, 1 m', 'motors stopped at 1 m', ...
       'flyaway, 25 deg, level, 3 m', 'flyaway, full output, at the head'};
spd = arrayfun(@(k) sprintf('%s to %s m/s', fmt(k.v(1)), fmt(k.v(2))), K, 'UniformOutput', false);
row = (n:-1:1)';

f = pf_figure(6.70, 4.20);
y0 = 0.165; hh = 0.665;
axE = pf_axes(f, [0.300 y0 0.255 hh]);
axF = pf_axes(f, [0.600 y0 0.370 hh]);
yl = [0.35 n + 0.85];

% ------------------------------------------------------------------ energy
xl = [1e-3 1e2];
set(axE, 'XScale', 'log', 'XLim', xl, 'YLim', yl, 'YTick', [], 'XTick', 10.^(-3:2), ...
    'XTickLabel', {'0.001', '0.01', '0.1', '1', '10', '100'}, 'XTickLabelRotation', 0, 'XMinorTick', 'off');
axE.XGrid = 'on'; axE.XMinorGrid = 'off';
cap = [min(arrayfun(@(k) k.E_capacity(1), K(strcmp({K.kind}, 'guard')))), ...
       max(arrayfun(@(k) k.E_capacity(2), K(strcmp({K.kind}, 'guard'))))];
band(axE, cap, yl, S.grid);
band(axE, [P.E_faa_cat2, P.E_c0], yl, S.light);
for i = 1:n
    k = K(i);
    hbar(axE, row(i), xl(1), k.KE(1), 0.42, S.accent);
    plot(axE, [k.KE(1) k.KE(2)], row(i) * [1 1], '-', 'Color', S.accent, 'LineWidth', 0.8);
    plot(axE, k.KE(2) * [1 1], row(i) + 0.13 * [-1 1], '-', 'Color', S.accent, 'LineWidth', 0.8);
    pf_label(axE, k.KE(2), row(i), sprintf('%s J', fmt(k.KE(2))), S.ink, 'left', 'middle', 3, 0);
end
pf_label(axE, sqrt(cap(1) * cap(2)), yl(2), 'guard elastic', S.mid, 'center', 'bottom', 0, 2);
pf_label(axE, sqrt(P.E_faa_cat2 * P.E_c0), yl(2), 'published limits', S.mid, 'center', 'bottom', 0, 2);
xlabel(axE, 'kinetic energy (J)');
for i = 1:n
    pf_label(axE, xl(1), row(i) + 0.17, lab{i}, S.ink, 'right', 'middle', -6, 0);
    pf_label(axE, xl(1), row(i) - 0.22, spd{i}, S.mid, 'right', 'middle', -6, 0);
end

% ------------------------------------------------------------------ force
xl = [1 2e4];
set(axF, 'XScale', 'log', 'XLim', xl, 'YLim', yl, 'YTick', [], 'XTick', 10.^(0:4), ...
    'XTickLabel', {'1', '10', '100', '1000', '10000'}, 'XTickLabelRotation', 0, 'XMinorTick', 'off');
axF.XGrid = 'on'; axF.XMinorGrid = 'off';
Kg = K(strcmp({K.kind}, 'guard'));                    % the guard's strength (the foot cases: notes)
Fs = [min(arrayfun(@(k) k.F_strength(1), Kg)), max(arrayfun(@(k) k.F_strength(2), Kg))];
pain = [P.body(strcmp({P.body.name}, 'face')).F, P.body(strcmp({P.body.name}, 'skull and forehead')).F];
band(axF, Fs, yl, S.grid);
band(axF, pain, yl, S.light);
band(axF, [P.F_nasal_lo P.F_nasal_hi], yl, S.light);
plot(axF, P.F_skull_min * [1 1], yl, '-', 'Color', S.mid, 'LineWidth', 0.8);
for i = 1:n
    k = K(i);
    hbar(axF, row(i) + 0.12, k.F_el(1), k.F_el(2), 0.2, S.accent);
    hbar(axF, row(i) - 0.12, k.F_rigid(1), k.F_rigid(2), 0.2, S.dark);
    pf_label(axF, k.F_rigid(2), row(i) - 0.12, sprintf('%s N', fmt(k.F_rigid(2))), S.dark, 'left', 'middle', 3, 0);
end
% band names in two tiers; bar kinds named once, above the top row
pf_label(axF, sqrt(Fs(1) * Fs(2)), yl(2), 'guard cracks', S.mid, 'center', 'bottom', 0, 2);
pf_label(axF, sqrt(P.F_nasal_lo * P.F_nasal_hi), yl(2), 'nose fracture', S.mid, 'center', 'bottom', 0, 2);
pf_label(axF, sqrt(pain(1) * pain(2)), yl(2), 'pain onset', S.mid, 'center', 'bottom', 0, 14);
pf_label(axF, P.F_skull_min, yl(2), 'skull fracture', S.mid, 'center', 'bottom', 0, 14);
pf_label(axF, K(1).F_el(2), n + 0.55, 'in series', S.accent, 'right', 'middle', 0, 0);
pf_label(axF, K(1).F_rigid(1), n + 0.55, 'rigid contact', S.dark, 'left', 'middle', 0, 0);
xlabel(axF, 'peak force on the forehead (N)');

annotation(f, 'textbox', [0.008 0.004 0.98 0.035], 'String', ...
    'estimate: flight models and simulation, frame FE, ISO/TS 15066 body model', ...
    'EdgeColor', 'none', 'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
    'VerticalAlignment', 'bottom', 'Margin', 0);
pp_export(f, 'safe_impact_cases');
end

function band(ax, x, yl, col)
fill(ax, [x(1) x(2) x(2) x(1)], [yl(1) yl(1) yl(2) yl(2)], col, 'EdgeColor', 'none');
end

function hbar(ax, row, x0, x1, h, col)
if x1 / x0 < 1.04, x1 = x0 * 1.04; end                  % keep very short bars visible
fill(ax, [x0 x1 x1 x0], row + h / 2 * [-1 -1 1 1], col, 'EdgeColor', 'none');
end

function s = fmt(x)
% two significant figures, plain decimals
if x >= 100, s = sprintf('%.0f', round(x, -1));
elseif x >= 10, s = sprintf('%.0f', x);
elseif x >= 1, s = sprintf('%.1f', x);
elseif x >= 0.1, s = sprintf('%.2f', x);
elseif x >= 0.01, s = sprintf('%.3f', x);
else, s = sprintf('%.4f', x);
end
end
