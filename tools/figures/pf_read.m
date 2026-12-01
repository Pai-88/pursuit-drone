function T = pf_read(name)
%PF_READ  Read docs/media/<name>.csv (long format: panel, series, x, y).
p = fullfile(pf_root(), 'docs', 'media', [name '.csv']);
o = detectImportOptions(p);
o = setvartype(o, {'panel', 'series'}, 'string');
o = setvartype(o, {'x', 'y'}, 'double');
T = readtable(p, o);
end
