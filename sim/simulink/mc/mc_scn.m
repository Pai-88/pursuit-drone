function M = mc_scn(T, d)
%MC_SCN  sil_scn with the draw's steady draft and random short dropouts of the two range sensors (from 3.5 s).
M = sil_scn(T);
if d.k == 0, return; end
S = sil_idx(); t = M(:, 1);
M(t >= d.t_wind, 1 + S.wind(1)) = d.wmag * cos(d.wdir);
M(t >= d.t_wind, 1 + S.wind(2)) = d.wmag * sin(d.wdir);
if d.clr, M(:, 1 + S.px) = 100; M(:, 1 + S.hidden) = 1; end   % '@clr': the decorative person out of the room
s = RandStream('mt19937ar', 'Seed', 70000000 + d.k);
z = rand(s, 64, 4);                                    % fixed count, so the two sensors stay paired across cases
a = 3.5; b = 3.5;
for i = 1:64
    a = a - log(z(i, 1)) / max(d.rdrop, 1e-6);         % Poisson bursts, 1 to 4 frames of the 3901 range
    if a < T, M(t >= a & t < a + 0.033 + 0.10 * z(i, 2), 1 + S.r_fail) = 1; end
    b = b - log(z(i, 3)) / max(d.fdrop, 1e-6);         % and of the front ToF
    if b < T, M(t >= b & t < b + 0.033 + 0.10 * z(i, 4), 1 + S.front_dead) = 1; end
end
end
