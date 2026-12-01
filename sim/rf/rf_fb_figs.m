function rf_fb_figs()
%RF_FB_FIGS  Figures of the final-build antenna study, from the Antenna Toolbox's own plotting functions.
%   fig_fb/rf_fb_geometry   the two solved meshes with the packs (trisurf of the STL), standing up | lying, same limits
%   fig_fb/rf_fb_pattern3d  pattern() 3-D gain in dBi at 2.44 GHz, one colour scale
%   fig_fb/rf_fb_azimuth    patternAzimuth() at the 10 m pilot elevation (total) with the vertical polarisation
%                           from pattern(..., 'Polarization', 'V'), one magnitude scale
%   fig_fb/rf_fb_elevation  patternElevation() in the nose-tail plane (az 0) and the side plane (az 90)
%   Each as .png and .pdf. White background, default fonts, the case as the only title.

S = rf_fb_inputs();
L = load(fullfile(S.resdir, 'rf_fb_solve.mat'));
R = L.R;
pick = @(c) find(strcmp({R.case}, c) & [R.packs] == 1 & [R.refine] == 1, 1);
idx = [pick('up') pick('lie')];
labels = {'standing up', 'lying along the frame'};
tags = {'up', 'lie'};
ants = cell(1,2);
for k = 1:2
    a = customAntennaStl('FileName', R(idx(k)).stl, 'Units', 'm', 'UseFileAsMesh', 1);
    createFeed(a, R(idx(k)).feed*1e-3, 1);
    ants{k} = a;
end
f0 = S.f0;

% ------------------------------------------------------------------ geometry ----
% The mesh each solve used, read back from its STL, with the feed edge marked. The toolbox's show() of these meshes
% drew stray edges across the whole view in this headless session (data checked: no mesh edge over 6.1 mm), so the
% same triangles are drawn here with trisurf, one figure per case at identical limits and view, then tiled.
img = cell(1,2);
for k = 1:2
    TR = stlread(R(idx(k)).stl);
    P = TR.Points*1e3; T = TR.ConnectivityList;
    fs = figure('Color', 'w', 'Position', [100 100 900 700]);
    try, theme(fs, 'light'); catch, end
    ax = axes(fs); hold(ax, 'on');
    trisurf(T, P(:,1), P(:,2), P(:,3), 'Parent', ax, 'FaceColor', [0.93 0.72 0.25], 'EdgeColor', [0.35 0.35 0.35], ...
        'LineWidth', 0.25);
    fp = R(idx(k)).feed;
    plot3(ax, fp(1), fp(2), fp(3), 'o', 'MarkerSize', 7, 'MarkerFaceColor', [0.85 0.1 0.1], 'MarkerEdgeColor', 'k');
    axis(ax, 'equal'); grid(ax, 'on'); box(ax, 'on');
    xlim(ax, [-80 60]); ylim(ax, [-60 62]); zlim(ax, [0 40]);
    view(ax, [-135 28]);
    xlabel(ax, 'x (mm)'); ylabel(ax, 'y (mm)'); zlabel(ax, 'z (mm)');
    title(ax, sprintf('%s (feed marked)', labels{k}), 'FontWeight', 'normal');
    tmp = fullfile(S.figdir, sprintf('rf_fb_geometry_%s.png', tags{k}));
    exportgraphics(fs, tmp, 'Resolution', 200, 'BackgroundColor', 'white');
    img{k} = imread(tmp); delete(tmp);
    close(fs);
end
tile(S, img, 'rf_fb_geometry');

