function P = lt_raw(file)
%LT_RAW  Read an LTspice or ngspice raw file: one struct per plot in the file.
%   P = lt_raw(file) returns a struct array with fields
%     title, plotname, flags   header text
%     names                    cell array of variable names, the sweep variable first
%     data                     points x variables (complex for an AC analysis)
%     runs                     cell array of row indices, one per run of a stepped sweep
%   LTspice writes a UTF-16 header and, with numdgt above 6, doubles for every variable (else the sweep variable
%   as a double and the rest as singles; complex data as complex doubles). ngspice writes an ASCII header and
%   doubles; a file written with appendwrite holds several plots one after the other.
%   Nothing here is a measurement: these are the simulators' own output files.
fid = fopen(file, 'r', 'ieee-le');
if fid < 0
    error('lt_raw:missing', '%s not found: run sim/electrical/run_onboard.sh first', file);
end
b = fread(fid, inf, 'uint8=>uint8')';
fclose(fid);
wide = numel(b) > 1 && b(2) == 0;              % LTspice: UTF-16LE header
if wide
    mark = uint8(reshape([double('Binary:') 10; zeros(1, 8)], 1, []));
else
    mark = uint8([double('Binary:') 10]);
end
P = struct('title', {}, 'plotname', {}, 'flags', {}, 'names', {}, 'data', {}, 'runs', {});
pos = 1;
while pos < numel(b)
    k = strfind(b(pos:end), mark);
    if isempty(k), break; end
    k = k(1) + pos - 1;
    hb = b(pos:k - 1);
    if wide
        head = native2unicode(hb, 'UTF-16LE');
    else
        head = char(hb);
    end
    head = strrep(head, char(13), '');
    nvar = sscanf(tok(head, 'No\. Variables:\s*(\d+)'), '%d');
    npts = sscanf(tok(head, 'No\. Points:\s*(\d+)'), '%d');
    flags = strtrim(tok(head, 'Flags:([^\n]*)'));
    names = regexp(extractAfter(head, 'Variables:'), '\n\s*\d+\s+(\S+)', 'tokens');
    names = cellfun(@(c) c{1}, names, 'UniformOutput', false);
    names = names(1:nvar);
    iscx = contains(flags, 'complex');
    q = k + numel(mark);
    if iscx
        nb = npts * nvar * 16;
        v = typecast(b(q:q + nb - 1), 'double');
        v = reshape(v, 2, nvar, npts);
        d = reshape(complex(v(1, :, :), v(2, :, :)), nvar, npts).';
    elseif ~wide || contains(flags, 'double')
        nb = npts * nvar * 8;
        d = reshape(typecast(b(q:q + nb - 1), 'double'), nvar, npts).';
    else
        rowb = 8 + 4 * (nvar - 1);
        nb = npts * rowb;
        raw = reshape(b(q:q + nb - 1), rowb, npts);
        d = zeros(npts, nvar);
        d(:, 1) = typecast(reshape(raw(1:8, :), 1, []), 'double').';
        if nvar > 1
            s = typecast(reshape(raw(9:end, :), 1, []), 'single');
            d(:, 2:end) = double(reshape(s, nvar - 1, npts).');
        end
    end
    x = real(d(:, 1));
    if strcmpi(names{1}, 'time')
        x = abs(x);                            % LTspice marks some time points with a sign
        d(:, 1) = x;
    end
    % a stepped sweep restarts its axis at its first value for every run (rising or falling sweeps alike)
    starts = find(abs(x - x(1)) <= 1e-9 * max(abs(x(1)), 1e-12));
    starts = starts([true; diff(starts) > 1]);
    edges = [starts(:); npts + 1];
    runs = arrayfun(@(i) (edges(i):edges(i + 1) - 1).', 1:numel(edges) - 1, 'UniformOutput', false);
    P(end + 1) = struct('title', strtrim(tok(head, 'Title:([^\n]*)')), ...
        'plotname', strtrim(tok(head, 'Plotname:([^\n]*)')), ...
        'flags', flags, 'names', {names}, 'data', d, 'runs', {runs}); %#ok<AGROW>
    pos = q + nb;
    while pos <= numel(b) && any(b(pos) == [0 10 13 32])
        pos = pos + 1;                         % ngspice may pad between plots
    end
end
end

function t = tok(head, pat)
%TOK  First token of a regular expression in the header text ('' when absent).
t = regexp(head, pat, 'tokens', 'once');
if isempty(t), t = ''; else, t = t{1}; end
end
