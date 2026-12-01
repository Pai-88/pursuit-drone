function S = da_report()
%DA_REPORT  Results table, Pareto front, floor comparison and the proposed CLI file, all from the saved stages.
here = fileparts(mfilename('fullpath')); out = fullfile(here, 'out');
P = da_params();
a = load(fullfile(out, 'stage_1.mat')); c3 = load(fullfile(out, 'stage_3.mat'));
d = load(fullfile(out, 'stage_4.mat')); e = load(fullfile(out, 'stage_5.mat'));
rows = {};
for k = 1:numel(d.T)
    t = d.T(k); v = d.V(strcmp({d.V.name}, t.name));
    def = d.T(strcmp({d.T.name}, 'Default stack') & strcmp({d.T.chip}, t.chip));
    rows(end + 1, :) = {'A', t.name, t.chip, t.rmsP, t.rmsD, db(t.rmsP / def.rmsP), db(t.rmsD / def.rmsD), t.rmsU, ...
        t.lag.lagP(1), t.lag.lagP(2), t.lag.lagP(3), t.lag.gdP(1), t.lag.gdP(2), t.lag.gdP(3), ...
        v.pm_rate, v.gm_rate, v.pm_ang, v.gm_ang, v.n_pass, v.n}; %#ok<AGROW>
end
for ch = P.chips
    def = d.T(strcmp({d.T.name}, 'Default stack') & strcmp({d.T.chip}, ch{1}));
    for r = e.B.(ch{1})
        rows(end + 1, :) = {'B', r.name, ch{1}, r.rmsP, r.rmsD, db(r.rmsP / def.rmsP), db(r.rmsD / def.rmsD), r.rmsU, ...
            r.lag.lagP(1), r.lag.lagP(2), r.lag.lagP(3), r.lag.gdP(1), r.lag.gdP(2), r.lag.gdP(3), ...
            r.margins.pm_rate, r.margins.gm_rate, r.margins.pm_ang, r.margins.gm_ang, r.margins.n_pass, r.margins.n}; %#ok<AGROW>
    end
end
T = cell2table(rows, 'VariableNames', {'class', 'candidate', 'chip', 'rms_P_dps', 'rms_D_dps', 'dB_P', 'dB_D', 'rms_motor_pct', ...
    'lag50_deg', 'lag80_deg', 'lag100_deg', 'gd50_ms', 'gd80_ms', 'gd100_ms', 'worst_rate_PM', 'worst_rate_GM', ...
    'worst_att_PM', 'worst_att_GM', 'corners_pass', 'corners'});
writetable(T, fullfile(out, 'results_table.csv'));
F = array2table(c3.front_td, 'VariableNames', {'worst_noise_dB_vs_default', 'max_P_delay_ms', 'no_delay_increase'});
writetable(F, fullfile(out, 'pareto_front.csv'));
% total rate error at the default stack's delay: default stack against the Wiener floor
for ch = P.chips
    X = da_noise_td(P, ch{1});
    c = P.chip.(ch{1});
    Sd = da_stack(da_cfg_default(), c.fs, c.hw_fc, P.throttle, X.N.f1);
    f = (1:80)'; ph = unwrap(angle(da_sosresp(Sd.g, f, c.fs)));
    ds = round(-ph(end) / (2 * pi * 80) * c.fs);
    Y = da_td_run(P, da_cfg_default(), X, X.noise + X.truth);
    i0 = round(0.5 * X.fs) + 1;
    S.err_default_at_delay.(ch{1}) = rms(Y.yP(i0:end) - X.truth((i0:end) - ds));
    w = e.B.(ch{1})(strcmp({e.B.(ch{1}).name}, 'Causal Wiener at default delay (floor)'));
    S.err_wiener.(ch{1}) = w.err;
    S.floor_dB.(ch{1}) = db(w.err / S.err_default_at_delay.(ch{1}));
    S.delay_samples.(ch{1}) = ds;
end
hdr = {'PURSUIT-1 gyro and D-term filter settings, Betaflight 2026.6.2. Proposed, not applied, never flown.', ...
    'Result of the filter study: keep the firmware defaults. No stock setting was at least 0.5 dB quieter on every', ...
    'chip and vibration case without losing margin or adding delay, so these lines are the default values.', ...
    'They do NOT make the loop meet 45 deg and 6 dB. With the stock PID gains that needs a motor lag of 11 to 12 ms.', ...
    'Vibration levels and motor lag are estimates until the first blackbox log.'};
if ~c3.best_is_default
    hdr{2} = 'Result of the filter study: lower noise on every chip and vibration case with no less margin and no more delay.';
    hdr{3} = 'These lines differ from the firmware defaults.';
end
da_write_cli(c3.best, fullfile(out, 'proposed_cli.txt'), hdr);
S.lag_default = a.lag_default;
save(fullfile(out, 'report.mat'), 'S');
end

function v = db(r)
v = 20 * log10(r);
end
