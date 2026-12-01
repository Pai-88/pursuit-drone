function M = el_read(P, name)
%EL_READ  Numeric table sim/electrical/out/<name>.csv, header line skipped.
f = fullfile(P.out, [name '.csv']);
if ~exist(f, 'file')
    error('el_read:missing', '%s not found: run sim/electrical/run_all.sh first', f);
end
M = readmatrix(f, 'FileType', 'text', 'NumHeaderLines', 1);
end
