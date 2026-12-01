function [J, g, info] = da_quick(P, c, NS, Cf, ref)
%DA_QUICK  Objectives and constraints of the class A search.
%   J = [noise in dB against the default stack: the worse of the P and D inputs, worst over the chips and frame-mode cases;
%   largest P-path phase delay at 50, 80 and 100 Hz, ms].  g <= 0 means no fast corner has less margin than the default.
dB = zeros(numel(NS), 2);
for i = 1:numel(NS)
    N = NS{i}; ch = P.chip.(N.chip);
    c0 = c; c0.dyn_notch_count = 0;
    S0 = da_stack(c0, ch.fs, ch.hw_fc, P.throttle, N.f1);
    S = da_stack(c, ch.fs, ch.hw_fc, P.throttle, N.f1, da_dyn_place(c, N, S0));
    Hg = da_sosresp(S.g, N.f, ch.fs); Hd = da_sosresp(S.d, N.f, ch.fs);
    lf = N.line_f(:);
    Hl = da_sosresp(S.g, lf, ch.fs); Hdl = da_sosresp(S.d, lf, ch.fs);
    lp = repmat(N.line_p, size(N.line_f, 2), 1) / size(N.line_f, 2);
    rP = sqrt(trapz(N.f, abs(Hg).^2 .* N.Sc) + sum(abs(Hl).^2 .* lp));
    rD = sqrt(trapz(N.f, abs(Hg .* Hd).^2 .* N.Sc) + sum(abs(Hl .* Hdl).^2 .* lp));
    info.rmsP(i) = rP; info.rmsD(i) = rD;
    if ~isempty(ref)
        dB(i, :) = 20 * log10([rP / ref.rmsP(i), rD / ref.rmsD(i)]);
    end
    if i == 1
        fp = (0.5:0.5:100)'; iq = [100 160 200];
        Hp = da_sosresp(S.g, fp, ch.fs);
        phP = unwrap(angle(Hp)); phD = unwrap(angle(Hp .* da_sosresp(S.d, fp, ch.fs)));
        info.delayP = (-phP(iq) ./ (2 * pi * fp(iq)))' * 1000 + ch.hw_delay * 1000;
        info.delayD = (-phD(iq) ./ (2 * pi * fp(iq)))' * 1000 + ch.hw_delay * 1000;
        info.delay = max(info.delayP);
    end
end
J = [max(dB(:)), info.delay];
n = numel(Cf);
pm = zeros(n, 1); gm = pm; pa = pm; ga = pm;
St = struct();
for k = 1:n
    q = Cf(k);
    key = [q.chip '_' q.curve];
    if ~isfield(St, key)
        ch = P.chip.(q.chip);
        St.(key) = da_stack(c, ch.fs, ch.hw_fc, P.ops.(q.curve).throttle, NS{1}.f1, da_dyn_worst(c, ch.fs));
    end
    fg = logspace(log10(0.5), log10(min(900, 0.49 * St.(key).fs)), 520)';
    o = da_loop(P, St.(key), q.chip, q.axis, q.tau, q.mcase, q.mscale, q.dboost, q.curve, fg);
    [pm(k), gm(k)] = da_margin(o.L, fg);
    [pa(k), ga(k)] = da_margin(o.Lang, fg);
end
info.pm = pm; info.gm = gm; info.pa = pa; info.ga = ga;
if isempty(ref), g = []; else, g = [ref.pm - pm; ref.gm - gm; ref.ga - ga]; end
end
