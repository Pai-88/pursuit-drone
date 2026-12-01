function ht_fig_locked(R, names, p)
%HT_FIG_LOCKED  docs/record/fig/heat_locked.pdf and .png
%   Jammed motor after a crash at minute 10 of a hover (25 C): winding, PLA seat and ESC MOSFETs
%   against time from the crash, log time, for the ESC start limit working (10 % drive) and
%   ignored (70 % during the 2.3 s recovery, then 30 % or 70 % on the floor); and the 70 % case
%   with the pilot's disarm 5 s after the crash, run on for 10 min powered on the floor.
S = pf_style();
f = pf_figure(6.70, 5.10);
cases = {'locked_cap', 'locked30', 'locked70'};
clab = {'limit working', 'ignored, 30 %', 'ignored, 70 %'};
col = {S.accent, S.dark, S.ink}; sty = {'-', '-', '--'}; lw = [1.6 1.1 1.0];
pan = {'winding', 'winding of the jammed motor', [p.lim.enamel], {'class F 155', 'class H 180'};
       'seat', 'PLA seat of the jammed motor', p.lim.seat, {'PLA 55', 'PLA 60'};
       'fet', 'its ESC MOSFETs', p.lim.fet, {'junction 150'}};
pos = {[0.085 0.585 0.27 0.37], [0.575 0.585 0.27 0.37], [0.085 0.095 0.27 0.37], [0.575 0.095 0.27 0.37]};
xl = [0.05 900];
for k = 1:3
    ax = pf_axes(f, pos{k});
    set(ax, 'XScale', 'log');
    yl = [20 470];
    for j = 1:numel(pan{k, 3})
        plot(ax, xl, pan{k, 3}(j) * [1 1], '--', 'Color', S.mid, 'LineWidth', 0.7);
    end
    ye = []; labs = {}; cl = {};
    for c = 1:3
        o = R{strcmp(names, cases{c})};
        t = o.t - 600; m = t > 0;
        v = o.key.g1.(pan{k, 1});
        if strcmp(pan{k, 1}, 'fet'), v = o.T(o.M.gid{1}.F, :); end
        vp = v(m); vp(vp > 400) = NaN;                 % stop off-scale lines at 400 C, below the label
        plot(ax, t(m), vp, sty{c}, 'Color', col{c}, 'LineWidth', lw(c));
        tt = t(m); vv = v(m);
        ie = find(tt <= xl(2), 1, 'last');
        ye(end + 1) = min(vv(ie), 400); labs{end + 1} = clab{c}; cl{end + 1} = col{c}; %#ok<AGROW>
    end
    xlim(ax, xl); ylim(ax, yl); ax.YGrid = 'on';
    xticks(ax, [0.1 1 10 100]); xticklabels(ax, {'0.1', '1', '10', '100'});
    yticks(ax, 0:100:400);
    if k == 3, xlabel(ax, 'time after the crash (s)'); end
    ylabel(ax, 'temperature (C)');
    text(ax, xl(1), yl(2), ['  ' pan{k, 2}], 'Color', S.ink, 'VerticalAlignment', 'top', 'FontSize', S.fs);
    pf_endlabels(ax, xl(2) * ones(1, numel(ye) + numel(pan{k, 3})), [ye, pan{k, 3}], ...
        [labs, pan{k, 4}], [cl, repmat({S.mid}, 1, numel(pan{k, 3}))], 9.5);
end
% disarmed after 5 s
ax = pf_axes(f, pos{4});
o = R{strcmp(names, 'locked70d5')};
t = o.t - 600; m = t > 0;
set(ax, 'XScale', 'log');
q = {'winding', 'seat', 'magnets'}; ql = {'winding', 'PLA seat', 'magnets'};
qc = {S.dark, S.accent, S.mid}; qw = [1.1 1.6 1.1];
xl2 = [0.05 600]; yl = [20 160];
patch(ax, xl2([1 2 2 1]), [p.lim.seat(1) p.lim.seat(1) p.lim.seat(2) p.lim.seat(2)], S.grid, 'EdgeColor', 'none');
plot(ax, [5 5], [yl(1), yl(1) + 0.88 * diff(yl)], ':', 'Color', S.light, 'LineWidth', 0.8);   % stops under the case label
ye = zeros(1, 3); lb = cell(1, 3);
for j = 1:3
    v = o.key.g1.(q{j});
    plot(ax, t(m), v(m), '-', 'Color', qc{j}, 'LineWidth', qw(j));
    ye(j) = v(find(t <= xl2(2), 1, 'last'));
    lb{j} = sprintf('%s %.0f', ql{j}, max(v(m)));
end
xlim(ax, xl2); ylim(ax, yl); ax.YGrid = 'on';
xticks(ax, [0.1 1 10 100]); xticklabels(ax, {'0.1', '1', '10', '100'});
xlabel(ax, 'time after the crash (s)');
text(ax, xl2(1), yl(2), '  70 % drive, disarmed at 5 s (peaks)', 'Color', S.ink, 'VerticalAlignment', 'top', 'FontSize', S.fs);
pf_label(ax, 5, yl(1), 'disarm', S.mid, 'left', 'bottom', 2, 1);
pf_endlabels(ax, xl2(2) * ones(1, 4), [ye, mean(p.lim.seat)], [lb, {'PLA 55 to 60'}], [qc, {S.mid}], 9.5);
ht_export(f, 'heat_locked');
end
