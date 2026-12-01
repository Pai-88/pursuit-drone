function B = rf_fb_budget()
%RF_FB_BUDGET  ELRS uplink budget of the final build with the solved receiver gain (rf_fb_solve), 3 to 20 m.
%   The structure of rf_elrs_budget.m (cases A and B, inputs of docs/record/notes/rf.md section 2), with its estimated
%   receiver gain and polarisation terms replaced by the worst realized gain over 360 deg of heading at the elevation
%   of the radio (Antenna Toolbox solve, 50 ohm port):
%     A  one room, line of sight, radio upright: worst vertical-polarisation realized gain; Friis (fspl)
%     B  obstructed, person in the path: worst total realized gain less 3.01 dB for a mixed polarisation (est);
%        ITU-R P.1238-10, L = 20 log10(f MHz) + 30 log10(d) - 28
%   Writes out_fb/rf_fb_budget.csv and prints the table.

S = rf_fb_inputs();
L = load(fullfile(S.resdir, 'rf_fb_solve.mat')); R = L.R;
f_mhz = 2440; lam = physconst('LightSpeed')/S.f0;
sens = -104;                  % dBm (spec) D500, ExpressLRS 3.4.3 common.cpp
ptx = [14 20];                % dBm (spec) LiteRadio 3, 25 and 100 mW
gtx = [-2 -5];                % dBi (est) LiteRadio 3 internal antenna, cases A and B (rf.md)
lbody = [3 10];               % dB (est) A; (spec) B, one person, Januszkiewicz 2018
fade = [10 12.8];             % dB (est) A; (calc) B, 1.28 x 10 dB (rf.md)
cases = {'up', 'lie', 'mast'};
names = {'standing up', 'lying along the frame', 'element on a mast at the crest'};
fid = fopen(fullfile(S.resdir, 'rf_fb_budget.csv'), 'w');
fprintf(fid, 'antenna,path_case,ptx_dbm,dist_m,el_deg,grx_dbi,path_loss_db,rx_dbm,margin_db,fade_db,fade_margin_db\n');
B = struct([]); n = 0;
for c = 1:numel(cases)
    r = R(strcmp({R.case}, cases{c}) & [R.packs] == 1 & [R.refine] == 1);
    if isempty(r), continue; end
    for pc = 1:2
        for p = ptx
            for k = 1:numel(S.dist)
                d = S.dist(k);
                if pc == 1
                    g = r.RGwv(k); pl = fspl(d, lam);
                else
                    g = r.RGw(k) - 3.01; pl = 20*log10(f_mhz) + 30*log10(d) - 28;
                end
                rx = p + gtx(pc) + g - lbody(pc) - pl;
                n = n + 1;
                B(n).antenna = cases{c}; B(n).path = char('A' + pc - 1); B(n).ptx = p; B(n).d = d; %#ok<AGROW>
                B(n).g = g; B(n).pl = pl; B(n).rx = rx; B(n).margin = rx - sens; B(n).fm = rx - sens - fade(pc);
                fprintf(fid, '%s,%s,%g,%g,%.2f,%.2f,%.2f,%.2f,%.2f,%.1f,%.2f\n', cases{c}, B(n).path, p, d, S.el_pilot(k), ...
                    g, pl, rx, rx - sens, fade(pc), rx - sens - fade(pc));
            end
        end
    end
end
fclose(fid);
for c = 1:numel(cases)
    fprintf('\n%s\n| Path, power | 3 m | 5 m | 10 m | 20 m |\n|---|---|---|---|---|\n', names{c});
    for pc = 'AB'
        for p = ptx
            q = B(strcmp({B.antenna}, cases{c}) & [B.path] == pc & [B.ptx] == p);
            fprintf('| %s, %g dBm | %s |\n', pc, p, strjoin(arrayfun(@(x) sprintf('%.1f (%.1f)', x.fm, x.g), q, 'UniformOutput', false), ' | '));
        end
    end
end
end
