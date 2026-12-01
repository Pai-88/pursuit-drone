% RF_ELRS_BUDGET  docs/record/fig/rf_elrs_budget.{pdf,png} and sim/rf/rf_elrs_budget.csv
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/rf/rf_elrs_budget.m')"
%
% The ExpressLRS control link of the onboard build, alone in flight (the XIAO's and the MaixCAM's Wi-Fi are off
% while armed): BetaFPV LiteRadio 3 (internal antenna) to the Matrix 1S 4IN1's receiver at the D500 packet rate.
% A textbook hand calculation, Friis free space and the site-general indoor model of ITU-R P.1238-10; this script
% only evaluates the closed-form budget of docs/record/notes/rf.md section 2 and draws it. It is a calculation, not
% a simulation, and no radio has been built or measured. The older model (three links, sets, coexistence) is kept,
% unused, in sim/rf/old/.
%
% Top: margin above the receiver's sensitivity against distance, at 25 mW and 100 mW, for the two cases, with the
% fade allowance each case needs and the 10 m of the LNK-04 bench test. Bottom: the budget at 10 m, term by term.

here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(fullfile(root, 'tools', 'figures'));
S = pf_style();

% ---------------------------------------------------------------- inputs ----
f_mhz = 2440;          % (spec) centre of the 80 ELRS channels, 2400.4 to 2479.4 MHz (ExpressLRS 3.4.3 FHSS.cpp)
sens = -104;           % (spec) D500 receiver sensitivity, dBm (ExpressLRS 3.4.3 common.cpp, RATE_DVDA_500HZ)
ptx = [14 20];         % (spec) LiteRadio 3 output 25 and 100 mW, dBm (YourFPV listing, read 22 Nov 2026)
% case A: one room, pilot in line of sight; case B: an obstructed indoor path
gtx = [-2 -5];         % (est) LiteRadio 3 internal antenna, dBi (no figure published)
grx = [-2 -5];         % (est) the board's receiver antenna beside the cell and the frame, dBi
lpol = [3 10];         % (est) polarisation and pattern loss, dB
lbody = [3 10];        % (est) the pilot's own body and the followed person in the path, dB
nexp = [20 30];        % path-loss coefficient: A free space (Friis); B office, ITU-R P.1238-10 Table 2 at 2.4 GHz
fade = [10 12.8];      % fade allowance: A (est) small-scale multipath; B 1.28 x 10 dB, 90 % of locations
                       % (sigma 10 dB, ITU-R P.1238-10 Table 4, 1.8 to 2 GHz row: no 2.4 GHz row is given)
c0 = [20*log10(f_mhz) - 27.55, 20*log10(f_mhz) - 28];   % (calc) loss at 1 m: Friis; P.1238 equation (1)
names = {'A: one room, line of sight', 'B: obstructed, office coefficient'};

d = logspace(0, log10(60), 400);
margin = @(c, p) p + gtx(c) + grx(c) - lpol(c) - lbody(c) - (c0(c) + nexp(c)*log10(d)) - sens;
range = @(c, p) 10.^((p + gtx(c) + grx(c) - lpol(c) - lbody(c) - c0(c) - sens - fade(c)) / nexp(c));

% ------------------------------------------------------------------- CSV ----
fid = fopen(fullfile(here, 'rf_elrs_budget.csv'), 'w');
fprintf(fid, 'case,ptx_dbm,gtx_dbi,grx_dbi,pol_db,body_db,loss_1m_db,n,d_m,path_loss_db,rx_dbm,sens_dbm,margin_db,fade_db,left_db,range_m\n');
for c = 1:2
    for p = ptx
        for dd = [3 10 20 30]
            pl = c0(c) + nexp(c)*log10(dd);
            rx = p + gtx(c) + grx(c) - lpol(c) - lbody(c) - pl;
            fprintf(fid, '%s,%g,%g,%g,%g,%g,%.2f,%g,%g,%.2f,%.2f,%g,%.2f,%.1f,%.2f,%.1f\n', names{c}(1), p, ...
                gtx(c), grx(c), lpol(c), lbody(c), c0(c), nexp(c), dd, pl, rx, sens, rx - sens, fade(c), ...
                rx - sens - fade(c), range(c, p));
        end
    end
end
fclose(fid);

% ---------------------------------------------------------------- figure ----
f = pf_figure(6.4, 7.0);
col = {S.accent, S.dark};

