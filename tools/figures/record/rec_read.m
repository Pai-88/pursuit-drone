function T = rec_read(name)
%REC_READ  Read docs/record/fig/data/<name>.csv (long format: panel, series, x, y, label).
%   Written by tools/figures/record/prep_record.py. pf_get and pf_meta work on the table; label is "" where a row
%   has none.
p = fullfile(pf_root(), 'docs', 'record', 'fig', 'data', [name '.csv']);
if ~isfile(p)
    error('rec_read:missing', '%s is missing: run tools/figures/record/prep_record.py first.', p);
end
o = delimitedTextImportOptions('NumVariables', 5, 'DataLines', 2, 'Delimiter', ',');
o.VariableNames = {'panel', 'series', 'x', 'y', 'label'};
o.VariableTypes = {'string', 'string', 'double', 'double', 'string'};
T = readtable(p, o);
T.label(ismissing(T.label)) = "";
end
