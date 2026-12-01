function plot_fe(prefix, outdir)
%PLOT_FE  Result pictures of the PURSUIT-1 frame FE study.
%   Run headless from sim/fe:   matlab -batch "plot_fe"
%   Reads work/plot_<case>.mat (written by post_frame.py and tab_case.py) and writes
%   docs/record/fig/sim_fe_<case>.png at 300 dpi. No window is opened.
%
%   Every picture: the surface triangles of the mesh as one patch with interpolated nodal colour (parula), drawn on
%   the deformed shape (displacement times the scale factor printed above the panel), with the sharp edges of the part
%   as thin lines (light grey: the undeformed part). Orthographic isometric camera, view(az, +-35.264) with az one of
%   135, 45, 225, 315 deg: post_frame.py picks, for each panel, the one that shows the peak of the plotted field and
%   the most of its 150 highest surface values, and stores it in the .mat (row 1 stress panel, row 2 displacement).
%   White ground, Avenir, no title. The von Mises colour scale ends at the 99.9th percentile of the nodal values, so
%   the single-node peaks at sharp corners do not flatten the map. Panel labels sit in a band above the 3D axes and the
%   notes beside the colour bars, in figure centimetres, so no camera can put the part under a label.

if nargin < 1, prefix = 'plot_'; end
here = fileparts(mfilename('fullpath'));
work = fullfile(here, 'work');
if nargin < 2, outdir = fullfile(here, '..', '..', 'docs', 'record', 'fig'); end
if ~exist(outdir, 'dir'), mkdir(outdir); end
set(groot, 'DefaultFigureVisible', 'off');

% ---- cases 1 to 3 and the latch tab: von Mises stress and displacement on the deformed shape
two_panel(work, outdir, prefix, 'thrust', 18.0, 7.75, true);
two_panel(work, outdir, prefix, 'landing', 18.0, 7.75, true);
two_panel(work, outdir, prefix, 'squeeze', 18.0, 7.75, true);
two_panel(work, outdir, prefix, 'tab', 14.0, 11.05, false);

% ---- case 4: first three elastic modes (lumped masses included, cell bonded to the saddles)
f = fullfile(work, [prefix 'modal_mass.mat']);
if exist(f, 'file')
    d = load(f);
    W = 18.0; H = 6.05; pw = W / 3;
    fig = newfig(W, H);
    for k = 1:3
        U = d.(sprintf('U%d', k));
        ax = axes(fig, 'Units', 'centimeters', 'Position', [(k - 1) * pw + 0.05, 1.75, pw - 0.1, H - 1.80 - band()]);
        draw(ax, d.V + d.scale * U, d.F, d.E, sqrt(sum(U.^2, 2)), d.cam(1, :), d.V);
        clim(ax, [0 1]);
        label_cm(fig, (k - 1) * pw + pw / 2, H - 0.05, sprintf('Mode %d, %.1f Hz', k, d.(sprintf('f%d', k))), 'center', 'top');
    end
    cb = colorbar(ax, 'southoutside', 'Units', 'centimeters', 'Position', [W / 2 - 3.0, 1.10, 6.0, 0.20]);
    bar_style(cb, 'Displacement magnitude, normalised to the peak (-)');
    label_cm(fig, 0.15, 1.20, sprintf('Deformation x%g (peak drawn %g mm)', d.scale, d.scale), 'left', 'middle');
    save_png(fig, fullfile(outdir, 'sim_fe_modes.png'));
end
end


