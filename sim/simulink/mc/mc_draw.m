function d = mc_draw(k)
%MC_DRAW  Joint draw k (k = 0: nominal, noise seed 1, every perturbation off). Same k, same draw, every case and curve.
%   Distributions and sources: RESULTS_mc.md section 2.
d = struct('k', k, 'm', [], 'ts', 1, 'tauT', [], 'tauR', [], 'drag', [], 'cgx', 0, 'cgy', 0, 'vbat', 4.20, ...
    'seed_err', 0, 'rsig', [], 'rbias', 0, 'flown', [], 'vib', [], 'tofrel', [], 'tofabs', [], 'fbias', 0, ...
    'lat', [], 'boxs', [], 'rdrop', 0, 'fdrop', 0, 'wmag', 0, 'wdir', 0, 'nseed', 1, 't_wind', 0, 'clr', 0);
if k == 0, return; end
s = RandStream('mt19937ar', 'Seed', 20261130 + k);
u = rand(s, 1, 24);
un = @(i, a, b) a + (b - a) * u(i);
d.m = un(1, 0.125, 0.131);
d.ts = un(2, 0.95, 1.05);
d.tauT = un(3, 0.030, 0.060);
d.tauR = un(4, 0.020, 0.040);
if u(5) < 0.5, d.drag = 0.05 + sqrt(u(5) * 0.10 * 0.05); else, d.drag = 0.15 - sqrt((1 - u(5)) * 0.10 * 0.05); end
d.cgx = un(6, -0.002, 0.002);
d.cgy = un(7, -0.002, 0.002);
d.vbat = un(8, 3.85, 4.20);
d.seed_err = un(9, -0.01, 0.01);
d.rsig = un(10, 0.02, 0.04);
d.rbias = un(11, -0.02, 0.02);
d.flown = un(12, 0.4, 1.0);
d.vib = un(13, 1.5, 3.5);
d.tofrel = un(14, 0.008, 0.016);
d.tofabs = un(15, 0.003, 0.008);
d.fbias = un(16, -0.04, 0.04);
d.lat = un(17, 0.045, 0.070);
d.boxs = un(18, 1.0, 2.2);
d.rdrop = un(19, 0, 0.10);
d.fdrop = un(20, 0, 0.10);
d.wmag = un(21, 0, 0.30);
d.wdir = un(22, 0, 2 * pi);
d.nseed = 1000 * k + 7;
end
