function T = lt_steps(logfile)
%LT_STEPS  The parameters of each run of a stepped LTspice deck, from the ".step" lines of its log.
%   T(k).name = value for run k, in the order LTspice ran them (which is not always the order the deck lists).
txt = fileread(logfile);
lines = regexp(txt, '^\.step\s+(.*)$', 'tokens', 'lineanchors', 'dotexceptnewline');
T = struct([]);
for k = 1:numel(lines)
    pairs = regexp(lines{k}{1}, '(\w+)=([-+0-9.eE]+)', 'tokens');
    for j = 1:numel(pairs)
        T(k).(lower(pairs{j}{1})) = str2double(pairs{j}{2});
    end
end
end
