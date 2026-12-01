function fat_life_temp()
%FAT_LIFE_TEMP  docs/record/fig/fat_life_temp.pdf and .png: fatigue life of the arms against motor-mount temperature.
%   Run from sim/fe_extra:   matlab -batch "fat_life_temp"
%   Reads work/fatigue.json (fatigue.py). Spoke roots at the mount temperature (strength scaled by the measured ratio
%   of Grasso et al. 2018, joined linearly between their test temperatures); arm roots at room temperature. Design S-N
%   curve of Ezeh and Susmel (2019), probability of survival over 90 %, Goodman unless stated, Miner sum over flights
%   of 19 minutes, props balanced to G 6.3 unless stated, damping ratio 0.02.

U = fx_util();
S = pf_style();
R = U.json('fatigue.json');
L = R.life_vs_mount_T;
T = L.T_C(:);
clipv = @(v) max(min(v(:), 1e12), 1e-3);
gm = clipv(L.goodman); sm = clipv(L.smax); ou = clipv(L.outer.goodman); g16 = clipv(L.goodman_G16);
arm = L.arm_roots_room_T.goodman;

f = pf_figure(5.4, 3.6);
ax = pf_axes(f, [0.12 0.15 0.84 0.80]);
set(ax, 'YScale', 'log');
xl = [20 60]; yl = [1e-1 1e10];
fill(ax, [40 55 55 40], [yl(1) yl(1) yl(2) yl(2)], S.light, 'EdgeColor', 'none', 'FaceAlpha', 0.45);
plot(ax, xl, [1e3 1e3], '--', 'Color', S.mid, 'LineWidth', 0.7);
plot(ax, xl, [arm arm], '-', 'Color', S.dark, 'LineWidth', 0.9);
plot(ax, T, g16, ':', 'Color', S.ink, 'LineWidth', 1.2);
plot(ax, T, ou, '-', 'Color', S.accent, 'LineWidth', 0.7);
plot(ax, T, sm, '--', 'Color', S.ink, 'LineWidth', 1.0);
plot(ax, T, gm, '-', 'Color', S.accent, 'LineWidth', S.lw);
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on'; ax.YMinorGrid = 'off';
yticks(ax, 10 .^ (-1:2:9));
yticklabels(ax, {'0.1', '10', '1000', '10^5', '10^7', '10^9'});
xlabel(ax, 'motor-mount temperature (C)');
ylabel(ax, 'life (flights of 19 min)');
x0 = 20.4;
pf_label(ax, x0, arm, 'arm roots, room temperature', S.dark, 'left', 'bottom', 0, 1);
pf_label(ax, x0, ou(1), 'spoke roots, clear of the spoke-end corners', S.accent, 'left', 'bottom', 0, 1);
pf_label(ax, x0, gm(1), 'spoke roots', S.accent, 'left', 'bottom', 0, 1);
pf_label(ax, x0, sm(1) / 2.2, 'maximum-stress rule', S.ink, 'left', 'top', 0, 0);
pf_label(ax, x0, g16(1) / 12, 'spoke roots, prop balanced to G 16', S.ink, 'left', 'top', 0, 0);
pf_label(ax, 59.6, 1e3, '1000 flights', S.dark, 'right', 'bottom', 0, 1);
pf_label(ax, 47.5, yl(2), 'mount temperature range carried', S.dark, 'center', 'top', 0, -3);
rec_export(f, 'fat_life_temp');
end