ax = pf_axes(f, [0.10 0.57 0.58 0.41]);
xl = [1 60]; yl = [-15 80];
set(ax, 'XScale', 'log'); xlim(ax, xl); ylim(ax, yl);
ax.YGrid = 'on';
xticks(ax, [1 2 3 5 10 20 30 60]); xticklabels(ax, {'1', '2', '3', '5', '10', '20', '30', '60'});
plot(ax, [10 10], yl, ':', 'Color', S.mid, 'LineWidth', 0.9);
ye = zeros(1, 4); lab = cell(1, 4); cl = cell(1, 4);
for c = 1:2
    plot(ax, xl, [fade(c) fade(c)], '--', 'Color', col{c}, 'LineWidth', 0.7);
    plot(ax, d, margin(c, ptx(2)), '-', 'Color', col{c}, 'LineWidth', 0.6);
    plot(ax, d, margin(c, ptx(1)), '-', 'Color', col{c}, 'LineWidth', S.lw);
    m1 = margin(c, ptx(1)); m2 = margin(c, ptx(2));
    ye(2*c - 1) = m1(end); ye(2*c) = m2(end);
    lab{2*c - 1} = sprintf('%s, 25 mW', names{c}(1)); lab{2*c} = '100 mW';
    cl{2*c - 1} = col{c}; cl{2*c} = col{c};
end
pf_endlabels(ax, [xl(2) xl(2) xl(2) xl(2)], ye, lab, cl, 10);
xlabel(ax, 'distance from the radio to the aircraft (m)');
ylabel(ax, 'margin above -104 dBm (dB)');
pf_label(ax, 10, yl(2), '10 m, LNK-04', S.mid, 'left', 'top', 3, -2);
plot(ax, xl, [0 0], '-', 'Color', S.light, 'LineWidth', 0.6);
pf_label(ax, 1, fade(1), sprintf('A needs %g dB', fade(1)), col{1}, 'left', 'top', 3, -2);
pf_label(ax, 1, fade(2), sprintf('B needs %.1f dB', fade(2)), col{2}, 'left', 'bottom', 3, 2);

% budget at 10 m, term by term
ax = pf_axes(f, [0.33 0.105 0.35 0.355]);
terms = {'transmitter, 25 mW', 'radio antenna', 'receiver antenna', 'path loss, 10 m', 'polarisation', ...
         'body', 'received power', 'margin over -104 dBm'};
v = zeros(2, numel(terms));
for c = 1:2
    pl = c0(c) + nexp(c);
    rx = ptx(1) + gtx(c) + grx(c) - lpol(c) - lbody(c) - pl;
    v(c, :) = [ptx(1), gtx(c), grx(c), -pl, -lpol(c), -lbody(c), rx, rx - sens];
end
y = numel(terms):-1:1;
barh(ax, y + 0.18, v(1, :), 0.34, 'FaceColor', col{1}, 'EdgeColor', 'none');
barh(ax, y - 0.18, v(2, :), 0.34, 'FaceColor', col{2}, 'EdgeColor', 'none');
plot(ax, [0 0], [0.4 numel(terms) + 0.6], '-', 'Color', S.ink, 'LineWidth', 0.6);
ylim(ax, [0.4 numel(terms) + 0.6]); xlim(ax, [-115 75]);
yticks(ax, fliplr(y)); yticklabels(ax, fliplr(terms));
ax.XGrid = 'on';
xlabel(ax, 'dB or dBm');
for c = 1:2
    for k = 1:numel(terms)
        x = v(c, k); yy = y(k) + 0.18 * (3 - 2*c);
        if x >= 0, ha = 'left'; dx = 2; else, ha = 'right'; dx = -2; end
        pf_label(ax, x, yy, sprintf('%.1f', x), col{c}, ha, 'middle', dx, 0);
    end
end
pf_label(ax, 75, numel(terms) + 0.6, 'A', col{1}, 'right', 'top', 0, 0);
pf_label(ax, 75, numel(terms) + 0.6, 'B', col{2}, 'right', 'top', 0, -11);

annotation(f, 'textbox', [0.10 0.0 0.88 0.03], 'String', ...
    'Calculation, not a simulation: Friis and ITU-R P.1238-10, inputs in rf.md section 1. Nothing built or measured.', ...
    'EdgeColor', 'none', 'Color', S.mid, 'FontName', S.font, ...
    'FontSize', S.fs - 0.5, 'Margin', 0, 'Interpreter', 'none');

base = fullfile(root, 'docs', 'record', 'fig', 'rf_elrs_budget');
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector', 'BackgroundColor', 'white');
exportgraphics(f, [base '.png'], 'Resolution', 300, 'BackgroundColor', 'white');
close(f);
for c = 1:2
    for p = ptx
        fprintf('rf_elrs_budget: case %s at %g dBm: margin %.1f dB at 10 m, %.1f dB left over %.1f dB; range %.1f m\n', ...
            names{c}(1), p, p + gtx(c) + grx(c) - lpol(c) - lbody(c) - c0(c) - nexp(c) - sens, ...
            p + gtx(c) + grx(c) - lpol(c) - lbody(c) - c0(c) - nexp(c) - sens - fade(c), fade(c), range(c, p));
    end
end
fprintf('wrote %s.pdf and .png\n', base);
