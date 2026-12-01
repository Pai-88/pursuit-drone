function th_export(f, name)
%TH_EXPORT  Write docs/record/fig/<name>.pdf (vector) and .png (300 dpi), close f.
out = fullfile(th_root(), 'docs', 'record', 'fig');
if ~exist(out, 'dir'), mkdir(out); end
exportgraphics(f, fullfile(out, [name '.pdf']), 'ContentType', 'vector', ...
               'BackgroundColor', 'white');
exportgraphics(f, fullfile(out, [name '.png']), 'Resolution', 300, ...
               'BackgroundColor', 'white');
close(f);
fprintf('wrote %s.pdf and .png\n', fullfile(out, name));
end
