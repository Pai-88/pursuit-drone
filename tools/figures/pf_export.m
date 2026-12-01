function pf_export(f, name)
%PF_EXPORT  Write docs/media/<name>.png from figure f and close it.
S = pf_style();
out = fullfile(pf_root(), 'docs', 'media', [name '.png']);
exportgraphics(f, out, 'Resolution', S.dpi, 'BackgroundColor', 'white');
close(f);
fprintf('wrote %s\n', out);
end
