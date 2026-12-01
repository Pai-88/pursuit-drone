function R = fc_eval(S, B, tune, sel)
% GENERATED from sim/pid_tuning/pt_eval.m: plus column 11, the rate-loop delay margin (s, smallest over every crossing),
% and column 12, the attitude-loop delay margin.
%PT_EVAL  Classical and disk margins of one tune on every corner of the bank.
%   tune: roll = [P I D], pitch = [P I D], dmax = [roll pitch], tpa_rate, tpa_bp, level (angle_p_gain).
%   sel (optional): struct with logical masks tau, tg, air on those lists; default all.
%   R.E columns: 1 rate PM, 2 rate GM, 3 attitude PM, 4 attitude GM, 5 rate disk GM, 6 rate disk PM, 7 attitude disk GM,
%   8 attitude disk PM, 9 stable (Nyquist count on both loops), 10 rate crossover Hz.
if nargin < 4, sel = struct(); end
tmask = getm(sel, 'tau', numel(B.tau));
gmask = getm(sel, 'tg', numel(B.tg));
amask = getm(sel, 'air', numel(B.air));
taus = B.tau(tmask); tgs = B.tg(gmask);
f = B.f; s = single(2i * pi * f);
groups = find(amask(B.idx(:, 5)));
if isfield(sel, 'chip'), groups = groups(ismember(B.idx(groups, 1), sel.chip)); end
if isfield(sel, 'axis'), groups = groups(ismember(B.idx(groups, 2), sel.axis)); end
nc = numel(groups) * numel(taus) * 2 * numel(tgs);
E = zeros(nc, 12, 'single');
map = zeros(nc, 9);
bp = (tune.tpa_bp - 1000) / 1000;
lev = tune.level / 10;
n = 0;
% motor lag and thrust gain as one column factor per group
[tt, gg] = meshgrid(taus, tgs); tt = tt(:)'; gg = gg(:)';
Fk = single(gg) ./ (s * single(tt) + 1);
for q = 1:numel(groups)
    g = groups(q);
    id = B.idx(g, :);
    if id(2) == 1, pid = tune.roll; dm = tune.dmax(1); else, pid = tune.pitch; dm = tune.dmax(2); end
    Kp = S.bf.PTERM * pid(1); Ki = S.bf.ITERM * pid(2);
    tpaf = 1 - (tune.tpa_rate / 100) / (1 - bp) * max(B.thr(g) - bp, 0);
    Dg = [pid(3), max(pid(3), dm)];
    G = B.G(:, g); Hg = B.Hg(:, g);
    PI = Kp + Ki * B.Iop(:, id(1));
    for dl = 1:2
        if dl == 2 && Dg(1) == Dg(2)      % D max off: the second level is the same loop
            i1 = n + 1; i2 = n + numel(tt);
            E(i1:i2, :) = E(i1 - numel(tt):i2 - numel(tt), :);
            map(i1:i2, :) = [repmat([id dl], numel(tt), 1), tt(:), gg(:)];
            n = i2;
            continue
        end
        Kd = S.bf.DTERM * Dg(dl) * tpaf;
        C = PI + Kd * B.Dop(:, g);
        L = (G .* Hg .* C) .* Fk;
        Tsp = (G .* PI .* Fk) ./ (1 + L);
        La = lev * B.pt3(:, id(1)) .* Tsp .* Hg ./ s;
        i1 = n + 1; i2 = n + size(L, 2);
        [E(i1:i2, 1), E(i1:i2, 2), fc, E(i1:i2, 11)] = marg(L, f);
        [E(i1:i2, 3), E(i1:i2, 4), ~, E(i1:i2, 12)] = marg(La, f);
        [E(i1:i2, 5), E(i1:i2, 6)] = disk(L);
        [E(i1:i2, 7), E(i1:i2, 8)] = disk(La);
        E(i1:i2, 9) = single(stab(L) & stab(La));
        E(i1:i2, 10) = fc;
        map(i1:i2, :) = [repmat([id dl], size(L, 2), 1), tt(:), gg(:)];
        n = i2;
    end
