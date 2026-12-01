function T = lt_read(P, name)
%LT_READ  Table from sim/electrical/ltspice/out/<name>.csv (header names kept, text as strings).
f = fullfile(P.out, [name '.csv']);
if ~exist(f, 'file')
    error('lt_read:missing', '%s not found: run sim/electrical/ltspice/run_lt.py first', f);
end
T = readtable(f, 'VariableNamingRule', 'preserve', 'TextType', 'string');
end
