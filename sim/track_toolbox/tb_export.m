function tb_export(f, name)
%TB_EXPORT  docs/record/fig/<name>.pdf (vector) and .png (300 dpi), the whole figure at its own size, as rec_export.m.
root = fileparts(fileparts(fileparts(mfilename('fullpath'))));
base = fullfile(root, 'docs', 'record', 'fig', name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white', 'Padding', 'figure');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white', 'Padding', 'figure');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
