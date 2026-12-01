function fig_safe_finger_probe(P, G, F, Bl)
%FIG_SAFE_FINGER_PROBE  docs/record/fig/safe_finger_probe.pdf and .png
%   Section through one rotor, guard and motor (cad/frame_b/params.json via sim/duct_cfd/guard_profiles.py), with
%   the 12 mm test finger (IEC 61032 probe B) brought up from above, from below and from the side. The left half is
%   cut through a diamond opening, the right half through the keel. Millimetres, true scale.

S = pf_style();
f = pf_figure(6.70, 4.05);
ax = axes(f, 'Position', [0.005 0.005 0.99 0.99]);
hold(ax, 'on'); axis(ax, 'off');
xl = [-60 70]; zl = [-29 49];
set(ax, 'XLim', xl, 'YLim', zl, 'DataAspectRatio', [1 1 1]);
ink = S.ink; ac = S.accent;

% ------------------------------------------------------------------ rotor, motor, pod
fill(ax, [-G.Rp G.Rp G.Rp -G.Rp], [G.band(1) G.band(1) G.band(2) G.band(2)], S.grid, 'EdgeColor', 'none');
fill(ax, [-G.pod_r G.pod_r G.pod_r -G.pod_r], [0 0 G.T G.T], S.light, 'EdgeColor', ink, 'LineWidth', 0.5);
rb = G.bell(1);
fill(ax, [-rb rb rb -rb], [G.bell(2) G.bell(2) G.bell(3) G.bell(3)], S.dark, 'EdgeColor', 'none');
fill(ax, [-2.5 2.5 2.5 -2.5], [G.bell(3) G.bell(3) G.zp + 0.6 G.zp + 0.6], S.dark, 'EdgeColor', 'none');
xb = linspace(-G.Rp, G.Rp, 200);
tb = 0.55 * (1 - (abs(xb) / G.Rp).^6) + 0.12;           % blade section, thin at the tips
fill(ax, [xb fliplr(xb)], G.zp + [tb -fliplr(tb)], ink, 'EdgeColor', 'none');

% ------------------------------------------------------------------ guard: left through a diamond, right solid
fill(ax, -G.upper(:, 1), G.upper(:, 2), S.mid, 'EdgeColor', ink, 'LineWidth', 0.5);
fill(ax, -G.lower(:, 1), G.lower(:, 2), S.mid, 'EdgeColor', ink, 'LineWidth', 0.5);
fill(ax, G.poly(:, 1), G.poly(:, 2), S.mid, 'EdgeColor', ink, 'LineWidth', 0.5);
fill(ax, G.keel(:, 1), G.keel(:, 2), S.light, 'EdgeColor', ink, 'LineWidth', 0.5);
zc = (G.dia_lo + G.dia_hi) / 2;
plot(ax, -(G.Ro + [0 0]), [G.dia_lo G.dia_hi], ':', 'Color', ink, 'LineWidth', 0.6);

% ------------------------------------------------------------------ test fingers
R = P.probe_d_mm / 2;
top = finger([12, G.band(2)], [0 -1], R, 33);
bot = finger([-15, G.band(1)], [0 1], R, 38);
side = finger([G.Ro, 9.5], [-1 0], R, 40);
for p = {top, bot, side}
    q = p{1};
    fill(ax, q(:, 1), q(:, 2), 'w', 'EdgeColor', ac, 'LineWidth', 1.2);
end

% ------------------------------------------------------------------ labels, short; the numbers are in the notes
txt = @(x, z, s, col, ha, va) text(ax, x, z, s, 'Color', col, 'FontName', S.font, 'FontSize', S.fs, ...
                                   'HorizontalAlignment', ha, 'VerticalAlignment', va);
lead = @(x, z) plot(ax, x, z, '-', 'Color', S.mid, 'LineWidth', 0.5);
txt(20, 46.5, {'from above: reaches the blade,', sprintf('%.1f mm under the lip top', F.top.lip_to_blade)}, ink, 'left', 'top');
txt(4.5, 41, {'test finger', sprintf('%d mm', P.probe_d_mm)}, ac, 'right', 'middle');
txt(30, 1.5, {'from the side: stopped by the wall,', sprintf('%.1f mm from the blade tip;', F.side.wall_to_tip), ...
              sprintf('a %d N push closes the gap', P.probe_force), sprintf('by %.1f to %.1f mm', F.side.push_close)}, ...
    ink, 'left', 'top');
txt(-60, -15, {'from below: between', 'the spokes to the blade'}, ink, 'left', 'middle');
lead([-21.5 -36], [-10 -12.5]);
txt(-60, 5.0, {sprintf('%.1f mm openings:', F.dia.diag), 'the finger is stopped'}, ink, 'left', 'middle');
lead([-G.Ro - 0.6, -38], [zc, 5.0]);
txt(-60, 24, {sprintf('blade tip, %.0f m/s', Bl.v_tip(1)), 'at hover'}, ink, 'left', 'middle');
lead([-G.Rp + 0.6, -43], [G.zp + 0.3, 22.5]);
txt(0, (G.bell(2) + G.bell(3)) / 2 - 0.5, 'motor', 'w', 'center', 'middle');
txt(18.5, 3.3, 'keel', ink, 'center', 'middle');
plot(ax, [55 65], [-26 -26], '-', 'Color', ink, 'LineWidth', 1.0);
txt(60, -25, '10 mm', S.mid, 'center', 'bottom');
pp_export(f, 'safe_finger_probe');
end

function p = finger(tip, d, R, L)
% outline of a straight finger of radius R and length L whose rounded end touches the point tip, pointing along d
d = d(:)' / norm(d); n = [-d(2), d(1)];
c = tip - R * d;
phi = linspace(-pi / 2, pi / 2, 40)';
arc = c + R * (cos(phi) * d + sin(phi) * n);
base = c - (L - R) * d;
p = [base + R * n; flipud(arc); base - R * n];
end
