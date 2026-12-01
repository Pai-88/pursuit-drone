function arch_fw_states()
%ARCH_FW_STATES  docs/record/fig/arch_fw_states.{pdf,png}: the companion state machine (Companion::step,
%   firmware/src/companion/companion.cpp), every state and transition with its guard, drawn in MATLAB.
%   The transitions are a digraph (Gd below); the drawing places it by explicit coordinates so that no two edges
%   cross (checked at the end), with the code's two mode groups as regions: on_ground() = IDLE, GROUNDED, HANDBACK
%   and thrust_mode() = TAKEOFF, FOLLOW, HOLD, DESCEND, BLIND_LAND (companion.cpp lines 16 to 21). A third region
%   holds the modes that fly AltitudeHold on the height (FOLLOW, HOLD, DESCEND), whose common exit is "range lost".
%   Every number comes from arch_fw_consts (companion.h CompanionConfig, link_policy.cpp, fc_link.h, ...).
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));
C = arch_fw_consts();
D = arch_fw_derived(C);
S = pf_style();
deg = char(176);
us = char(181);
f2 = @(v) sprintf('%.2f', v);
f1 = @(v) sprintf('%.1f', v);
g = @(v) sprintf('%g', v);

W = 483; H = 500;                                            % pt: 170 mm wide
f = pf_figure(W / 72, H / 72);
ax = axes(f, 'Units', 'normalized', 'Position', [0 0 1 1]);
hold(ax, 'on'); axis(ax, 'off');
set(ax, 'XLim', [0 W], 'YLim', [0 H], 'YDir', 'reverse', 'DataAspectRatio', [1 1 1], 'Clipping', 'off');
fsN = 8.5; fsD = 7.5;                                        % state name; detail and guard text
acc = S.accent; ink = S.ink;

% =============================================================================================== states
% name, centre x, centre y, width, detail lines (y grows downward)
st = {
 'IDLE',       416,  50, 116, {'sticks centred', sprintf('throttle %d %ss', C.thr_us_zero, us)}
 'HANDBACK',   416, 205, 116, {'silent: the pilot''s', sprintf('sticks %d ms later', C.bf_msp_fresh_ms)}
 'GROUNDED',   416, 395, 116, {'throttle low', 'latched'}
 'TAKEOFF',    170,  62, 136, {sprintf('ramp %g per s to %s,', C.takeoff_ramp_per_s, f2(D.takeoff_cap)), 'open loop'}
 'FOLLOW',     262, 192, 112, {sprintf('angles %g%s at most', C.max_cmd_angle_deg, deg), sprintf('ceiling %s m', f1(C.alt_ceiling_m))}
 'HOLD',        76, 192, 112, {'level, height held', sprintf('lean on flow, %g%s', C.hold_max_deg, deg)}
 'DESCEND',    170, 300, 136, {'height hold to 0 m', sprintf('at %s m/s', f1(C.ah_max_climb))}
 'BLIND_LAND', 170, 395, 136, {sprintf('throttle to 0 in %s s', f1(C.blind_land_s)), sprintf('(sink %s s first)', f1(C.range_loss_sink_s))}
};
nS = size(st, 1);
P = containers.Map();
for k = 1:nS
    hgt = 20 + 9.4 * numel(st{k, 5});
    P(st{k, 1}) = [st{k, 2} - st{k, 4} / 2, st{k, 3} - hgt / 2, st{k, 4}, hgt];   % [x y w h], y down
end
box = @(n) P(n);
L = @(n) box(n) * [1; 0; 0; 0];  R = @(n) box(n) * [1; 0; 1; 0];
T = @(n) box(n) * [0; 1; 0; 0];  B = @(n) box(n) * [0; 1; 0; 1];
CX = @(n) box(n) * [1; 0; 0.5; 0]; CY = @(n) box(n) * [0; 1; 0; 0.5];

% =============================================================================================== regions
rg_thrust = [4 22 318 404];                                  % thrust_mode()
rg_ground = [352 4 130 422];                                 % on_ground()
rg_height = [14 155 304 187];                                % FOLLOW, HOLD, DESCEND
region(ax, rg_thrust, S, 'thrust modes', 'tl');
region(ax, rg_ground, S, 'on the ground or silent', 'bl');
region(ax, rg_height, S, 'height hold', 'br');

