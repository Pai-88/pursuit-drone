function ht_fig_arm(FIN, P3, S3, Gn, p)
%HT_FIG_ARM  docs/record/fig/heat_arm.pdf and .png
%   Temperature rise along the pod and a spoke, as a fraction of the seat's rise over the room:
%   1D fin model (lines), 3D CalculiX nodes near the spoke's centre line at mid height (dots),
%   network pod node (squares). In hover and with the rotors stopped. Log scale.
S = pf_style();
f = pf_figure(6.70, 3.30);
ax = pf_axes(f, [0.125 0.155 0.57 0.80]);
set(ax, 'YScale', 'log');
yl = [1e-5 1.5]; xl = [4 27];
mx = P3.motor_xy(1); my = P3.motor_xy(2);
V = P3.V;
dx = V(:, 1) - mx; dy = V(:, 2) - my; r = hypot(dx, dy);
ang = deg2rad(45) - pi / 3;                              % the spoke at -15 deg (frame.py SPOKE_ANG)
lat = abs(-sin(ang) * dx + cos(ang) * dy); along = cos(ang) * dx + sin(ang) * dy;
sel = lat < 0.35 & along > 0 & V(:, 3) > 1.0 & V(:, 3) < 3.2 & r > 8.0 & r < 26.4;
pod = abs(-sin(deg2rad(45)) * dx + cos(deg2rad(45)) * dy) < 0.5 & abs(V(:, 3) - 1.6) < 0.05 & r > p.r_seat * 1e3 & r < 8;
modes = {'fly', 'rest'}; Tm = {P3.T_fly, P3.T_rest};
col = {S.accent, S.dark};
ye = zeros(1, 2);
for k = 1:2
    F = FIN.(modes{k});
    xr = [F.r_pod_mm; F.x_arm_mm]; th = [F.theta_pod; F.theta_spoke];
    plot(ax, xr, max(th, 1e-12), '-', 'Color', col{k}, 'LineWidth', 1.4);
    % 3D along the spoke, binned every 0.5 mm
    rb = 8:0.5:26; m3 = nan(size(rb));
    for b = 1:numel(rb)
        q = sel & abs(r - rb(b)) < 0.25; if any(q), m3(b) = mean(Tm{k}(q)); end
    end
    rp = 4.8:0.4:8; mp = nan(size(rp));
    for b = 1:numel(rp)
        q = pod & abs(r - rp(b)) < 0.2; if any(q), mp(b) = mean(Tm{k}(q)); end
    end
    plot(ax, [rp, rb], max([mp, m3], 1e-12), 'o', 'Color', col{k}, 'MarkerSize', 3.2, ...
        'MarkerFaceColor', 'w', 'LineWidth', 0.8);
    [~, thn] = ht_mount_net(p, ht_pod_bc(p, ht_cfd_flow(p)), modes{k}, []);
    plot(ax, 6.4, thn(2), 's', 'Color', col{k}, 'MarkerFaceColor', col{k}, 'MarkerSize', 5);
    ye(k) = max(th(end), yl(1) * 1.5);
end
plot(ax, [8 8], yl, ':', 'Color', S.light, 'LineWidth', 0.8);
xlim(ax, xl); ylim(ax, yl); ax.YGrid = 'on'; ax.YMinorGrid = 'off'; ax.YMinorTick = 'off';
yticks(ax, 10.^(-5:0)); yticklabels(ax, {'0.00001', '0.0001', '0.001', '0.01', '0.1', '1'});
xlabel(ax, 'distance from the motor axis (mm)');
ylabel(ax, 'share of the seat''s rise');
pf_label(ax, 8, 1.1, 'pod rim, spokes begin', S.mid, 'left', 'middle', 3, 0);
pf_label(ax, 9.0, 6e-4, 'in hover', S.accent, 'right', 'middle', -4, 0);
pf_label(ax, 20, FIN.rest.theta_spoke(find(FIN.rest.x_arm_mm >= 20, 1)), 'rotors stopped', S.dark, 'left', 'bottom', 3, 2);
% the key to the marks and the conductances, as plain text at the right
tx = {'line: 1D fin', 'dots: 3D CalculiX', 'squares: network pod node', '', ...
      'seat to room through the PLA (mW/K)', ...
      sprintf('in hover: 3D %.1f, 1D fin %.1f,', 1e3 * S3.main.G_fly_W_per_K, 1e3 * FIN.fly.G), ...
      sprintf('network %.1f, calibrated %.1f', 1e3 * Gn.fly, 1e3 * Gn.cal_fly), ...
      sprintf('stopped: 3D %.1f, 1D fin %.1f,', 1e3 * S3.main.G_rest_W_per_K, 1e3 * FIN.rest.G), ...
      sprintf('network %.1f, calibrated %.1f', 1e3 * Gn.rest, 1e3 * Gn.cal_rest), '', ...
      sprintf('coarse 3D mesh: %.1f and %.1f', 1e3 * S3.coarse.G_fly_W_per_K, 1e3 * S3.coarse.G_rest_W_per_K)};
annotation(f, 'textbox', [0.715 0.16 0.285 0.78], 'String', tx, 'EdgeColor', 'none', 'Color', S.ink, ...
    'FontName', S.font, 'FontSize', S.fs - 0.5, 'VerticalAlignment', 'top', 'Margin', 0);
ht_export(f, 'heat_arm');
end
