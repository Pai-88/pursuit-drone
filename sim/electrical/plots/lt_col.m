function y = lt_col(R, run, name)
%LT_COL  Column NAME (case-insensitive) of run RUN of a raw struct from lt_raw; the sweep axis for 'x'.
if strcmpi(name, 'x')
    y = R.data(R.runs{run}, 1);
    return
end
k = find(strcmpi(R.names, name), 1);
if isempty(k)
    error('lt_col:missing', 'no variable %s in %s (has %s)', name, R.plotname, strjoin(R.names, ', '));
end
y = R.data(R.runs{run}, k);
end
