function R = dt_study1()
%DT_STUDY1  Frame modes against the rotor and the Betaflight filter stack; stores out/study1.mat and .json.
here = fileparts(mfilename('fullpath'));
cd(here);
A = dt_mass_props();
P = dt_params(A);
Sm = load(fullfile(here, 'out', 'fe_modes.mat'));
M = Sm.M;
R.op = rmfield(P, {'tpa'});

% filter configurations at hover, thrust curve a
base = dt_bf_defaults('ICM42688P');
base.f1_hz = P.f1_hz(2) * ones(1, 4);
base.throttle = P.thr_hover_a;
C = struct();
C.default = base;
C.default_captured = base;  C.default_captured.dyn_notch_hz = [117.8 431.3 578.6];   % notches on frame modes
C.proposed = proposed(base);
C.proposed_aaf = C.proposed; C.proposed_aaf.hw_lpf = 'OPTION_1'; C.proposed_aaf.hw_fc_hz = 536;
b = dt_bf_defaults('BMI270'); b.f1_hz = base.f1_hz; b.throttle = base.throttle;
C.bmi270_default = b;
C.bmi270_proposed = proposed(b);
C.pid_4k = base; C.pid_4k.pid_denom = 2;
names = fieldnames(C);

% phase and group delay
fq = [10 20 30 50 80 100];
for n = 1:numel(names)
    S = dt_bf_stack(C.(names{n}));
    [Hg, gg] = dt_eval(S.gyro, fq);
    [Hd, gd] = dt_eval(S.dterm, fq);
    w = 2 * pi * fq(:);
    ps = -rad2deg(w * S.sensor_delay_s);
    T.f_hz = fq;
    T.gyro_phase_deg = (rad2deg(unwrap(angle(Hg))) + ps)';
    T.gyro_delay_ms = ((gg + S.sensor_delay_s) * 1e3)';
    T.gyro_gain_db = (20 * log10(abs(Hg)))';
    T.dpath_phase_deg = (rad2deg(unwrap(angle(Hg))) + ps + rad2deg(unwrap(angle(Hd))))';
    T.dpath_delay_ms = ((gg + gd + S.sensor_delay_s) * 1e3)';
    T.dfilt_phase_deg = rad2deg(unwrap(angle(Hd)))';
    grp = unique({S.gyro.group}, 'stable');
    T.groups = [grp, {'sensor delay'}, unique({S.dterm.group}, 'stable')];
    tab = zeros(numel(T.groups), numel(fq));
    for g = 1:numel(grp)
        B = S.gyro(strcmp({S.gyro.group}, grp{g}));
        tab(g, :) = rad2deg(unwrap(angle(dt_eval(B, fq))))';
    end
    tab(numel(grp) + 1, :) = ps';
    dg = unique({S.dterm.group}, 'stable');
    for g = 1:numel(dg)
        B = S.dterm(strcmp({S.dterm.group}, dg{g}));
        tab(numel(grp) + 1 + g, :) = rad2deg(unwrap(angle(dt_eval(B, fq))))';
    end
    T.block_phase_deg = tab;
    T.gyro_lpf1_hz = S.gyro_lpf1_hz;
    T.dterm_lpf1_hz = S.dterm_lpf1_hz;
    R.phase.(names{n}) = T;
end

