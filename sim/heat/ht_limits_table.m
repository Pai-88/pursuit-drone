function LT = ht_limits_table(p, R, names, MC, KF, KB, WS, TL) %#ok<INUSD>
%HT_LIMITS_TABLE  Every limit against its hottest scenario (locked rotor kept apart), the Monte
%   Carlo spread at 25 C and the 35 C worst-case stacks.
%   Columns: component, limit_C, node, scenario (hottest, nominal inputs), peak_C, margin_K,
%   t_to_limit_min (from the start of that scenario; NaN if not reached), mc_case, mc_p50_C,
%   mc_p95_C, mc_p_exceed (share of draws over the limit), worst_stack_C, locked_cap_peak_C
%   (locked rotor with the drive limit working), mc_p5_C, rss_stack_C, repeated_bursts_peak_C.
%   A limit shared by several nodes (the PLA canopy strips and the saddles) takes the hottest of
%   them at every step: in time, draw by draw in the Monte Carlo, and in each stack.
L = {'PLA motor seat, creep onset', p.lim.seat(1), {'seat'};
     'PLA motor seat, glass transition', p.lim.seat(2), {'seat'};
     'magnets, N grade', p.lim.magnet(1), {'magnets'};
     'magnets, H grade', p.lim.magnet(2), {'magnets'};
     'winding enamel, class F', p.lim.enamel(1), {'winding'};
     'MOSFET junction', p.lim.fet, {'fet'};
     'VTX', p.lim.vtx, {'vtx'};
     'flight board MCU', p.lim.pcb, {'pcb'};
     'ESP32-S3R8, 65 C rating', p.lim.esp(1), {'esp'};
     'ESP32-S3, 85 C', p.lim.esp(2), {'esp'};
     'cell', p.lim.cell, {'cell'};
     'PLA canopy and saddles', p.lim.canopy, {'canopy', 'saddle'};
     'PLA camera cradle', p.lim.cradle, {'cradle'}};
use = ~startsWith(names, 'locked') & ~strcmp(names, 'vendor') & ~strcmp(names, 'bursts');
ib = find(strcmp(names, 'bursts'));
idx = find(use);
lk = find(strcmp(names, 'locked_cap'));
hot = @(o, keys) max(cellfun(@(q) o.key.peak.(q), keys));
rows = cell(size(L, 1), 16);
for i = 1:size(L, 1)
    keys = L{i, 3}; lim = L{i, 2};
    pk = cellfun(@(o) hot(o, keys), R(idx));
    [pmax, j] = max(pk); o = R{idx(j)};
    v = -inf(size(o.t));
    for q = keys, v = max(v, o.key.s.(q{1})); end
    k = find(v >= lim, 1); tl = NaN;
    if ~isempty(k), tl = o.t(k) / 60; end
    onb = all(ismember(keys, KB)); onf = all(ismember(keys, KF));
    if (startsWith(names{idx(j)}, 'bench') && onb) || ~onf
        mcv = max(MC.B(:, ismember(KB, keys)), [], 2); mcc = 'bench, steady, 25 C';
        ws = max(cellfun(@(q) WS.(['bench_' q]), keys));
        rs = max(cellfun(@(q) WS.(['rss_bench_' q]), keys));
    else
        mcv = max(MC.F(:, ismember(KF, keys)), [], 2); mcc = 'flight and soak, 25 C';
        ws = max(cellfun(@(q) WS.(q), keys));
        rs = max(cellfun(@(q) WS.(['rss_' q]), keys));
    end
    mcv = mcv(isfinite(mcv));
    rows(i, :) = {L{i, 1}, lim, strjoin(keys, ' and '), names{idx(j)}, pmax, lim - pmax, tl, mcc, ...
        ht_prc(mcv, 50), ht_prc(mcv, 95), mean(mcv > lim), ws, hot(R{lk}, keys), ht_prc(mcv, 5), rs, ...
        hot(R{ib}, keys)};
end
LT = cell2table(rows, 'VariableNames', {'component', 'limit_C', 'node', 'scenario', 'peak_C', 'margin_K', ...
    't_to_limit_min', 'mc_case', 'mc_p50_C', 'mc_p95_C', 'mc_p_exceed', 'worst_stack_C', ...
    'locked_cap_peak_C', 'mc_p5_C', 'rss_stack_C', 'repeated_bursts_peak_C'});
end
