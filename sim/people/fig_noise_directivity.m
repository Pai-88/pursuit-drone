function fig_noise_directivity(P, N)
%FIG_NOISE_DIRECTIVITY  docs/record/fig/noise_directivity.pdf and .png
%   A-weighted level of the four rotors at 1 m against the elevation angle from the rotor plane (side view, the
%   rotor axis vertical): Gutin tones, broadband, total and its estimate band. Radius = level above 30 dB(A).

S = pf_style();
L0 = 30;
b = N.beta;
rho = @(L) max(L - L0, 0);
xy = @(L) [rho(L) .* cosd(b), rho(L) .* sind(b)];

f = pf_figure(4.9, 4.5);
ax = axes(f, 'Position', [0.02 0.06 0.96 0.92]);
hold(ax, 'on'); axis(ax, 'off');
set(ax, 'XLim', [-12 84], 'YLim', [-46 46], 'DataAspectRatio', [1 1 1]);

% grid: rings every 10 dB, radials every 30 deg
for Lr = 40:10:70
    plot(ax, (Lr - L0) * cosd(b), (Lr - L0) * sind(b), '-', 'Color', S.grid, 'LineWidth', 0.6);
end
for a = -90:30:90
    plot(ax, [0 41 * cosd(a)], [0 41 * sind(a)], '-', 'Color', S.grid, 'LineWidth', 0.6);
end
% estimate band, then the curves
lo = xy(N.OA_A_lo); hi = xy(N.OA_A_hi);
fill(ax, [lo(:, 1); flipud(hi(:, 1))], [lo(:, 2); flipud(hi(:, 2))], S.grid, 'EdgeColor', 'none', 'FaceAlpha', 0.9);
c = xy(N.OA_A_bb); plot(ax, c(:, 1), c(:, 2), '-', 'Color', S.mid, 'LineWidth', 1.1);
c = xy(N.OA_A_tone); plot(ax, c(:, 1), c(:, 2), '-', 'Color', S.dark, 'LineWidth', 1.1);
c = xy(N.OA_A); plot(ax, c(:, 1), c(:, 2), '-', 'Color', S.accent, 'LineWidth', S.lw);
% rotor and its axis
plot(ax, [0 0], [-44 44], '--', 'Color', S.mid, 'LineWidth', 0.6);
plot(ax, [-3.2 3.2], [0 0], '-', 'Color', S.ink, 'LineWidth', 2.0);
% the ear of a person at the follow standoff
ae = P.ear_elev_deg;
plot(ax, [0 44 * cosd(ae)], [0 44 * sind(ae)], ':', 'Color', S.ink, 'LineWidth', 0.9);

txt = @(x, y, s, col, ha, va) text(ax, x, y, s, 'Color', col, 'FontName', S.font, 'FontSize', S.fs, ...
                                   'HorizontalAlignment', ha, 'VerticalAlignment', va);
for Lr = 40:10:70
    txt(-0.8, Lr - L0, sprintf('%d', Lr), S.mid, 'right', 'middle');
    txt(-0.8, -(Lr - L0), sprintf('%d', Lr), S.mid, 'right', 'middle');
end
txt(-0.8, 44.5, 'dB(A) at 1 m', S.mid, 'right', 'bottom');
txt(42, 0, 'rotor plane', S.mid, 'left', 'middle');
txt(1.2, 44.5, 'above', S.mid, 'left', 'bottom');
txt(1.2, -44.5, 'below', S.mid, 'left', 'top');
txt(44.5 * cosd(ae), 44.5 * sind(ae), sprintf('to the ear at the standoff, %.0f deg', ae), S.ink, 'left', 'bottom');
% curve names at chosen angles
lab = @(Lv, ang, s, col, ha) txt(rho(interp1(b, Lv, ang)) * cosd(ang) + 1.2, rho(interp1(b, Lv, ang)) * sind(ang), ...
                                 s, col, ha, 'middle');
lab(N.OA_A, -62, sprintf('total, %.0f dB(A) below', N.OA_A(1)), S.accent, 'left');
lab(N.OA_A_bb, 62, 'broadband', S.mid, 'left');
lab(N.OA_A_tone, -16, 'tones', S.dark, 'left');
k = find(b == 30);
txt(rho(N.OA_A_hi(k)) * cosd(30) + 1.0, rho(N.OA_A_hi(k)) * sind(30) + 1.0, 'band', S.mid, 'left', 'bottom');
annotation(f, 'textbox', [0.01 0.004 0.98 0.04], 'String', ...
    'estimate: four rotors, Gutin tones and scaled broadband, free field', ...
    'EdgeColor', 'none', 'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
    'VerticalAlignment', 'bottom', 'Margin', 0);
pp_export(f, 'noise_directivity');
end
