function B = pt_bank(S, A)
%PT_BANK  Frequency responses of every plant corner, stored so a tune can be scored in about a second.
%   Same physics as da_plant and da_loop. Group = chip x axis x frame case x mode scale x aircraft x thrust curve.
%   Inside a group the corners are motor lag x D level x thrust gain.
P = S.P;
B.tau = [10 15 20 30 40 50 60] * 1e-3;       % s, motor lag (est)
B.tg = [0.8 1 1.2];                          % thrust gain about the curve (est)
B.dlev = [0 1];                              % 0 base D, 1 D max
B.chips = P.chips;
B.axes = {'roll', 'pitch'};
B.mcases = {'free', 'bond', 'slip'};
B.mscales = [0.85 1 1.15];
B.curves = P.curves;
B.air = A.case;
B.f = logspace(log10(0.5), log10(900), 900)';
f = B.f; s = 2i * pi * f; nf = numel(f);
ng = numel(B.chips) * 2 * 3 * 3 * numel(B.air) * numel(B.curves);
B.G = complex(zeros(nf, ng, 'single'));      % plant, mixer output to gyro rate / 1000, without motor lag
B.Hg = complex(zeros(nf, ng, 'single'));     % gyro path
B.Dop = complex(zeros(nf, ng, 'single'));    % derivative with the D filters
B.Iop = complex(zeros(nf, 2, 'single'));     % integrator per chip
B.pt3 = complex(zeros(nf, 2, 'single'));     % attitude PT3 per chip
idx = zeros(ng, 6); thr = zeros(ng, 1);
for ic = 1:2
    ch = P.chip.(B.chips{ic}); Ts = 1 / ch.fs; z = exp(-2i * pi * f * Ts);
    B.Iop(:, ic) = single(Ts ./ (1 - z));
    w = 2 * pi * S.bf.attitude_hz * 1.961459177 * Ts; k = w / (w + 1);
    B.pt3(:, ic) = single((k ./ (1 - (1 - k) * z)).^3);
end
g = 0;
for ia = 1:numel(B.air)
    a = B.air(ia);
    ops = pt_ops(S, a.m_g);
    B.ops(ia) = ops;
    f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
    rr = 131.69 / a.m_g;                     % modal gain rises as the aircraft gets lighter (est)
    for ic = 1:2
        ch = P.chip.(B.chips{ic}); Ts = 1 / ch.fs; z = exp(-2i * pi * f * Ts);
        Td = ch.hw_delay + Ts + P.t_esc;
        del = exp(-2i * pi * f * Td);
        for iv = 1:numel(B.curves)
            op = ops.(B.curves{iv});
            St = da_stack(S.cfg, ch.fs, ch.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, ch.fs));
            Hg = da_sosresp(St.g, f, St.fs);
            Hd = da_sosresp(St.d, f, St.fs);
            Dop = (1 - z) / Ts .* Hd;
            for ix = 1:2
                ax = B.axes{ix};
                if ix == 1, J = a.Ixx; else, J = a.Iyy; end
                for im = 1:3
                    M = P.modal.(B.mcases{im}).(ax);
                    for ik = 1:3
                        w = M.w * B.mscales(ik);
                        el = s .* sum(M.r ./ (s.^2 + 2 * P.zeta * w .* s + w.^2), 2) * rr;
                        g = g + 1;
                        Gp = op.act * (4 * P.arm / J ./ s + el) * 180 / pi / 1000 .* del;
                        B.G(:, g) = single(Gp);
                        B.Hg(:, g) = single(Hg);
                        B.Dop(:, g) = single(Dop);
                        idx(g, :) = [ic ix im ik ia iv];
                        thr(g) = op.throttle;
                    end
                end
            end
        end
    end
end
B.idx = idx; B.thr = thr; B.ng = ng;
B.ncorner = ng * numel(B.tau) * 2 * numel(B.tg);
end
