function pt_step6_sim()
%PT_STEP6_SIM  Builds pursuit_pid_tune.slx and runs step, gust, motor-saturation and hover-noise cases, default against
%   proposed, then checks the Simulink linearisation against the frequency-domain loop used for the margins.
maxNumCompThreads(2);
S = pt_setup();
I = load(fullfile(S.out, 'inputs.mat'));
B = pt_bank(S, I.A);
T = load(fullfile(S.out, 'tunes.mat'));
tA = pt_default_tune(S);
model = 'pursuit_pid_tune';
slprj = fullfile(S.here, 'slprj');
if ~exist(slprj, 'dir'), mkdir(slprj); end
Simulink.fileGenControl('set', 'CacheFolder', slprj, 'CodeGenFolder', slprj);
D0 = pt_sim_data(S, B, tA, T.first, 0.030, 2, 'a', 'roll');
build_pursuit_pid_tune(D0);
load_system(fullfile(S.here, [model '.slx']));
lags = [20 30 40 60] * 1e-3;
Res = struct('lag_ms', {}, 'tune', {}, 'scen', {}, 'A', {}, 'B', {});
traces = struct();
for il = 1:numel(lags)
    for wh = 1:2
        if wh == 1, tB = T.first; tn = 'first'; else, tB = pt_table_tune(T, lags(il)); tn = 'table'; end
        D = pt_sim_data(S, B, tA, tB, lags(il), 2, 'a', 'roll');
        for sc = {'step', 'gust', 'sat', 'noise'}
            E = D;
            switch sc{1}
                case 'step',  E.cmd_t = [0; 1; 1 + D.Ts; 6]; E.cmd_v = [0; 0; 10; 10];
                case 'gust',  E.gust_t = [0; 1; 1 + D.Ts; 1.25; 1.25 + D.Ts; 6]; E.gust_v = [0; 0; 3e-3; 3e-3; 0; 0];
                case 'sat',   E.cmd_t = [0; 1; 1 + D.Ts; 6]; E.cmd_v = [0; 0; 25; 25]; E.u_hi = D.u_h + 0.02;     % 2 % of headroom, sagged cell (est)
                              E.gust_t = [0; 1; 1 + D.Ts; 1.25; 1.25 + D.Ts; 6]; E.gust_v = [0; 0; 3e-3; 3e-3; 0; 0];
                case 'noise', E.noise_gain = 1;
            end
            in = Simulink.SimulationInput(model);
            fn = fieldnames(E);
            for k = 1:numel(fn), in = in.setVariable(fn{k}, E.(fn{k}), 'Workspace', model); end
            o = sim(in);
            mA = metrics(o.att_A(:), o.mix_A(:), o.umax_A(:), E, sc{1});
            mB = metrics(o.att_B(:), o.mix_B(:), o.umax_B(:), E, sc{1});
            Res(end + 1) = struct('lag_ms', lags(il) * 1e3, 'tune', tn, 'scen', sc{1}, 'A', mA, 'B', mB); %#ok<AGROW>
            if wh == 1 && abs(lags(il) - 0.030) < 1e-6 && ~strcmp(sc{1}, 'noise')
                dec = 8;
                traces.(sc{1}) = struct('t', (0:dec:numel(o.att_A) - 1)' * E.Ts, 'attA', o.att_A(1:dec:end), 'attB', o.att_B(1:dec:end), ...
                    'mixA', o.mix_A(1:dec:end), 'mixB', o.mix_B(1:dec:end), 'cmd', interp1(E.cmd_t, E.cmd_v, (0:dec:numel(o.att_A) - 1)' * E.Ts, 'previous', 'extrap'));
            end
            fprintf('lag %2.0f %-5s %-5s | default %s | proposed %s\n', lags(il) * 1e3, tn, sc{1}, show(mA, sc{1}), show(mB, sc{1}));
        end
    end
end
Lc = lin_check(S, B, T.first, model);
save(fullfile(S.out, 'simulink_results.mat'), 'Res', 'traces', 'Lc');
save_system(model);
close_system(model, 0);
end

function t = pt_table_tune(T, lag)
ms = lag * 1e3;
for k = 1:numel(T.table)
    if ms >= T.table{k}.lag_ms(1) && ms <= T.table{k}.lag_ms(2), t = T.table{k}; return; end
end
t = T.table{end};
end

function m = metrics(att, mix, umax, E, sc)
n = numel(att); t = (0:n - 1)' * E.Ts;
m = struct('rise_ms', NaN, 'over_pct', NaN, 'settle_ms', NaN, 'peak_deg', NaN, 'rec_ms', NaN, 'sat_ms', NaN, 'noise_pct', NaN, 'mix_peak', max(abs(mix)));
i1 = find(t >= 1, 1);
switch sc
    case {'step', 'sat'}
        A = E.cmd_v(end);
        y = att(i1:end); tt = t(i1:end) - 1;
        a = find(y >= 0.1 * A, 1); b = find(y >= 0.9 * A, 1);
        if ~isempty(a) && ~isempty(b), m.rise_ms = (tt(b) - tt(a)) * 1e3; end
        m.over_pct = max(0, (max(y) - A) / A * 100);
        out = find(abs(y - A) > 0.05 * A, 1, 'last');
        if ~isempty(out) && out < numel(y), m.settle_ms = tt(out + 1) * 1e3; end
        m.sat_ms = sum(umax(i1:end) >= E.u_hi - 1e-6) * E.Ts * 1e3;
    case 'gust'
        y = att(i1:end); tt = t(i1:end) - 1;
        [m.peak_deg, ip] = max(abs(y));
        q = find(abs(y(ip:end)) < 0.5, 1);
        if ~isempty(q), m.rec_ms = tt(ip + q - 1) * 1e3; end
    case 'noise'
        w = t >= 1;
        v = mix(w) - mean(mix(w));
        m.noise_pct = rms(v) / 1000 * E.du * 100;
end
end

function s = show(m, sc)
switch sc
    case {'step', 'sat'}, s = sprintf('rise %5.0f ms over %5.1f %% settle %5.0f ms sat %4.0f ms', m.rise_ms, m.over_pct, m.settle_ms, m.sat_ms);
    case 'gust', s = sprintf('peak %.2f deg, back in 0.5 deg at %.0f ms', m.peak_deg, m.rec_ms);
    case 'noise', s = sprintf('motor command noise %.3f %% rms', m.noise_pct);
end
end

function Lc = lin_check(S, B, t, model)
% open-loop response of the Simulink model at the PID sum (Simulink Control Design) against the frequency-domain loop
D = pt_sim_data(S, B, pt_default_tune(S), t, 0.030, 2, 'a', 'roll');
hws = get_param(model, 'ModelWorkspace');
fn = fieldnames(D);
for k = 1:numel(fn), assignin(hws, fn{k}, D.(fn{k})); end
io = linio([model '/Proposed gains/PID limit'], 1, 'looptransfer');
io(2) = linio([model '/Proposed gains/Level gain'], 1, 'loopbreak');      % rate loop alone, as the margins are defined
sys = linearize(model, io);
fq = logspace(0, log10(600), 400)';
Lsl = -squeeze(freqresp(sys, 2 * pi * fq));
ch = S.P.chip.ICM42688P; Ts = 1 / ch.fs; z = exp(-2i * pi * fq * Ts);
a = B.air(2); op = B.ops(2).a;
f1 = 465 * [0.97 0.99 1.01 1.03] * sqrt(a.m_g / 131.69);
St = da_stack(S.cfg, ch.fs, ch.hw_fc, op.throttle, f1, da_dyn_worst(S.cfg, ch.fs));
Hg = da_sosresp(St.g, fq, ch.fs); Hd = da_sosresp(St.d, fq, ch.fs);
M = S.P.modal.free.roll; keep = M.w < 2 * pi * 400; w = M.w(keep); r = M.r(keep) * 131.69 / a.m_g;
s = 2i * pi * fq;
el = s .* sum(r ./ (s.^2 + 2 * S.P.zeta * w .* s + w.^2), 2);
Td = max(1, round((ch.hw_delay + Ts + S.P.t_esc) * ch.fs)) * Ts;
G = op.act * (4 * S.P.arm / a.Ixx ./ s + el) ./ (0.030 * s + 1) * 180 / pi / 1000 .* exp(-s * Td);
g = t.roll; bp = (t.tpa_bp - 1000) / 1000; tpa = 1 - (t.tpa_rate / 100) / (1 - bp) * max(op.throttle - bp, 0);
C = S.bf.PTERM * g(1) + S.bf.ITERM * g(2) * Ts ./ (1 - z) + S.bf.DTERM * g(3) * tpa * (1 - z) / Ts .* Hd;
L = G .* Hg .* C;
[pa, ga] = da_margin(L, fq); [ps, gs] = da_margin(Lsl, fq);
Lc = struct('pm_freq', pa, 'gm_freq', ga, 'pm_sl', ps, 'gm_sl', gs, 'max_mag_err_dB', max(abs(20 * log10(abs(Lsl ./ L)))));
fprintf('Simulink linearisation against the frequency model: PM %.2f / %.2f deg, GM %.2f / %.2f dB, largest gain difference %.2f dB\n', ps, pa, gs, ga, Lc.max_mag_err_dB);
end
