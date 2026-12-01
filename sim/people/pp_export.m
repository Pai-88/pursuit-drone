function pp_export(f, name)
%PP_EXPORT  Write docs/record/fig/<name>.pdf (vector) and <name>.png (300 dpi) from figure f, then close it.
%   The whole figure is exported at its own size (Padding 'figure'), as tools/figures/record/rec_export.m does.
out = fullfile(pp_root(), 'docs', 'record', 'fig');
if ~isfolder(out), mkdir(out); end
base = fullfile(out, name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white', 'Padding', 'figure');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white', 'Padding', 'figure');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
