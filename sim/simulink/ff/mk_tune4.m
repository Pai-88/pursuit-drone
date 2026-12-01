% Stage 4, the last: 160 random laws (mt19937ar seed 4), only those with 35 deg at every corner of margin_corners are run.
addpath(fileparts(mfilename('fullpath'))); g = RandStream('mt19937ar', 'Seed', 4); pk = @(v) v(randi(g, numel(v)));
laws = struct(); nf = 0; nv = 0;
for i = 1:160
    L = struct('law', pk({'ffd', 'ffd', 'vff'}), 'clamp', 12, 'nocap', 0, 'est', 1, 'qp', pk([2 3 5 8]), 'tau', pk([0 .1 .2 .3]), 'tau_dn', pk([-1 0 .1]), ...
        'kp', pk([7.3 9 11 13 15 18]), 'kd', pk([10 12 15 18 21]), 'lead', 0, 'kf', pk([.4 .55 .7 .85 1]), 'bias', pk([-.3 -.2 -.1 0 .1]));
    if iscell(L.law), L.law = L.law{1}; end
    if strcmp(L.law, 'ffd') && nf >= 22 || strcmp(L.law, 'vff') && nv >= 10, continue; end
    if strcmp(L.law, 'ffd') && L.bias < -.15 || strcmp(L.law, 'vff') && L.bias > .05, continue; end
    M = margin_corners(L, [0.06 0.09]); if M(1) < 35 || M(2) < 6, continue; end
    if strcmp(L.law, 'ffd'), nf = nf + 1; n = sprintf('f%02d', nf); else, nv = nv + 1; n = sprintf('v%02d', nv); end
    L.pm = M(1); L.gm = M(2); L.al = M(3); laws.(n) = L;
end
laws.f27 = jsondecode(fileread('laws_tune3.json')).f27; laws.v08 = jsondecode(fileread('laws_tune2.json')).v08; laws.f18 = jsondecode(fileread('laws_tune2.json')).f18;
fid = fopen('laws_tune4.json', 'w'); fprintf(fid, '%s', jsonencode(laws, 'PrettyPrint', true)); fclose(fid);
f = fieldnames(laws); fid = fopen('tune4.csv', 'w'); for i = 1:numel(f), fprintf(fid, 'tune4,t1,%s,302,313,ff\n', f{i}); end, fclose(fid);
fprintf('%d ffd %d vff\n', nf, nv);