% =============================================================================================== edges
% from, to, polyline [x y; ...] (y down), label lines, label anchor [x y] (top of the text), alignment, colour
E = {};
add = @(E, a, b, pts, lab, at, ha, col) [E; {a, b, pts, lab, at, ha, col}];
xg = rg_ground(1);                                           % ground region, left border
xt = rg_thrust(1) + rg_thrust(3);                            % thrust region, right border
yh = rg_height(2) + rg_height(4);                            % height region, bottom border
% --- leaving the ground: ARM
E = add(E, 'on_ground', 'TAKEOFF', [xg CY('TAKEOFF'); R('TAKEOFF') CY('TAKEOFF')], ...
    {sprintf('ARM below %s m,', f2(C.takeoff_valid_m)), sprintf('ALT_HOLD, level (%g%s)', C.takeoff_max_tilt_deg, deg)}, ...
    [R('TAKEOFF') + 6, CY('TAKEOFF') + 3], 'left', ink);
E = add(E, 'on_ground', 'FOLLOW', [xg 118; 300 118; 300 T('FOLLOW')], ...
    {sprintf('ARM at %s m', f2(C.takeoff_valid_m)), 'or higher'}, [295, 122], 'right', ink);
% --- inside the ground group
E = add(E, 'IDLE', 'HANDBACK', [CX('IDLE') - 30 B('IDLE'); CX('IDLE') - 30 T('HANDBACK')], ...
    {'ARM tilted', sprintf('%g%s or more', C.takeoff_max_tilt_deg, deg)}, [CX('IDLE') - 25, 84], 'left', acc);
E = add(E, 'HANDBACK', 'IDLE', [CX('IDLE') + 30 T('HANDBACK'); CX('IDLE') + 30 B('IDLE')], ...
    {'re-arm with', 'FAILSAFE'}, [CX('IDLE') + 25, 130], 'right', ink);
E = add(E, 'GROUNDED', 'IDLE', [R('GROUNDED') CY('GROUNDED'); 479 CY('GROUNDED'); 479 CY('IDLE'); R('IDLE') CY('IDLE')], ...
    {'re-arm with', 'FAILSAFE'}, [474, 300], 'right', ink);
% --- take-off
E = add(E, 'TAKEOFF', 'FOLLOW', [CX('TAKEOFF') + 50 B('TAKEOFF'); CX('TAKEOFF') + 50 112; 242 112; 242 T('FOLLOW')], ...
    {sprintf('height %s m:', f2(C.takeoff_valid_m)), 'hand-over'}, [237, 122], 'right', ink);
E = add(E, 'TAKEOFF', 'HOLD', [CX('TAKEOFF') - 30 B('TAKEOFF'); CX('TAKEOFF') - 30 112; 96 112; 96 T('HOLD')], ...
    {'FAILSAFE'}, [101, 122], 'left', ink);
E = add(E, 'TAKEOFF', 'BLIND_LAND', [L('TAKEOFF') CY('TAKEOFF'); 9 CY('TAKEOFF'); 9 CY('BLIND_LAND'); L('BLIND_LAND') CY('BLIND_LAND')], ...
    {sprintf('no height in %s s,', g(C.takeoff_timeout_s)), 'link lost or', 'ARM released'}, [14, 82], 'left', ink);
% --- follow and hold
E = add(E, 'FOLLOW', 'HOLD', [L('FOLLOW') CY('FOLLOW') - 5; R('HOLD') CY('HOLD') - 5], ...
    {'FAILSAFE, or', 'link lost at', sprintf('%s m or higher', f2(C.ll_low_m))}, [mean([R('HOLD') L('FOLLOW')]), CY('HOLD') - 36], 'center', ink);
E = add(E, 'HOLD', 'FOLLOW', [R('HOLD') CY('HOLD') + 7; L('FOLLOW') CY('FOLLOW') + 7], ...
    {'link back,', 'no FAILSAFE'}, [mean([R('HOLD') L('FOLLOW')]), CY('HOLD') + 10], 'center', ink);
% --- descend and back
E = add(E, 'FOLLOW', 'DESCEND', [248 B('FOLLOW'); 248 CY('DESCEND') - 6; R('DESCEND') CY('DESCEND') - 6], ...
    {'ARM released;', 'link lost under', sprintf('%s m*;', f2(C.ll_low_m)), 'cell under', sprintf('%s V, %s s*', f2(C.vbat_land_v), g(C.vbat_hold_s))}, ...
    [243, B('FOLLOW') + 6], 'right', ink);
E = add(E, 'DESCEND', 'FOLLOW', [R('DESCEND') CY('DESCEND') + 6; 294 CY('DESCEND') + 6; 294 B('FOLLOW')], ...
    {'re-arm,', 'not', 'committed'}, [289, B('FOLLOW') + 36], 'right', ink);
E = add(E, 'HOLD', 'DESCEND', [85 B('HOLD'); 85 CY('DESCEND') - 8; L('DESCEND') CY('DESCEND') - 8], ...
    {sprintf('link lost %s s*;', g(C.ll_hold_s)), sprintf('FAILSAFE %s s,', g(C.failsafe_land_s)), ...
     sprintf('%s s no flow*;', g(C.failsafe_land_noflow_s)), 'ARM released;', 'cell under', sprintf('%s V, %s s*', f2(C.vbat_land_v), g(C.vbat_hold_s))}, ...
    [90, B('HOLD') + 6], 'left', ink);
