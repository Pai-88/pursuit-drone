function ht_fig_network(p) %#ok<INUSD>
%HT_FIG_NETWORK  docs/record/fig/heat_network.pdf and .png
%   The thermal network: one motor and its mount (four alike), the flight board with its four
%   ESC stages, VTX and 5 V regulator, the companion, camera and flow sensor, and the cell
%   network reused from sim/thermal, now joined to the board node.
%   Filled circles make heat. Solid links: conduction through solids, contacts and thin still-air
%   gaps (with radiation across them); dashed: convection, air flow and radiation. Each small
%   square is the room air (one boundary, drawn where it is needed; the floor joins it when
%   the aircraft stands on it).
S = pf_style();
f = pf_figure(6.70, 4.60);
ax = axes(f, 'Position', [0 0 1 1]); hold(ax, 'on'); axis(ax, 'off');
xlim(ax, [0 123]); ylim(ax, [0 84]);
N = struct(); fs = S.fs - 0.5; fl = S.fs - 1.5;
    function node(key, x, y, txt, src, al)
        N.(key) = [x y];
        fc = 'w'; if src, fc = S.accent; end
        plot(ax, x, y, 'o', 'MarkerSize', 6.5, 'MarkerFaceColor', fc, 'MarkerEdgeColor', S.ink, 'LineWidth', 0.8);
        put(x, y, txt, al, fs, S.ink, 2.2);
    end
    function put(x, y, txt, al, sz, c, d)
        switch al
            case 'r', text(ax, x + d, y, txt, 'FontSize', sz, 'Color', c, 'VerticalAlignment', 'middle');
            case 'l', text(ax, x - d, y, txt, 'FontSize', sz, 'Color', c, 'VerticalAlignment', 'middle', 'HorizontalAlignment', 'right');
            case 'u', text(ax, x, y + d, txt, 'FontSize', sz, 'Color', c, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
            case 'd', text(ax, x, y - d, txt, 'FontSize', sz, 'Color', c, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'top');
        end
    end
    function link(a, b, kind, txt, al, via, lp)
        P = N.(a);
        if nargin > 5 && ~isempty(via), P = [P; via]; end
        P = [P; N.(b)];
        st = '-'; c = S.dark;
        if kind == 2, st = '--'; c = S.mid; end
        h = plot(ax, P(:, 1), P(:, 2), st, 'Color', c, 'LineWidth', 0.8);
        uistack(h, 'bottom');
        if nargin > 3 && ~isempty(txt)
            m = mean(P([end - 1 end], :), 1);                % middle of the last segment
            if nargin > 6, m = P(1, :) + lp * (P(end, :) - P(1, :)); end
            put(m(1), m(2), txt, al, fl, S.mid, 0.8);
        end
    end
    function room(a, dx, dy, txt, al)
        P = N.(a) + [dx dy];
        h = plot(ax, [N.(a)(1) P(1)], [N.(a)(2) P(2)], '--', 'Color', S.mid, 'LineWidth', 0.8);
        uistack(h, 'bottom');
        plot(ax, P(1), P(2), 's', 'MarkerSize', 5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', S.ink, 'LineWidth', 0.7);
        if nargin > 3 && ~isempty(txt), put(P(1), P(2), txt, al, fl, S.mid, 1.4); end
    end
    function title_(x, y, txt)
        text(ax, x, y, txt, 'FontSize', S.fs, 'Color', S.ink, 'FontWeight', 'bold', 'VerticalAlignment', 'top');
    end
% ------------------------------------------------------------------ one motor --
title_(4, 83.5, 'one motor and its mount, four alike');
node('R', 10, 68, 'rotor', true, 'l');
node('Ai', 26, 64, 'air in bell', false, 'r');
node('S', 10, 52, 'stator', true, 'd');
node('W', 38, 52, 'winding', true, 'd');
node('B', 25, 40, 'base', true, 'r');
node('Pt', 15, 28, 'PLA seat', false, 'l');
node('Pb', 35, 28, 'PLA under base', false, 'r');
node('Pr', 25, 16, 'pod rim, arm roots', false, 'd');
node('L', 50, 52, 'leads', true, 'u');
room('R', 0, 7, 'room air', 'r');
room('Ai', 4, 7, 'through flow', 'r');
link('R', 'Ai', 2); link('W', 'Ai', 2); link('S', 'Ai', 2);
link('R', 'S', 2, 'air gap', 'r');
link('W', 'S', 1);
link('R', 'B', 1, 'bearings', 'u', [3 63; 3 45]);
link('S', 'B', 1);
link('B', 'Pt', 1, 'contact', 'l'); link('B', 'Pb', 1, 'screws', 'r');
link('Pt', 'Pb', 1); link('Pt', 'Pr', 1); link('Pb', 'Pr', 1);
room('Pr', 9, 0, 'films, fins', 'u');
room('Pb', 7, -5);
link('W', 'L', 1);
room('L', 0, -7);
% ------------------------------------------------------------------ the board --
title_(56, 83.5, 'flight board');
node('F', 60, 66, 'ESC stages, four', true, 'u');
node('VTX', 79, 66, 'VTX', true, 'r');
node('PCB', 69, 52, '', true, 'd'); put(66.6, 55.4, 'board', 'l', fs, S.ink, 0);
node('BEC', 63, 37, '5 V regulator', true, 'd');
link('F', 'PCB', 1); link('VTX', 'PCB', 1); link('BEC', 'PCB', 1);
link('L', 'PCB', 1, 'copper leads', 'd');
room('PCB', 0, 8, 'films, pigtail', 'u');
room('VTX', 0, 6);
% ------------------------------------------------------------------- the cell --
title_(90, 83.5, 'cell network, reused');
node('sh', 95, 70, 'canopy strips', true, 'u');
node('dm', 114, 70, 'domes', false, 'u');
node('cell', 104, 56, 'cell', true, 'r');
node('bay', 94, 44, 'bay air', false, 'r');
node('sad', 113, 44, 'saddles', false, 'r');
node('pl', 104, 28, 'plate', false, 'r');
link('cell', 'sh', 1, 'still air', 'l'); link('cell', 'dm', 1);
room('sh', -7, 0); room('dm', 0, -7);
link('cell', 'bay', 2); link('cell', 'sad', 1); link('sad', 'pl', 1); link('cell', 'pl', 1); link('bay', 'pl', 2);
room('bay', -4, 5); room('pl', 0, -7);
link('PCB', 'cell', 1, 'gap', 'u'); link('PCB', 'bay', 2); link('PCB', 'pl', 1);
put(86, 38, 'standoffs, gap', 'l', fl, S.mid, 0);                  % below and left of its line, clear of it
% -------------------------------------------------------- companion and sensors --
title_(47, 25, 'companion, camera, flow sensor');
node('Xd', 52, 10, 'chip', true, 'u');
node('Xp', 63, 10, 'XIAO board', true, 'u');
node('Fs', 82, 10, 'flow sensor', true, 'l');
node('Cam', 94, 10, 'camera', true, 'u');
node('Ck', 100, 4, 'cradle', false, 'r');
link('Xd', 'Xp', 1); link('Cam', 'Ck', 1);
link('Xp', 'pl', 1, 'tape', 'u'); link('Fs', 'pl', 1); link('Ck', 'pl', 1);
room('Xd', 0, -6, 'floor when landed', 'l'); room('Xp', 0, -6); room('Fs', 0, -6); room('Cam', -6, -4);
ht_export(f, 'heat_network');
end
