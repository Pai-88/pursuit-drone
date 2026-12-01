function rec_export(f, name)
%REC_EXPORT  Write docs/record/fig/<name>.pdf (vector) and <name>.png (300 dpi) from figure f and close it.
%   The whole figure is exported at its own size, not cropped to the ink, so every chart of one size prints at the
%   same scale and its text at the size it was set.
out = fullfile(pf_root(), 'docs', 'record', 'fig');
if ~isfolder(out), mkdir(out); end
base = fullfile(out, name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white', 'Padding', 'figure');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white', 'Padding', 'figure');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