function two_panel(work, outdir, prefix, name, w_cm, h_cm, ghost)
f = fullfile(work, [prefix name '.mat']);
if ~exist(f, 'file'), return; end
d = load(f);
fig = newfig(w_cm, h_cm);
P = d.V + d.scale * d.U;
if ghost, V0 = d.V; else, V0 = []; end
fields = {d.vm, d.umag};
limits = {[0 d.vmcap], [0 max(d.umag)]};
labels = {'von Mises stress (MPa), scale capped at P99.9', 'Displacement magnitude (mm)'};
pw = w_cm / 2;
for k = 1:2
    x0 = (k - 1) * pw;
    ax = axes(fig, 'Units', 'centimeters', 'Position', [x0 + 0.05, 1.85, pw - 0.1, h_cm - 1.90 - band()]);
    draw(ax, P, d.F, d.E, fields{k}, d.cam(k, :), V0);
    clim(ax, limits{k});
    cb = colorbar(ax, 'southoutside', 'Units', 'centimeters', 'Position', [x0 + pw / 2 - 2.6, 1.10, 5.2, 0.20]);
    bar_style(cb, labels{k});
    label_cm(fig, x0 + 0.1, h_cm - 0.05, sprintf('Deformation x%g', d.scale), 'left', 'top');
end
save_png(fig, fullfile(outdir, ['sim_fe_' name '.png']));
end


function fig = newfig(w_cm, h_cm)
fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'centimeters', 'Position', [1 1 w_cm h_cm], ...
    'PaperUnits', 'centimeters', 'PaperPosition', [0 0 w_cm h_cm], 'InvertHardcopy', 'off', 'Renderer', 'opengl');
try, fig.Theme = 'light'; catch, end
colormap(fig, parula(256));
end


function draw(ax, P, F, E, cdata, cam, V0)
% One patch of all surface triangles, interpolated colour; sharp edges of the part as thin dark lines. V0 (optional):
% undeformed vertices, whose sharp edges are drawn in light grey for reference.
hold(ax, 'on');
if ~isempty(V0)
    seg(ax, V0, E, [0.70 0.70 0.70], 0.25);
end
patch(ax, 'Faces', F, 'Vertices', P, 'FaceVertexCData', cdata(:), 'FaceColor', 'interp', 'EdgeColor', 'none', ...
    'FaceLighting', 'none');
seg(ax, P, E, [0.10 0.10 0.10], 0.3);
axis(ax, 'equal'); axis(ax, 'off'); axis(ax, 'tight');
camproj(ax, 'orthographic');
view(ax, cam(1), cam(2));
set(ax, 'FontName', 'Avenir', 'FontSize', 8, 'Clipping', 'off', 'Color', 'w');
end


function seg(ax, P, E, col, lw)
n = size(E, 1);
X = [P(E(:, 1), 1), P(E(:, 2), 1), nan(n, 1)]';
Y = [P(E(:, 1), 2), P(E(:, 2), 2), nan(n, 1)]';
Z = [P(E(:, 1), 3), P(E(:, 2), 3), nan(n, 1)]';
line(ax, X(:), Y(:), Z(:), 'Color', col, 'LineWidth', lw);
end


function bar_style(cb, label)
ink = [0.10 0.10 0.10];
cb.FontName = 'Avenir';
cb.FontSize = 8;
cb.Color = ink;
cb.Label.String = label;
cb.Label.FontName = 'Avenir';
cb.Label.FontSize = 8.5;
cb.Label.Color = ink;
cb.TickDirection = 'out';
cb.Box = 'off';
end


function h = band()
% Height (cm) of the label band kept free above every 3D panel.
h = 0.45;
end


function label_cm(fig, x, y, str, halign, valign)
% Text at (x, y) in figure centimetres, drawn on one invisible axes that spans the figure, so a label never sits on the
% part whatever camera a panel uses.
ov = findobj(fig, 'Type', 'axes', 'Tag', 'labels');
if isempty(ov)
    p = fig.Position;
    ov = axes(fig, 'Units', 'centimeters', 'Position', [0 0 p(3) p(4)], 'XLim', [0 p(3)], 'YLim', [0 p(4)], ...
        'Visible', 'off', 'Tag', 'labels', 'HitTest', 'off');
end
text(ov, x, y, str, 'FontName', 'Avenir', 'FontSize', 8.5, 'HorizontalAlignment', halign, ...
    'VerticalAlignment', valign, 'Color', [0.10 0.10 0.10], 'Interpreter', 'none', 'Clipping', 'off');
end


function save_png(fig, fn)
exportgraphics(fig, fn, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);
fprintf('wrote %s\n', fn);
end
