function el_export(f, P, topic)
%EL_EXPORT  Write docs/record/fig/sim_el_<topic>.pdf (vector) and .png (300 dpi), then close.
base = fullfile(P.fig, ['sim_el_' topic]);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
