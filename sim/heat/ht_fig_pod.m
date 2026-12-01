function ht_fig_pod(P3, Rs, p)
%HT_FIG_POD  docs/record/fig/heat_pod_field.pdf and .png
%   CalculiX steady temperature of the motor pod, spokes, keel and guard (frame_only.step cut
%   round motor 1), seat at the hover peak of the flight-and-soak case at 25 C: in hover (left)
%   and with the rotors stopped (right). Parula, as sim/fe/plot_fe.m; sharp edges as thin lines.
S = pf_style();
Ta = 25; Ts = Rs.key.peak.seat;
[u, ~, j] = unique(P3.F(:));
Fc = reshape(j, size(P3.F)); V = P3.V(u, :);
mx = P3.motor_xy(1); my = P3.motor_xy(2);
TR = triangulation(Fc, V);
E = featureEdges(TR, deg2rad(35));
f = figure('Visible', 'off', 'Color', 'w', 'Units', 'inches', 'Position', [0 0 6.70 3.70], ...
    'PaperPositionMode', 'auto', 'InvertHardcopy', 'off');
try, f.Theme = 'light'; catch, end
colormap(f, parula(256));
fields = {P3.T_fly(u), P3.T_rest(u)};
labels = {'in hover', 'rotors stopped, same seat temperature'};
for k = 1:2
    ax = axes(f, 'Position', [0.0 + (k - 1) * 0.5, 0.19, 0.50, 0.70]);
    T = Ta + (Ts - Ta) * fields{k};
    patch(ax, 'Faces', Fc, 'Vertices', V, 'FaceVertexCData', T(:), 'FaceColor', 'interp', ...
        'EdgeColor', 'none', 'FaceLighting', 'none');
    hold(ax, 'on');
    X = [V(E(:, 1), 1), V(E(:, 2), 1), nan(size(E, 1), 1)]';
    Y = [V(E(:, 1), 2), V(E(:, 2), 2), nan(size(E, 1), 1)]';
    Z = [V(E(:, 1), 3), V(E(:, 2), 3), nan(size(E, 1), 1)]';
    line(ax, X(:), Y(:), Z(:), 'Color', [0.15 0.15 0.15], 'LineWidth', 0.25);
    axis(ax, 'equal'); axis(ax, 'off');
    xlim(ax, mx + [-29 29]); ylim(ax, my + [-29 29]); zlim(ax, [-1 16]);
    view(ax, 135, 58); camproj(ax, 'orthographic'); camzoom(ax, 1.18);
    clim(ax, [Ta Ts]);
    set(ax, 'Clipping', 'off');
    annotation(f, 'textbox', [0.01 + (k - 1) * 0.5, 0.93, 0.48, 0.06], 'String', labels{k}, ...
        'EdgeColor', 'none', 'Color', S.ink, 'FontName', S.font, 'FontSize', S.fs, ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', 'Margin', 0);
end
cb = colorbar(ax, 'southoutside');
cb.Position = [0.30 0.115 0.40 0.028];
cb.FontName = S.font; cb.FontSize = S.fs; cb.Color = S.ink; cb.TickDirection = 'out'; cb.Box = 'off';
cb.Label.String = sprintf('temperature (C), seat at %.0f C, room %d C', Ts, Ta);
cb.Label.FontName = S.font; cb.Label.FontSize = S.fs; cb.Label.Color = S.ink;
ht_export(f, 'heat_pod_field', false);
end
