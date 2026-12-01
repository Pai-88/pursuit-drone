function fig_noise_distance(P, N)
%FIG_NOISE_DISTANCE  docs/record/fig/noise_distance.pdf and .png
%   A-weighted level of the hovering aircraft against distance, toward the ear of a person at the follow standoff
%   (11 deg above the rotor plane): free field with its estimate band, and in two rooms (direct plus diffuse field
%   from the sound power). Guidance: WHO indoor value for dwellings, normal and raised speech at 1 m (ISO 9921-1).
%   Published small drones: the DJI Tello hovering (measured), the DJI Mini 4 Pro from its declared sound power.

S = pf_style();
r = N.r;
f = pf_figure(5.8, 3.7);
ax = pf_axes(f, [0.105 0.165 0.57 0.80]);
set(ax, 'XScale', 'log');
xl = [0.5 20]; yl = [25 80];
fill(ax, [r; flipud(r)], [N.Lr_ear_lo; flipud(N.Lr_ear_hi)], S.grid, 'EdgeColor', 'none');
plot(ax, xl, P.L_who_indoor * [1 1], '--', 'Color', S.mid, 'LineWidth', 0.8);
plot(ax, xl, P.L_speech_normal * [1 1], ':', 'Color', S.mid, 'LineWidth', 1.0);
plot(ax, xl, P.L_speech_raised * [1 1], ':', 'Color', S.mid, 'LineWidth', 1.0);
plot(ax, r, N.mini4_1m_C0 - 20 * log10(r), '--', 'Color', S.dark, 'LineWidth', 0.9);
plot(ax, r, N.Lr_hall, '-', 'Color', S.mid, 'LineWidth', 1.1);
plot(ax, r, N.Lr_room, '-', 'Color', S.dark, 'LineWidth', 1.1);
plot(ax, r, N.Lr_ear, '-', 'Color', S.accent, 'LineWidth', S.lw);
plot(ax, P.tello_r, P.tello_LAFmax, 's', 'MarkerSize', 4.5, 'MarkerFaceColor', S.dark, 'MarkerEdgeColor', 'none');
d = [1 3 5];
Ld = interp1(r, N.Lr_ear, d);
plot(ax, d, Ld, 'o', 'MarkerSize', 4, 'MarkerFaceColor', S.accent, 'MarkerEdgeColor', 'none');
for j = 1:3
    pf_label(ax, d(j), Ld(j), sprintf('%.0f', Ld(j)), S.accent, 'center', 'top', 0, -4);
end
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
set(ax, 'XTick', [0.5 1 2 3 5 10 20], 'XTickLabel', {'0.5', '1', '2', '3', '5', '10', '20'});
xlabel(ax, 'distance from the aircraft (m)'); ylabel(ax, 'A-weighted level (dB(A))');
yend = [N.Lr_ear(end), N.Lr_room(end), N.Lr_hall(end), N.mini4_1m_C0 - 20 * log10(xl(2)), ...
        P.L_who_indoor, P.L_speech_normal, P.L_speech_raised];
lbl = {'free field, toward the ear', sprintf('room %d m^3, %.1f s', P.room_V, P.room_T), ...
       sprintf('room %d m^3, %.1f s', P.hall_V, P.hall_T), 'DJI Mini 4 Pro, 249 g', ...
       'WHO, dwelling indoors', 'normal voice at 1 m', 'raised voice at 1 m'};
pf_endlabels(ax, xl(2) * ones(1, 7), yend, lbl, {S.accent, S.dark, S.mid, S.dark, S.mid, S.mid, S.mid}, 10.5);
pf_label(ax, P.tello_r, P.tello_LAFmax, 'DJI Tello, 80 g', S.dark, 'center', 'bottom', 0, 4);
plot(ax, 3 * [1 1], [yl(1) Ld(2) - 6], '-', 'Color', S.light, 'LineWidth', 0.6);
pf_label(ax, 3, yl(1), 'follow standoff', S.mid, 'left', 'bottom', 2, 2);
annotation(f, 'textbox', [0.008 0.004 0.98 0.04], 'String', ...
    'estimate: free field from the 1 m spectrum; rooms from the sound power by the diffuse-field formula', ...
    'EdgeColor', 'none', 'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
    'VerticalAlignment', 'bottom', 'Margin', 0);
pp_export(f, 'noise_distance');
end