% modes: pattern, gyro visibility, loop gain through each mode
fm = M.free.f_hz(7:end);
Sd = dt_bf_stack(C.default);
Sp = dt_bf_stack(C.proposed);
axes_ = {'roll', 'pitch', 'yaw'};
for cs = {'free', 'bond', 'slip'}
    F = M.(cs{1});
    k = 7:numel(F.f_hz);
    Q = struct();
    Q.f_hz = F.f_hz(k);
    for a = 1:3
        [bk, ck, pat] = dt_mode_gains(F, axes_{a});
        o = struct('curve', 'a', 'tau', 0.040, 'gain', 1, 'flex', false, 'zeta', P.zeta, 'yaw_sign', 1);
        L0 = dt_rate_loop(Sd, P, M, axes_{a}, Q.f_hz, o);
        wk = 2 * pi * Q.f_hz;
        Q.residue.(axes_{a}) = bk(k) .* ck(k);
        Q.peak_db.(axes_{a}) = 20 * log10(abs(L0.Cact) .* abs(bk(k) .* ck(k)) ./ (2 * P.zeta * wk));
        Lr = abs(L0.L_rigid);
        Q.over_rigid_db.(axes_{a}) = 20 * log10(abs(bk(k) .* ck(k)) ./ (2 * P.zeta * wk) ./ (Lr ./ abs(L0.Cact)));
        Q.board_rot.(axes_{a}) = ck(k);
    end
    Q.pattern = pat(k, :);             % collective, roll, pitch, yaw
    Q.seat_z = squeeze(F.seat(:, 3, k))';
    R.modes.(cs{1}) = Q;
end

% rate loop: default gains, then D raised
f = unique([logspace(0, log10(2500), 1400) fm(fm < 2500)']);
loops = {'default', 'proposed', 'proposed_aaf'};
for n = 1:numel(loops)
    for ax = {'roll', 'pitch'}
        for cv = 'ab'
            for tau = P.tau_motor
                cf = C.(loops{n}); cf.throttle = P.(['thr_hover_' cv]);
                S = dt_bf_stack(cf);
                o = struct('curve', cv, 'tau', tau, 'gain', 1, 'flex', true, 'zeta', P.zeta, 'yaw_sign', 1);
                m = margins(dt_rate_loop(S, P, M, ax{1}, f, o));
                key = sprintf('%s_%s_%c_%02.0f', loops{n}, ax{1}, cv, tau * 1e3);
                R.loop.(key) = m;
            end
        end
    end
end
% D sweep on roll, curve a, 40 ms, with and without TPA at hover
dm = 1:0.25:8;
for n = 1:numel(loops)
    S = dt_bf_stack(C.(loops{n}));
    for tp = [true false]
        pm = nan(size(dm)); fc = pm; gm = pm;
        for q = 1:numel(dm)
            o = struct('curve', 'a', 'tau', 0.040, 'gain', 1, 'dmult', dm(q), 'tpa', tp, 'flex', true, ...
                'zeta', P.zeta, 'yaw_sign', 1);
            m = margins(dt_rate_loop(S, P, M, 'roll', f, o));
            pm(q) = m.pm_deg; fc(q) = m.fc_hz; gm(q) = m.gm_db;
        end
        key = sprintf('%s_tpa%d', loops{n}, tp);
        R.dsweep.(key) = struct('dmult', dm, 'pm_deg', pm, 'fc_hz', fc, 'gm_db', gm);
    end
end
R.cfg = C;
save(fullfile(here, 'out', 'study1.mat'), 'R');
J = R; J = rmfield(J, 'cfg');
fid = fopen(fullfile(here, 'out', 'study1.json'), 'w');
fprintf(fid, '%s', jsonencode(J, 'PrettyPrint', true));
fclose(fid);
end

function c = proposed(c)
c.dyn_q = 5.0;                  % dyn_notch_q 500
c.dyn_notch_hz = 400;           % dyn_notch_count 1, range 200 to 600: the start position
c.rpm_harmonics = 2;            % two-blade props
c.rpm_weights = [1 1];
end

function m = margins(Lp)
a = allmargin(Lp.frd);
fc = a.PMFrequency(:) / (2 * pi);
pm = a.PhaseMargin(:);
[fc, i] = sort(fc); pm = pm(i);
m.fc_hz = NaN; m.pm_deg = NaN; m.n_crossings = numel(fc);
if ~isempty(fc), m.fc_hz = fc(end); m.pm_deg = min(pm); end
g = a.GainMargin(:);
g = g(isfinite(g) & g > 1);
m.gm_db = NaN;
if ~isempty(g), m.gm_db = 20 * log10(min(g)); end
end