end
R.E = E;
R.map = map;     % chip axis mcase mscale air curve dlevel tau tg
R.stable = E(:, 9) > 0;
R.pass = R.stable & E(:, 1) >= 45 & E(:, 2) >= 6 & E(:, 3) >= 45 & E(:, 4) >= 6;
R.pass_disk = R.stable & E(:, 5) >= 6 & E(:, 6) >= 45 & E(:, 7) >= 6 & E(:, 8) >= 45;
R.n = nc; R.n_pass = nnz(R.pass); R.n_pass_disk = nnz(R.pass_disk);
R.worst = [min(E(:, 1)) min(E(:, 2)) min(E(:, 3)) min(E(:, 4)) min(E(:, 5)) min(E(:, 6)) min(E(:, 7)) min(E(:, 8))];
R.J = min([E(:, 1) / 45, E(:, 2) / 6, E(:, 3) / 45, E(:, 4) / 6], [], 2);   % 1 or more meets every limit
R.J(~R.stable) = -1;
R.Jd = min([E(:, 5) / 6, E(:, 6) / 45, E(:, 7) / 6, E(:, 8) / 45], [], 2);   % the same limits on disk margins
R.Jd(~R.stable) = -1;
R.fc = E(:, 10);
end

function m = getm(sel, name, n)
if isfield(sel, name), m = sel.(name); else, m = true(1, n); end
end

function [pm, gm, fc, dm] = marg(L, f)
% worst phase and gain margin, every crossing counted (vector form of da_margin)
[nf, nc] = size(L);
m = abs(L);
ph = unwrap(angle(L), [], 1);
dm = inf(nc, 1, 'single'); pm = inf(nc, 1, 'single'); gm = inf(nc, 1, 'single'); fc = nan(nc, 1, 'single');
mask = (m(1:end-1, :) - 1) .* (m(2:end, :) - 1) <= 0;
[r, c] = find(mask);
if ~isempty(r)
    i1 = sub2ind([nf nc], r, c); i2 = sub2ind([nf nc], r + 1, c);
    t = (1 - m(i1)) ./ (m(i2) - m(i1));
    p = ph(i1) + t .* (ph(i2) - ph(i1));
    v = mod(p * 180 / pi + 360, 360) - 180;
    fx = single(f(r)) + t .* single(f(r + 1) - f(r));
    for k = 1:numel(v)      % smallest absolute margin per column
        if v(k) > 0, dm(c(k)) = min(dm(c(k)), v(k) * pi / 180 / (2 * pi * fx(k))); else, dm(c(k)) = 0; end
        if abs(v(k)) < abs(pm(c(k))), pm(c(k)) = v(k); end
        if isnan(fc(c(k))) || fx(k) < fc(c(k)), fc(c(k)) = fx(k); end     % first crossing: the rigid-body one
    end
end
n = floor((ph + pi) / (2 * pi));
[r, c] = find(diff(n, 1, 1) ~= 0);
if ~isempty(r)
    i1 = sub2ind([nf nc], r, c); i2 = sub2ind([nf nc], r + 1, c);
    tgt = max(n(i1), n(i2)) * 2 * pi - pi;
    t = (tgt - ph(i1)) ./ (ph(i2) - ph(i1));
    a = exp(log(m(i1)) + t .* (log(m(i2)) - log(m(i1))));
    v = -20 * log10(a);
    gm = min(gm, accumarray(c, double(v), [nc 1], @min, Inf));
    gm = single(gm);
end
end

function [dgm, dpm] = disk(L)
% balanced disk margin (sigma = 0), as in diskmargin: alpha = 1 / max |S - 1/2|
Sx = 1 ./ (1 + L);
alpha = 1 ./ max(abs(Sx - 0.5), [], 1)';
alpha = min(alpha, 1.999);
dgm = 20 * log10((2 + alpha) ./ (2 - alpha));
dpm = 2 * atand(alpha / 2);
end

function ok = stab(L)
% no encirclement of -1: from the double integrator at low frequency, 1 + L must end near angle 0 without a full turn
phi = unwrap(angle(1 + L), [], 1);
phi = phi - 2 * pi * (phi(1, :) > 0);
ok = abs(phi(end, :))' < pi;
end
