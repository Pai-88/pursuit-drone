function drop_field()
%DROP_FIELD  docs/record/fig/drop_field.pdf and .png: the stress field of the governing drop case.
%   Run from sim/fe_extra:   matlab -batch "drop_field"
%   Reads work/plot_drop_field.mat (prep_drop_field.py). Two panels in the manner of sim/fe/plot_fe.m: the surface of
%   the mesh with interpolated nodal colour (parula) on the deformed shape, sharp edges as thin lines, the undeformed
%   edges in light grey, orthographic isometric camera chosen by post_frame.camera_for. Left: the struck guard,
%   nodal stress over the central strength, the largest of the three directions (in-plane, across the layers,
%   interface shear), capped at 1; the contact zone, crushed locally and left out of the hot-spot measure, grey.
%   Right: the whole frame, displacement magnitude without the rigid motion. No titles: case, speed and deformation
%   scale go in the caption. Each 3D panel is rendered at 600 dpi and placed as an image, so the PDF stays small;
%   text and colour bars are vector.

U = fx_util();
d = load(fullfile(U.work, 'plot_drop_field.mat'));
W = 17.0; H = 8.0; band = 0.55; pw = W / 2;
ph = H - 1.85 - band;
P = d.V + d.scale * d.U;
ut = d.util; ut(ut > 1) = 1;                    % cap at 1, keep the NaN of the contact zone (min would drop it)
fields = {ut, d.umag};
lims = {[0 1], [0 max(d.umag)]};
labels = {'stress over central strength, worst direction (-)', 'displacement magnitude (mm)'};
img = cell(1, 2);
% left panel: the struck guard only (within 30 mm of its motor axis in plan: the lip nose is at 29.55 mm), so its
% hot spots show at this size
inq = hypot(d.V(:, 1) - 40.305, d.V(:, 2) - 40.305) < 30;
Fq = d.F(all(inq(d.F), 2), :);
Eq = d.E(all(inq(d.E), 2), :);
faces = {Fq, d.F}; edges = {Eq, d.E};
for k = 1:2
    f = figure('Visible', 'off', 'Color', 'w', 'Units', 'centimeters', 'Position', [1 1 pw - 0.1 ph], ...
        'InvertHardcopy', 'off', 'Renderer', 'opengl');
    try, f.Theme = 'light'; catch, end
    colormap(f, parula(256));
    ax = axes(f, 'Units', 'normalized', 'Position', [0 0 1 1]);
    draw(ax, P, faces{k}, edges{k}, fields{k}, d.cam(k, :), d.V);
    clim(ax, lims{k});
    tmp = [tempname '.png'];
    exportgraphics(f, tmp, 'Resolution', 600, 'BackgroundColor', 'white');
    img{k} = imread(tmp);
    delete(tmp);
    close(f);
end
fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'centimeters', 'Position', [1 1 W H], ...
    'PaperUnits', 'centimeters', 'PaperPosition', [0 0 W H], 'InvertHardcopy', 'off');
try, fig.Theme = 'light'; catch, end
colormap(fig, parula(256));
for k = 1:2
    x0 = (k - 1) * pw;
    ax = axes(fig, 'Units', 'centimeters', 'Position', [x0 + 0.05, 1.85, pw - 0.1, ph]);
    image(ax, img{k});
    axis(ax, 'image'); axis(ax, 'off');
    cax = axes(fig, 'Units', 'centimeters', 'Position', [x0 + 0.5, 0.2, 0.1, 0.1], 'Visible', 'off');
    colormap(cax, parula(256));
    clim(cax, lims{k});
    cb = colorbar(cax, 'southoutside', 'Units', 'centimeters', 'Position', [x0 + pw / 2 - 2.6, 1.10, 5.2, 0.20]);
    cb.AxisLocation = 'in';
    bar_style(cb, labels{k});
end
rec_export(fig, 'drop_field');
end


function draw(ax, P, F, E, cdata, cam, V0)
hold(ax, 'on');
seg(ax, V0, E, [0.72 0.72 0.72], 0.25);   % undeformed sharp edges, light grey
nanf = any(isnan(cdata(F)), 2);           % faces touching the contact zone: plain grey
if any(nanf)
    patch(ax, 'Faces', F(nanf, :), 'Vertices', P, 'FaceColor', [0.80 0.80 0.80], 'EdgeColor', 'none', ...
        'FaceLighting', 'none');
end
patch(ax, 'Faces', F(~nanf, :), 'Vertices', P, 'FaceVertexCData', cdata(:), 'FaceColor', 'interp', ...
    'EdgeColor', 'none', 'FaceLighting', 'none');
seg(ax, P, E, [0.10 0.10 0.10], 0.3);
axis(ax, 'equal'); axis(ax, 'off'); axis(ax, 'tight');
camproj(ax, 'orthographic');
view(ax, cam(1), cam(2));
set(ax, 'Clipping', 'off', 'Color', 'w');
end


function seg(ax, P, E, col, lw)
n = size(E, 1);
X = [P(E(:, 1), 1), P(E(:, 2), 1), nan(n, 1)]';
Y = [P(E(:, 1), 2), P(E(:, 2), 2), nan(n, 1)]';
Z = [P(E(:, 1), 3), P(E(:, 2), 3), nan(n, 1)]';
line(ax, X(:), Y(:), Z(:), 'Color', col, 'LineWidth', lw);
end


function bar_style(cb, label)
S = pf_style();
cb.FontName = S.font; cb.FontSize = 8; cb.Color = S.ink;
cb.Label.String = label; cb.Label.FontName = S.font; cb.Label.FontSize = S.fs; cb.Label.Color = S.ink;
cb.TickDirection = 'out'; cb.Box = 'off';
end

