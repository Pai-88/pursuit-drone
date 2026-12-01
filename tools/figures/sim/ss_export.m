function ss_export(f, name)
%SS_EXPORT  Write docs/record/fig/<name>.pdf (vector) and .png (300 dpi), then close the figure.
P = ss_paths();
exportgraphics(f, fullfile(P.fig, [name '.pdf']), 'ContentType', 'vector', 'BackgroundColor', 'white');
exportgraphics(f, fullfile(P.fig, [name '.png']), 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
fprintf('wrote %s.{pdf,png}\n', fullfile(P.fig, name));
end