E = add(E, 'DESCEND', 'HOLD', [L('DESCEND') CY('DESCEND') + 10; 36 CY('DESCEND') + 10; 36 B('HOLD')], ...
    {'re-arm with', 'FAILSAFE'}, [41, CY('DESCEND') + 13], 'left', ink);
% --- landing
E = add(E, 'height', 'BLIND_LAND', [118 yh; 118 T('BLIND_LAND')], ...
    {'range lost: sink', sprintf('%s s from %s m', f1(C.range_loss_sink_s), f2(C.blind_below_m)), 'up, then ramp'}, ...
    [113, yh + 4], 'right', ink);
E = add(E, 'DESCEND', 'BLIND_LAND', [172 B('DESCEND'); 172 T('BLIND_LAND')], ...
    {'ground', 'contact', sprintf('%s s', f1(C.ground_dwell_s))}, [177, yh + 4], 'left', ink);
E = add(E, 'BLIND_LAND', 'DESCEND', [222 T('BLIND_LAND'); 222 B('DESCEND')], ...
    {'range back', 'in the sink*'}, [227, yh + 4], 'left', ink);
E = add(E, 'DESCEND', 'GROUNDED', [R('DESCEND') CY('DESCEND') + 14; 382 CY('DESCEND') + 14; 382 T('GROUNDED')], ...
    {sprintf('under %s m', f2(C.land_height_m)), sprintf('for %s s', f1(C.land_dwell_s))}, [387, CY('DESCEND') + 22], 'left', ink);
E = add(E, 'BLIND_LAND', 'GROUNDED', [R('BLIND_LAND') CY('BLIND_LAND'); L('GROUNDED') CY('GROUNDED')], ...
    {'throttle at 0'}, [mean([R('BLIND_LAND') L('GROUNDED')]) - 10, CY('BLIND_LAND') + 3], 'center', ink);
% --- hand back
E = add(E, 'thrust', 'HANDBACK', [xt CY('HANDBACK'); L('HANDBACK') CY('HANDBACK')], ...
    {'not in', 'control'}, [xt + 3, CY('HANDBACK') - 21], 'left', acc);
E = add(E, 'reset', 'HANDBACK', [CX('HANDBACK') B('HANDBACK') + 24; CX('HANDBACK') B('HANDBACK')], ...
    {'reset'}, [CX('HANDBACK') + 7, B('HANDBACK') + 18], 'left', acc);

% =============================================================================================== draw
for k = 1:size(E, 1)
    edge(ax, E{k, 3}, E{k, 7});
    if ~isempty(E{k, 4})
        text(ax, E{k, 5}(1), E{k, 5}(2), E{k, 4}, 'FontName', S.font, 'FontSize', fsD, 'Color', E{k, 7}, ...
             'HorizontalAlignment', E{k, 6}, 'VerticalAlignment', 'top', 'Interpreter', 'none');
    end