% ------------------------------------------------------------------ 3-D gain ----
cl = [-15 5];
img = cell(1,2);
for k = 1:2
    fs = figure('Color', 'w', 'Position', [100 100 800 700]);
    try, theme(fs, 'light'); catch, end
    pattern(ants{k}, f0);
    for ax = findobj(fs, 'Type', 'axes').'
        set(ax, 'Color', 'w', 'XColor', 'k', 'YColor', 'k', 'ZColor', 'k');
        try, clim(ax, cl); catch, end
    end
    for t = findobj(fs, 'Type', 'text').', t.Color = 'k'; end
    for h = findobj(fs, 'Type', 'patch').'              % the antenna overlay (model span 0.1316 m) is dropped
        v = h.Vertices; if isempty(v), continue; end
        sp = max(max(v, [], 1) - min(v, [], 1));
        if abs(sp - 0.1316)/0.1316 < 0.02, delete(h); end
    end
    axs = findobj(fs, 'Type', 'axes');                    % keep only the axes that holds the pattern surface
    ns = arrayfun(@(x) numel(findobj(x, 'Type', 'surface')), axs);
    [~, keep] = max(ns); delete(axs(setdiff(1:numel(axs), keep)));
    delete(findall(fs, 'Type', 'uipanel')); delete(findall(fs, 'Type', 'rectangleshape'));   % the inset's frame
    cb = findobj(fs, 'Type', 'colorbar');
    for c = cb.', c.Color = 'k'; c.Limits = cl; c.Label.String = 'gain (dBi)'; end
    annotation(fs, 'textbox', [0.02 0.93 0.6 0.06], 'String', labels{k}, 'EdgeColor', 'none', 'Color', 'k');
    tmp = fullfile(S.figdir, sprintf('rf_fb_pattern3d_%s.png', tags{k}));
    exportgraphics(fs, tmp, 'Resolution', 200, 'BackgroundColor', 'white');
    img{k} = imread(tmp); delete(tmp);
    close(fs);
end
tile(S, img, 'rf_fb_pattern3d');

% ------------------------------------------------------------ azimuth cuts ----
el10 = S.el_pilot(S.dist == 10);
az = -180:1:180;
ml = [-25 10];
fc = figure('Color', 'w', 'Position', [100 100 1300 620]);
try, theme(fc, 'light'); catch, end
for k = 1:2
    dt = patternAzimuth(ants{k}, f0, el10, 'Azimuth', az);
    dv = pattern(ants{k}, f0, az, el10, 'Polarization', 'V');
    subplot(1, 2, k);
    p = polarpattern(az, [dt(:) dv(:)], 'MagnitudeLim', ml, 'MagnitudeTick', -25:5:10, ...
        'TitleBottom', sprintf('%s: gain (dBi) against azimuth (deg), elevation %.1f deg', labels{k}, el10));
    p.LegendLabels = {'total', 'vertical polarisation'}; p.LegendVisible = 1;
end
out(fc, S, 'rf_fb_azimuth');

% ---------------------------------------------------------- elevation cuts ----
elv = -180:1:180;
fc = figure('Color', 'w', 'Position', [100 100 1300 620]);
try, theme(fc, 'light'); catch, end
for k = 1:2
    e0 = patternElevation(ants{k}, f0, 0, 'Elevation', elv);
    e90 = patternElevation(ants{k}, f0, 90, 'Elevation', elv);
    subplot(1, 2, k);
    p = polarpattern(elv, [e0(:) e90(:)], 'MagnitudeLim', ml, 'MagnitudeTick', -25:5:10, ...
        'TitleBottom', sprintf('%s: gain (dBi) against elevation (deg)', labels{k}));
    p.LegendLabels = {'az 0 (nose-tail plane)', 'az 90 (side plane)'}; p.LegendVisible = 1;
end
out(fc, S, 'rf_fb_elevation');
fprintf('rf_fb_figs: wrote %s\n', S.figdir);
end

function tile(S, img, name)
h = max(cellfun(@(a) size(a,1), img));
for k = 1:numel(img)                      % pad to one height, white
    a = img{k}; if size(a,3) == 1, a = repmat(a, 1, 1, 3); end
    img{k} = [a; 255*ones(h - size(a,1), size(a,2), 3, 'like', a)];
end
T = [img{:}];
base = fullfile(S.figdir, name);
imwrite(T, [base '.png']);
f = figure('Color', 'w', 'Visible', 'off', 'Units', 'pixels', 'Position', [0 0 size(T,2)/2 size(T,1)/2]);
ax = axes(f, 'Position', [0 0 1 1]); image(ax, T); axis(ax, 'image', 'off');
exportgraphics(f, [base '.pdf'], 'ContentType', 'image', 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
end

function out(f, S, name)
f.Color = 'w';
base = fullfile(S.figdir, name);
exportgraphics(f, [base '.png'], 'Resolution', 200, 'BackgroundColor', 'white');
exportgraphics(f, [base '.pdf'], 'ContentType', 'image', 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
end
