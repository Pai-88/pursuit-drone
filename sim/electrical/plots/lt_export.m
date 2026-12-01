function lt_export(f, P, name)
%LT_EXPORT  Write docs/record/fig/<name>.pdf (vector) and .png (300 dpi), then close.
base = fullfile(P.fig, name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
