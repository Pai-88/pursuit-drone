function ht_export(f, name, vec)
%HT_EXPORT  Write docs/record/fig/<name>.pdf (vector unless vec is false) and .png (300 dpi).
%   A raster figure (vec false, the 3D field) is written as the 300 dpi PNG first; its PDF is that
%   same picture on a page of its own size, so the PDF has the PNG's tight crop and stays inside
%   the 483 pt page width.
if nargin < 3, vec = true; end
out = fullfile(ht_root(), 'docs', 'record', 'fig');
if ~exist(out, 'dir'), mkdir(out); end
png = fullfile(out, [name '.png']); pdf = fullfile(out, [name '.pdf']);
exportgraphics(f, png, 'Resolution', 300, 'BackgroundColor', 'white');
if vec
    exportgraphics(f, pdf, 'ContentType', 'vector', 'BackgroundColor', 'white', 'Resolution', 300);
else
    img = imread(png); [h, w, ~] = size(img);
    g = figure('Visible', 'off', 'Color', 'w', 'Units', 'points', 'Position', [0 0 w h] * 72 / 300);
    a = axes(g, 'Position', [0 0 1 1]);
    image(a, img); axis(a, 'image'); axis(a, 'off');
    exportgraphics(g, pdf, 'ContentType', 'image', 'BackgroundColor', 'white', 'Resolution', 300);
    close(g);
end
close(f);
fprintf('wrote %s.pdf and .png\n', fullfile(out, name));
end
