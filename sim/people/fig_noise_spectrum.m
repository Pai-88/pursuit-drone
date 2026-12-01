function fig_noise_spectrum(P, N)
%FIG_NOISE_SPECTRUM  docs/record/fig/noise_spectrum.pdf and .png
%   Hover spectrum of the four rotors at 1 m, 45 deg below the rotor plane: Gutin tones at the harmonics of the
%   blade-passing frequency (lines), broadband self-noise scaled from the NASA small-rotor measurement (1/3-octave
%   bands, from about 1 kHz up), and the total of both in 1/3-octave bands with A-weighting applied.

S = pf_style();
ib = N.i_below45;
fe = N.fc * 10.^([-0.05 0.05]);
n4 = 10 * log10(4);
Lt = 20 * log10(N.tone_p(:, ib) / 2e-5) + n4;            % four rotors, each tone
Lbb = N.L_bb(:, ib);
LA = N.L_tot(:, ib) + N.Aw;

f = pf_figure(5.8, 3.5);
ax = pf_axes(f, [0.105 0.17 0.63 0.78]);
set(ax, 'XScale', 'log');
xl = [400 22000]; yl = [0 70];
stair = @(L, col, lw) plot(ax, reshape([fe(:, 1) fe(:, 2)]', [], 1), reshape([L L]', [], 1), '-', ...
                           'Color', col, 'LineWidth', lw);
stair(Lbb, S.mid, 1.2);                               % -Inf bands (below the broadband estimate) are not drawn
stair(LA, S.accent, S.lw);
kt = Lt > 10;
for i = find(kt)'
    plot(ax, N.tone_f(i) * [1 1], [yl(1) Lt(i)], '-', 'Color', S.dark, 'LineWidth', 1.1);
end
plot(ax, N.tone_f(kt), Lt(kt), 'o', 'MarkerSize', 3.2, 'MarkerFaceColor', S.dark, 'MarkerEdgeColor', 'none');
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
set(ax, 'XTick', [500 1000 2000 5000 10000 20000], 'XTickLabel', {'500', '1000', '2000', '5000', '10000', '20000'}, ...
    'XMinorTick', 'on');
xlabel(ax, 'frequency (Hz)'); ylabel(ax, 'sound pressure level at 1 m (dB)');
pf_label(ax, N.tone_f(1), Lt(1), sprintf('blade-passing tone, %.0f Hz, %.0f dB', N.tone_f(1), Lt(1)), S.dark, ...
         'left', 'bottom', 4, 5);
pf_label(ax, N.tone_f(2), Lt(2), sprintf('second harmonic, %.0f dB', Lt(2)), S.dark, 'left', 'middle', 5, 0);
iz = find(N.fnom == 20000);
pf_endlabels(ax, xl(2) * [1 1], [Lbb(iz), LA(iz)], {'broadband, 1/3 octave', 'total, A-weighted'}, ...
             {S.mid, S.accent}, 10.5);
pf_label(ax, xl(1), yl(2), sprintf('four rotors at 1 m, 45 deg below the rotor plane: %.0f dB, %.0f dB(A)', ...
         N.OA(ib), N.OA_A(ib)), S.ink, 'left', 'top', 4, -2);
annotation(f, 'textbox', [0.008 0.004 0.98 0.04], 'String', ...
    'estimate: Gutin steady loading at the blade-element hover point; broadband scaled from NASA rotor data', ...
    'EdgeColor', 'none', 'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
    'VerticalAlignment', 'bottom', 'Margin', 0);
pp_export(f, 'noise_spectrum');
end
