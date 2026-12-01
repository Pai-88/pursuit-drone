function fig_safe_force_time(P, K)
%FIG_SAFE_FORCE_TIME  docs/record/fig/safe_force_time.pdf and .png
%   Force against time when the guard ring meets a forehead. Top: the guard (FE squeeze stiffness at azimuth 0)
%   and the head (ISO/TS 15066) as two springs in series, for the drift, follow and follow-fault speeds; each
%   curve turns dashed where it passes the lower end of the guard's estimated strength. Bottom: the same speeds
%   once the guard has cracked through, the rigid motor and frame against the head alone.

S = pf_style();
id = {'drift', 'follow', 'follow', 'fault12'};
which = [1 1 2 1];                                    % central or upper speed of the case
names = {'drift', 'person stops', 'fastest follow', 'follow fault'};
v = zeros(1, 4);
for i = 1:4, v(i) = K(strcmp({K.id}, id{i})).v(which(i)); end
h = pp_contact(P, v, 'guard', 'skull and forehead');
cols = {S.mid, S.dark, S.dark, S.accent};
lws = [1.0 1.0 1.0 S.lw];
Fs = h.F_strength;
Fhit = [P.gap_worst, P.gap_nom] / P.gapclose_az0;     % squeeze that puts the blade on the wall, azimuth 0

f = pf_figure(6.2, 5.6);
% ------------------------------------------------------------------ guard and head in series
ax = pf_axes(f, [0.10 0.585 0.56 0.37]);
T = h.T_el * 1e3; t = linspace(0, T, 400);
yl = [0 70]; xl = [0 14];
fill(ax, [xl(1) xl(2) xl(2) xl(1)], [Fs(1) Fs(1) Fs(2) Fs(2)], S.grid, 'EdgeColor', 'none');
for j = 1:2
    plot(ax, xl, Fhit(j) * [1 1], ':', 'Color', S.mid, 'LineWidth', 0.8);
end
for i = 1:4
    F = h.F_el(i) * sin(pi * t / T);
    above = F > Fs(1);                                % past the lower end of the guard's strength: dashed
    Fa = F; Fa(above) = NaN;
    Fb = F; Fb(~above) = NaN;
    j = find(above);
    if ~isempty(j), Fb(j(1) - 1) = F(j(1) - 1); Fb(j(end) + 1) = F(j(end) + 1); end
    plot(ax, t, Fa, '-', 'Color', cols{i}, 'LineWidth', lws(i));
    plot(ax, t, Fb, '--', 'Color', cols{i}, 'LineWidth', lws(i));
end
xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
ylabel(ax, 'force (N)'); xlabel(ax, 'time from first contact (ms)');
lbl = [arrayfun(@(i) sprintf('%s, %.2g m/s, %.0f N', names{i}, v(i), h.F_el(i)), 1:4, 'UniformOutput', false), ...
       {sprintf('guard cracks, %.0f to %.0f N', Fs), sprintf('blade on the wall, %.1f N', Fhit(2)), ...
        sprintf('same, worst-case gap, %.1f N', Fhit(1))}];
pf_endlabels(ax, xl(2) * ones(1, 7), [h.F_el, mean(Fs), Fhit(2), Fhit(1)], lbl, ...
             [cols, {S.mid, S.mid, S.mid}], 10.5);
pf_label(ax, 0.25, yl(2), sprintf('guard and head in series, %.1f N/mm; dashed past the guard''s strength', ...
         h.k_series), S.ink, 'left', 'top', 0, -2);

% ------------------------------------------------------------------ rigid bound
ax2 = pf_axes(f, [0.10 0.105 0.56 0.37]);
T2 = h.T_rigid * 1e3; t2 = linspace(0, T2, 300);
yl2 = [0 340]; xl2 = [0 3];
b = P.body(strcmp({P.body.name}, 'skull and forehead')); c = P.body(strcmp({P.body.name}, 'face'));
plot(ax2, xl2, b.F * [1 1], '--', 'Color', S.mid, 'LineWidth', 0.8);
plot(ax2, xl2, c.F * [1 1], '--', 'Color', S.mid, 'LineWidth', 0.8);
for i = 2:4
    plot(ax2, t2, h.F_rigid(i) * sin(pi * t2 / T2), '-', 'Color', cols{i}, 'LineWidth', lws(i));
end
xlim(ax2, xl2); ylim(ax2, yl2);
ax2.YGrid = 'on';
xlabel(ax2, 'time from first contact (ms)'); ylabel(ax2, 'force (N)');
lbl = [arrayfun(@(i) sprintf('%s, %.2g m/s, %.0f N', names{i}, v(i), h.F_rigid(i)), 2:4, 'UniformOutput', false), ...
       {sprintf('pain onset, forehead, %d N', b.F), sprintf('pain onset, face, %d N', c.F)}];
pf_endlabels(ax2, xl2(2) * ones(1, 5), [h.F_rigid(2:4), b.F, c.F], lbl, [cols(2:4), {S.mid, S.mid}], 10.5);
pf_label(ax2, 0.05, yl2(2), sprintf('guard cracked through: frame against the head, %d N/mm', b.k), ...
         S.ink, 'left', 'top', 0, -2);

annotation(f, 'textbox', [0.008 0.004 0.98 0.03], 'String', ...
    'estimate: undamped two-spring contact, 110.2 g aircraft, frame FE and the ISO/TS 15066 body model', ...
    'EdgeColor', 'none', 'Color', S.mid, 'FontName', S.font, 'FontSize', S.fs - 0.5, ...
    'VerticalAlignment', 'bottom', 'Margin', 0);
pp_export(f, 'safe_force_time');
end
