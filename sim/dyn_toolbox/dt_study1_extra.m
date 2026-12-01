function X = dt_study1_extra()
%DT_STUDY1_EXTRA  Default-stack crossover against the motor lag, 10 to 60 ms; out/study1_extra.json.
here = fileparts(mfilename('fullpath'));
q = load(fullfile(here, 'out', 'study1.mat')); R = q.R;
q = load(fullfile(here, 'out', 'fe_modes.mat')); M = q.M;
A = dt_mass_props(); P = dt_params(A);
f = unique([logspace(-0.3, log10(2500), 1600) M.free.f_hz(7:60)']);
taus = [0.010 0.020 0.030 0.040 0.060];
X = struct('curve', {}, 'axis', {}, 'tau_ms', {}, 'fc_hz', {}, 'pm_deg', {}, 'gm_db', {}, 'filter_lag_deg', {});
for cv = 'ab'
    cf = R.cfg.default; cf.throttle = P.(['thr_hover_' cv]);
    S = dt_bf_stack(cf);
    for ax = {'roll', 'pitch'}
        for tau = taus
            o = struct('curve', cv, 'tau', tau, 'gain', 1, 'flex', true, 'zeta', P.zeta, 'yaw_sign', 1);
            a = allmargin(dt_rate_loop(S, P, M, ax{1}, f, o).frd);
            fc = max(a.PMFrequency) / 2 / pi;
            g = a.GainMargin(isfinite(a.GainMargin) & a.GainMargin > 1);
            Hg = dt_eval(S.gyro, fc);
            lag = -(rad2deg(angle(Hg)) - 360 * fc * S.sensor_delay_s);
            X(end + 1) = struct('curve', cv, 'axis', ax{1}, 'tau_ms', tau * 1e3, 'fc_hz', fc, ...
                'pm_deg', min(a.PhaseMargin), 'gm_db', 20 * log10(min(g)), 'filter_lag_deg', lag); %#ok<AGROW>
        end
    end
end
fid = fopen(fullfile(here, 'out', 'study1_extra.json'), 'w');
fprintf(fid, '%s', jsonencode(X, 'PrettyPrint', true));
fclose(fid);
end
