function M = lt_ng(P, name)
%LT_NG  Numeric table sim/electrical/out/<name>.csv (the ngspice results), header line skipped.
f = fullfile(P.ng, [name '.csv']);
if ~exist(f, 'file')
    error('lt_ng:missing', '%s not found: run sim/electrical/run_all.sh first', f);
end
M = readmatrix(f, 'FileType', 'text', 'NumHeaderLines', 1);
end
