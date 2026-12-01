function rf_tb_figs()
%RF_TB_FIGS  The study's charts, drawn from the solver results: docs/record/fig/rf_tb_*.pdf and .png, house style.

S = rf_tb_inputs();
addpath(fullfile(S.root, 'tools', 'figures'));
st = pf_style();
A = load(fullfile(S.resdir, 'rf_tb_antenna.mat')); R = A.R; meta = A.meta;
B = load(fullfile(S.resdir, 'rf_tb_link.mat')); L = B.L;
C = load(fullfile(S.resdir, 'rf_tb_worst.mat')); W = C.W;
pick = @(c, w) R(strcmp({R.case}, c) & [R.cell] == w);

fig_model(S, st, pick);
fig_pattern(S, st, pick, meta);
fig_match(S, st, pick);
fig_margin(S, st, L, R, W);
fig_ray(S, st, L, W);
end

% ------------------------------------------------------------------------------ the model, plan and side ----
function fig_model(S, st, pick)
f = pf_figure(6.4, 5.0);
yl = [-88 42];
ax1 = pf_axes(f, [0.09 0.50 0.88 0.47]);
ax2 = pf_axes(f, [0.09 0.10 0.88 0.35]);
yc = S.cell_c(2) + [-1 1]*S.cell_l/2; rc = S.cell_r; b = S.board_l/2;
% plan: y across, x up
patch(ax1, [yc(1) yc(2) yc(2) yc(1)], [-rc -rc rc rc], st.light, 'EdgeColor', st.mid, 'LineWidth', 0.6);
patch(ax1, [-b b b -b], [-b -b b b], [0.93 0.93 0.93], 'FaceAlpha', 0.75, 'EdgeColor', st.dark, 'LineWidth', 0.6);
% side: y across, z up
th = S.cell_c(3) + [-rc rc];
patch(ax2, [yc(1) yc(2) yc(2) yc(1)], [th(1) th(1) th(2) th(2)], st.light, 'EdgeColor', st.mid, 'LineWidth', 0.6);
plot(ax2, [-b b], S.board_z*[1 1], '-', 'Color', st.dark, 'LineWidth', 1.6);
cs = {'pigtail', 'route', 'up'}; col = {st.mid, st.accent, st.ink}; ls = {'--', '-', '-'};
for i = 1:3
    r = pick(cs{i}, 1);
    plot(ax1, r.wire(:,2), r.wire(:,1), ls{i}, 'Color', col{i}, 'LineWidth', 1.1);
    plot(ax2, r.wire(:,2), r.wire(:,3), ls{i}, 'Color', col{i}, 'LineWidth', 1.1);
    plot(ax1, r.feed(2), r.feed(1), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', col{i}, 'MarkerEdgeColor', 'none');
    plot(ax2, r.feed(2), r.feed(3), 'o', 'MarkerSize', 3.5, 'MarkerFaceColor', col{i}, 'MarkerEdgeColor', 'none');
end
set(ax1, 'XLim', yl, 'YLim', [-24 30], 'DataAspectRatio', [1 1 1]);
set(ax2, 'XLim', yl, 'YLim', [0 40], 'DataAspectRatio', [1 1 1]);
ylabel(ax1, 'x, to the nose (mm)');
xlabel(ax2, 'y, to the left of the aircraft (mm)'); ylabel(ax2, 'z, up (mm)');
pf_label(ax1, 25.5, 0, 'cell', st.ink, 'center', 'middle');
pf_label(ax1, 0, -11.5, 'board', st.dark, 'center', 'middle');
pf_label(ax2, 12, S.cell_c(3), 'cell', st.ink, 'center', 'middle');
pf_label(ax2, 0, S.board_z, 'board', st.dark, 'center', 'top', 0, -2);
r = pick('pigtail', 1);
pf_label(ax1, -80, r.wire(end,1), 'pigtail as drawn: coax, then element', st.dark, 'left', 'bottom', 0, 3);
pf_label(ax1, -40, 3.5, '31 mm wire, drawn route', st.accent, 'right', 'middle');
pf_label(ax1, -16.5, 19, 'wire stood up, 15 deg out', st.ink, 'right', 'middle');
pf_label(ax2, -16.5, 37, 'wire stood up, 15 deg out', st.ink, 'right', 'middle');
pf_label(ax2, -31, 9, '31 mm wire, drawn route', st.accent, 'right', 'middle');
save_fig(f, S, 'rf_tb_model');
end

% -------------------------------------------------------------------------------- gain against azimuth ----
function fig_pattern(S, st, pick, meta)
f = pf_figure(6.4, 5.0);
el = meta.el_d(S.dist == 10);
cs = {'route', 'up'};
xn = {'pilot azimuth, wire on the drawn route', 'pilot azimuth, wire stood up at the pad'};
pos = {[0.09 0.56 0.39 0.40], [0.58 0.56 0.39 0.40]; [0.09 0.10 0.39 0.37], [0.58 0.10 0.39 0.37]};
ylim_all = [-38 6];
for c = 1:2
    for row = 1:2
        ax = pf_axes(f, pos{row, c});
        ax.YGrid = 'on';
        set(ax, 'XLim', [-180 180], 'YLim', ylim_all, 'XTick', [-180 -90 0 90 180], ...
            'XTickLabel', {'tail', '-y side', 'nose', '+y side', 'tail'});
        for v = [-90 0 90]
            plot(ax, [v v], ylim_all, ':', 'Color', st.light, 'LineWidth', 0.6);
        end
        hs = zeros(1, 2);
        for w = 0:1
            r = pick(cs{c}, w);
            if row == 1, D = r.D; else, D = r.Dv; end
            g = interp2(r.azv, r.elv, D, r.azv, el*ones(size(r.azv))) - r.mismatch_db;
            if w, cl = st.accent; lw = st.lw; else, cl = st.mid; lw = 0.9; end
            hs(w+1) = plot(ax, r.azv, g, '-', 'Color', cl, 'LineWidth', lw);
        end
        xlabel(ax, xn{c});
        if c == 1
            if row == 1, ylabel(ax, 'realized gain, any pol. (dBi)');
            else, ylabel(ax, 'realized gain, vertical (dBi)'); end
        end
        if row == 1 && c == 1
            pf_label(ax, -170, -27, 'with the cell', st.accent, 'left', 'middle');
            pf_label(ax, -170, -31, 'no cell', st.mid, 'left', 'middle');
        end
    end
end
save_fig(f, S, 'rf_tb_pattern');
end

% ------------------------------------------------------------------------------------ match across the band ----
function fig_match(S, st, pick)
f = pf_figure(4.6, 2.9);
ax = pf_axes(f, [0.12 0.17 0.60 0.78]);
ax.YGrid = 'on';
fb = S.fband/1e9; yl = [0 4];
patch(ax, [fb(1) fb(2) fb(2) fb(1)], [yl(1) yl(1) yl(2) yl(2)], [0.94 0.94 0.94], 'EdgeColor', 'none');
cs = {'route', 0, st.mid, 'wire, no cell'; 'route', 1, st.accent, 'wire, with the cell'; 'up', 1, st.ink, 'stood up, with the cell'};
xe = zeros(1, 3); ye = xe; lb = cell(1, 3); cl = lb;
for i = 1:3
    r = pick(cs{i,1}, cs{i,2});
    g = (r.Zsw - S.z0)./(r.Zsw + S.z0);
    m = -10*log10(1 - abs(g).^2);
    plot(ax, r.fsw/1e9, m, '-', 'Color', cs{i,3}, 'LineWidth', st.lw);
    xe(i) = r.fsw(end)/1e9; ye(i) = m(end); lb{i} = cs{i,4}; cl{i} = cs{i,3};
end
set(ax, 'XLim', [2.3 2.6], 'YLim', yl);
xlabel(ax, 'frequency (GHz)'); ylabel(ax, 'mismatch loss into 50 ohm (dB)');
pf_label(ax, mean(fb), yl(2), 'ELRS band', st.mid, 'center', 'top', 0, -2);
pf_endlabels(ax, xe, ye, lb, cl, 10);
save_fig(f, S, 'rf_tb_match');
end

% ------------------------------------------------------------------------------- budget against distance ----
function fig_margin(S, st, L, R, W)
f = pf_figure(6.4, 3.7);
ax = pf_axes(f, [0.09 0.14 0.58 0.82]);
i = find(strcmp({R.case}, 'route') & [R.cell] == 1);
set(ax, 'XScale', 'log', 'XLim', [2 20], 'YLim', [0 75], 'XTick', S.dist, 'XTickLabel', compose('%g', S.dist));
ax.YGrid = 'on';
nm = {'line of sight, polarisation matched', 'line of sight, radio upright', 'radio upright, person between', 'obstructed, person between'};
cl = {st.mid, st.accent, st.dark, st.ink};
q = W.table(strcmp(W.table.case, 'route') & W.table.cell == 1 & W.table.ptx_dbm == S.ptx(1), :);
ye = zeros(1, 4);
for s = 1:4
    m = squeeze(L.Mg(i, s, :, :, 1));          % nose, side, side, tail x distances, 25 mW
    hi = max(m, [], 1);
    lo = zeros(size(hi));
    for k = 1:numel(S.dist)
        lo(k) = q.margin_db(strcmp(q.scenario, L.scn{s}) & q.dist_m == S.dist(k));   % worst heading over 360 deg
    end
    patch(ax, [S.dist fliplr(S.dist)], [lo fliplr(hi)], cl{s}, 'FaceAlpha', 0.12, 'EdgeColor', 'none');
    plot(ax, S.dist, lo, '-o', 'Color', cl{s}, 'LineWidth', st.lw, 'MarkerSize', 3, 'MarkerFaceColor', cl{s});
    ye(s) = lo(end);
end
plot(ax, [10 10], [0 75], ':', 'Color', st.mid, 'LineWidth', 0.9);
plot(ax, [2 20], S.fade_nlos*[1 1], '--', 'Color', st.mid, 'LineWidth', 0.7);
pf_label(ax, 2, S.fade_nlos, sprintf('fade allowance %.1f dB', S.fade_nlos), st.mid, 'left', 'bottom', 3, 1);
pf_label(ax, 10, 75, '10 m, LNK-04', st.mid, 'left', 'top', 3, -2);
pf_endlabels(ax, 20*ones(1, 4), ye, nm, cl, 11);
xlabel(ax, 'distance from the radio to the aircraft (m)');
ylabel(ax, 'margin above -104 dBm at 25 mW (dB)');
save_fig(f, S, 'rf_tb_margin');
end

% ------------------------------------------------------------------------------------------- ray tracing ----
function fig_ray(S, st, L, W)
T = [L.Ray; W.ray];
T = T(strcmp(T.case, 'route') & T.cell == 1, :);
wn = unique(W.ray.orientation, 'stable');
on = [{'nose-on', 'side-on +y', 'side-on -y', 'tail-on'}, wn(:).'];
cl = {st.accent, st.dark, st.mid, st.ink, [0.62 0.75 0.86], st.light};
f = pf_figure(6.4, 3.6);
pos = {[0.09 0.14 0.36 0.82], [0.53 0.14 0.32 0.82]};
vars = {'margin_p10_db', 'margin_person_p10_db'};
xn = {'distance, open path (m)', 'distance, person on the direct ray (m)'};
for p = 1:2
    ax = pf_axes(f, pos{p});
    ax.YGrid = 'on';
    set(ax, 'XScale', 'log', 'XLim', [2 20], 'YLim', [0 60], 'XTick', S.dist, 'XTickLabel', compose('%g', S.dist));
    ye = zeros(1, numel(on));
    for o = 1:numel(on)
        m = zeros(1, numel(S.dist));
        for k = 1:numel(S.dist)
            q = T(strcmp(T.orientation, on{o}) & T.dist_m == S.dist(k), :);
            m(k) = min(q.(vars{p}));              % the lower of the two wall materials
        end
        plot(ax, S.dist, m, '-o', 'Color', cl{o}, 'LineWidth', st.lw, 'MarkerSize', 3, 'MarkerFaceColor', cl{o});
        ye(o) = m(end);
    end
    plot(ax, [10 10], [0 60], ':', 'Color', st.mid, 'LineWidth', 0.9);
    xlabel(ax, xn{p});
    if p == 1, ylabel(ax, 'margin at 25 mW, 10th percentile (dB)'); end
    if p == 2, pf_endlabels(ax, 20*ones(1, numel(on)), ye, on, cl, 10); end
end
save_fig(f, S, 'rf_tb_ray');
end

function save_fig(f, S, name)
base = fullfile(S.figdir, name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