end
plot(ax, CX('HANDBACK'), B('HANDBACK') + 26, 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', acc, 'MarkerEdgeColor', acc);
for k = 1:nS
    n = st{k, 1};
    col = ink; if strcmp(n, 'HANDBACK'), col = acc; end
    b = box(n);
    rectangle(ax, 'Position', b, 'Curvature', [0.2 0.45], 'FaceColor', 'w', 'EdgeColor', col, 'LineWidth', 0.8);
    text(ax, CX(n), b(2) + 9, n, 'FontName', S.font, 'FontSize', fsN, 'Color', col, ...
         'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', 'Interpreter', 'none');
    text(ax, CX(n), b(2) + 15.5, st{k, 5}, 'FontName', S.font, 'FontSize', fsD, 'Color', S.dark, ...
         'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'Interpreter', 'none');
end

% definitions, under the drawing
defs = sprintf(['In control: Betaflight ARMED with MSP OVERRIDE on (status under %d ms old) and a reply within %d ms; ' ...
    'FOLLOW and HOLD also hand back when the link is lost with no height. Height: range under %d ms old and at most ' ...
    '%s m, attitude under %d ms old, tilt under %g%s. Link lost: no new valid command for %d ms. ARM from GROUNDED ' ...
    'or HANDBACK needs an un-arm first, and onto the ramp from HANDBACK, Betaflight seen disarmed since; every ARM ' ...
    'waits for the accelerometer scale. *: committed, the landing runs to the floor whatever the link does.'], ...
    C.status_fresh_ms, C.fc_alive_ms, C.range_stale_ms, f1(C.tof_max_m), C.att_fresh_ms, ...
    C.max_tilt_for_range_deg, deg, C.link_timeout_ms);
tx = text(ax, 4, rg_thrust(2) + rg_thrust(4) + 10, defs, 'FontName', S.font, 'FontSize', fsD, 'Color', S.dark, ...
          'VerticalAlignment', 'top', 'HorizontalAlignment', 'left', 'Interpreter', 'none');
wrap(tx, W - 8);

% =============================================================================================== checks
Gd = digraph(E(:, 1), E(:, 2));
fprintf('arch_fw_states: %d transitions drawn among %d nodes\n', numedges(Gd), numnodes(Gd));
check_crossings(E(:, 3), E(:, 1), E(:, 2));
rec_export_here(f, 'arch_fw_states');
end

% ================================================================================================== helpers ==
function region(ax, r, S, name, where)
rectangle(ax, 'Position', r, 'Curvature', [0.03 0.03], 'EdgeColor', S.light, 'LineStyle', '--', 'LineWidth', 0.7);
switch where
    case 'tl', text(ax, r(1) + 5, r(2) + 2, name, 'VerticalAlignment', 'top', 'HorizontalAlignment', 'left', ...
                    'FontName', S.font, 'FontSize', 7.5, 'Color', S.mid);
    case 'bl', text(ax, r(1) + 5, r(2) + r(4) - 2, name, 'VerticalAlignment', 'bottom', 'HorizontalAlignment', 'left', ...
                    'FontName', S.font, 'FontSize', 7.5, 'Color', S.mid);
    case 'br', text(ax, r(1) + r(3) - 5, r(2) + r(4) - 2, name, 'VerticalAlignment', 'bottom', ...
                    'HorizontalAlignment', 'right', 'FontName', S.font, 'FontSize', 7.5, 'Color', S.mid);
end
end

function edge(ax, pts, col)
% Orthogonal polyline with a small filled arrowhead at its end.
plot(ax, pts(:, 1), pts(:, 2), '-', 'Color', col, 'LineWidth', 0.75);
p = pts(end, :); q = pts(end - 1, :);
d = (p - q) / norm(p - q); n = [-d(2) d(1)];
Lh = 5.5; Wh = 2.2;
tri = [p; p - Lh * d + Wh * n; p - Lh * d - Wh * n];
patch(ax, tri(:, 1), tri(:, 2), col, 'EdgeColor', 'none');
end

function wrap(tx, width_pt)
% Re-flow a text object's string to a width in data units (pt here).
words = strsplit(tx.String, ' ');
lines = {}; cur = '';
for k = 1:numel(words)
    trial = strtrim([cur ' ' words{k}]);
    tx.String = trial;
    e = tx.Extent;
    if e(3) > width_pt && ~isempty(cur)
        lines{end + 1} = cur; %#ok<AGROW>
        cur = words{k};
    else
        cur = trial;
    end
end
lines{end + 1} = cur;
tx.String = lines;
end

function check_crossings(polys, a, b)
% Report every pair of edges whose segments cross (touching at an end point does not count).
segs = {};
for k = 1:numel(polys)
    p = polys{k};
    for i = 1:size(p, 1) - 1
        segs(end + 1, :) = {k, p(i, :), p(i + 1, :)}; %#ok<AGROW>
    end
end
n = 0;
for i = 1:size(segs, 1)
    for j = i + 1:size(segs, 1)
        if segs{i, 1} == segs{j, 1}, continue; end
        if cross(segs{i, 2}, segs{i, 3}, segs{j, 2}, segs{j, 3})
            fprintf(2, 'edge crossing: %s->%s with %s->%s\n', a{segs{i, 1}}, b{segs{i, 1}}, a{segs{j, 1}}, b{segs{j, 1}});
            n = n + 1;
        end
    end
end
fprintf('arch_fw_states: %d edge crossings\n', n);
end

function c = cross(p1, p2, p3, p4)
d = @(a, b, c) (b(1) - a(1)) * (c(2) - a(2)) - (b(2) - a(2)) * (c(1) - a(1));
d1 = d(p3, p4, p1); d2 = d(p3, p4, p2); d3 = d(p1, p2, p3); d4 = d(p1, p2, p4);
c = (d1 * d2 < 0) && (d3 * d4 < 0);
end

function rec_export_here(f, name)
% As tools/figures/record/rec_export.m: vector PDF and 300 dpi PNG at the figure's own size.
base = fullfile(pf_root(), 'docs', 'record', 'fig', name);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white', 'Padding', 'figure');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white', 'Padding', 'figure');
close(f);
fprintf('wrote %s.pdf and .png\n', base);
end
