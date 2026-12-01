function M = pt_robust_model(S, B, tau_range, aircraft, curve, axis_name)
%PT_ROBUST_MODEL  Uncertain plant (Robust Control Toolbox) and the fixed filters, for one axis of one aircraft.
%   Uncertain: motor lag, inertia across the battery cases, thrust gain, frame mode frequencies.
%   Filters: the exact discrete stack, mapped to continuous time and reduced over the band that matters.
if nargin < 4, aircraft = 2; end
if nargin < 5, curve = 'a'; end
if nargin < 6, axis_name = 'roll'; end
P = S.P;
a = B.air(aircraft);
op = B.ops(aircraft).(curve);
if strcmp(axis_name, 'roll')
    Jv = [B.air.Ixx]; Jn = a.Ixx;
else
    Jv = [B.air.Iyy]; Jn = a.Iyy;
end
allact = arrayfun(@(o) [o.a.act o.b.act o.go.act], B.ops, 'UniformOutput', false);
allact = [allact{:}];
tau = ureal('tau', mean(tau_range), 'Range', tau_range);
kJ = ureal('kJ', 1, 'Range', [min(min(Jv) / Jn, 0.99) max(max(Jv) / Jn, 1.01)]);
kT = ureal('kT', 1, 'Range', [0.8 * min(allact) 1.2 * max(allact)] / op.act);
kw = ureal('kw', 1, 'Range', [0.85 1.15]);
% the two strongest bending modes the gyro reads on this axis
Mo = P.modal.free.(axis_name);
keep = Mo.w > 2 * pi * 90 & Mo.w < 2 * pi * 200;
wk = Mo.w(keep); rk = Mo.r(keep) * 131.69 / a.m_g;
[~, ord] = sort(abs(rk), 'descend');
ord = ord(1:min(2, numel(ord)));
G = (4 * P.arm / Jn) * (1 / kJ) * tf(1, [1 0]);
for q = ord(:)'
    w0 = wk(q) * kw;
    G = G + rk(q) * tf([1 0], [1 2 * P.zeta * w0 w0^2]);
end
G = G * op.act * kT * tf(1, [tau 1]) * 180 / pi / 1000;
chip = P.chip.ICM42688P; fs = chip.fs;
f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
St = da_stack(S.cfg, fs, chip.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, fs));
Hgd = sos2ss(St.g, 1 / fs);
Hdd = sos2ss(St.d, 1 / fs);
Hg = d2c(Hgd, 'tustin');
Hd = d2c(Hdd, 'tustin');
Td = chip.hw_delay + 1 / fs + P.t_esc;
Hg = reduce_band(Hg * ss(pade(tf(1, 1, 'InputDelay', Td), 2)));
M.G = G; M.Hg = Hg; M.Hd = Hd;
M.throttle = op.throttle;
M.J = Jn; M.act = op.act;
M.level_pt3 = tf(1, conv(conv([1 / (2 * pi * S.bf.attitude_hz * 1.961459177) 1], [1 / (2 * pi * S.bf.attitude_hz * 1.961459177) 1]), [1 / (2 * pi * S.bf.attitude_hz * 1.961459177) 1]));
end

function H = sos2ss(sos, Ts)
H = ss(1, 'Ts', Ts);
for k = 1:size(sos, 1)
    H = H * ss(tf(sos(k, 1:3), sos(k, 4:6), Ts, 'Variable', 'z^-1'));
end
H = minreal(H, 1e-8, false);
end

function Hr = reduce_band(H)
% keep the response up to 600 Hz: balanced truncation, order chosen by the fit error
w = 2 * pi * logspace(-0.3, log10(600), 300);
R = reducespec(H, 'balanced');
for n = 6:2:min(16, order(H))
    Hr = getrom(R, Order = n);
    if max(abs(squeeze(freqresp(Hr, w)) - squeeze(freqresp(H, w))) ./ abs(squeeze(freqresp(H, w)))) < 0.02, return; end
end
Hr = getrom(R, Order = min(16, order(H)));
end
