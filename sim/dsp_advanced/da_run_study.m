function da_run_study(stages)
%DA_RUN_STUDY  Gyro filter study, stage by stage. Each stage saves out/stage_N.mat, so a stopped run resumes.
%   Serial: no parallel pool, two computational threads. The limits are 45 deg and 6 dB on every corner.
%   Filter settings only: no PID, TPA or other gain change is made or scored here.
maxNumCompThreads(2);
here = fileparts(mfilename('fullpath'));
addpath(here);
out = fullfile(here, 'out');
if nargin < 1, stages = 1:6; end
P = da_params();
for s = stages
    f = fullfile(out, sprintf('stage_%d.mat', s));
    t0 = tic;
    switch s
        case 1, R = stage1(P); save(f, '-struct', 'R');
        case 2, O = da_optimise(P, 70, 45, 1500); save(f, 'O');
        case 3, R = stage3(P, out); save(f, '-struct', 'R');
        case 4, R = stage4(P, out); save(f, '-struct', 'R');
        case 5, R = stage5(P, out); save(f, '-struct', 'R');
        case 6, R = stage6(P, out); save(f, '-struct', 'R');
    end
    fprintf('stage %d done in %.0f s\n', s, toc(t0));
end
end

function L = lag_limit(P, c)
% motor lags (ms) at which this stack meets 45 deg and 6 dB on every other corner: [lowest highest], NaN if none
t = (4:1:40) / 1000;
ok = false(size(t));
for k = 1:numel(t), ok(k) = all(getfield(da_margins_all(P, c, da_corners(P, t(k))), 'pass')); end %#ok<GFLD>
if any(ok), L = [t(find(ok, 1)), t(find(ok, 1, 'last'))] * 1000; else, L = [NaN NaN]; end
end

function n = no_filters(c)
n = c; n.gyro_lpf1_dyn_min_hz = 0; n.gyro_lpf1_static_hz = 0; n.gyro_lpf2_static_hz = 0; n.rpm_filter_harmonics = 0;
n.dyn_notch_count = 0; n.dterm_lpf1_dyn_min_hz = 0; n.dterm_lpf1_static_hz = 0; n.dterm_lpf2_static_hz = 0;
end

function R = stage1(P)
C = da_corners(P);
c = da_cfg_default();
R.ncorners = numel(C);
R.default = da_margins_all(P, c, C);
R.nofilter = da_margins_all(P, no_filters(c), C);
R.lag_default = lag_limit(P, c);
R.lag_nofilter = lag_limit(P, no_filters(c));
R.tau = P.tauT_set;
for k = 1:numel(R.tau)
    i = [C.tau] == R.tau(k);
    R.by_lag(k, :) = [min(R.default.each(i, 1)), max(R.default.each(i, 1)), min(R.default.each(i, 2)), ...
        min(R.default.each(i, 4)), sum(R.default.pass(i)), sum(i), min(R.nofilter.each(i, 1))];
end
end

function R = stage3(P, out)
s = load(fullfile(out, 'stage_2.mat')); O = s.O;
C = da_corners(P);
d = load(fullfile(out, 'stage_1.mat'));
[~, ia] = unique(round(O.X, 3), 'rows');
XP = O.X(ia, :); FP = O.F(ia, :);
[~, o1] = sort(FP(:, 1)); o1 = o1(1:min(36, numel(o1)));
XP = XP(o1, :); FP = FP(o1, :);
[~, ref] = da_td_J(P, da_cfg_default(), 1, []);
NS1 = {da_noise_model(P, 'ICM42688P')};
[~, ~, i0] = da_quick(P, da_cfg_default(), NS1, O.Cf(1), []);
Jt = zeros(size(XP, 1), 1); okd = false(size(Jt)); dl = zeros(size(XP, 1), 6);
for k = 1:size(XP, 1)
    ck = da_x2cfg(XP(k, :));
    Jt(k) = da_td_J(P, ck, 1, ref);
    [~, ~, ik] = da_quick(P, ck, NS1, O.Cf(1), []);
    dl(k, :) = [ik.delayP - i0.delayP, ik.delayD - i0.delayD];
    okd(k) = all(dl(k, :) <= 1e-3);
end
R.front_td = [Jt, FP(:, 2), okd]; R.XP = XP; R.dl = dl; R.front = O.F;
R.default_delay = [i0.delayP, i0.delayD];
R.refine = da_refine(P, O, 180);
% a setting is adopted only if it is at least 0.5 dB quieter on the worst case, on the search record and on two
% held-out records, with no less margin and no more delay than the default stack
cand = [XP(okd & Jt <= -0.5, :); R.refine.x];
R.best = []; R.tried = 0;
Jc = zeros(size(cand, 1), 1);
for k = 1:size(cand, 1), Jc(k) = da_td_J(P, da_x2cfg(cand(k, :)), 1, ref); end
[~, ord] = sort(Jc);
[~, r2] = da_td_J(P, da_cfg_default(), 2, []); [~, r3] = da_td_J(P, da_cfg_default(), 3, []);
for k = ord(:)'
    if Jc(k) > -0.5, break; end
    c = da_x2cfg(cand(k, :));
    if da_td_J(P, c, 2, r2) > -0.5 || da_td_J(P, c, 3, r3) > -0.5, continue; end
    [~, ~, ik] = da_quick(P, c, NS1, O.Cf(1), []);
    dd = [ik.delayP - i0.delayP, ik.delayD - i0.delayD];
    if any(dd > 1e-3), continue; end
    m = da_margins_all(P, c, C);
    R.tried = R.tried + 1;
    if m.pm_rate >= d.default.pm_rate && m.gm_rate >= d.default.gm_rate && m.gm_ang >= d.default.gm_ang && m.pm_ang >= d.default.pm_ang - 0.05
        R.best = c; R.best_m = m; R.best_J = Jc(k); R.best_ddelay = dd;
        break
    end
end
R.best_is_default = isempty(R.best);
if R.best_is_default
    R.best = da_cfg_default(); R.best_m = d.default; R.best_J = 0; R.best_ddelay = zeros(1, 6);
end
R.pareto_best_J = min(Jt);
end

function V = variants(best, isdef)
d = da_cfg_default();
V = struct('name', {}, 'c', {});
V(end + 1) = struct('name', 'Default stack', 'c', d);
if ~isdef, V(end + 1) = struct('name', 'Best class A', 'c', best); end
a = d; a.dyn_notch_count = 1; a.dyn_notch_q = 500; a.dyn_notch_min_hz = 200; a.rpm_filter_harmonics = 2;
V(end + 1) = struct('name', 'One narrow dynamic notch, 2 RPM harmonics', 'c', a);
a2 = a; a2.gyro_hardware_lpf = 'OPTION_1';
V(end + 1) = struct('name', 'Same, sensor filter 536 Hz', 'c', a2);
n = d; n.gyro_notch1_hz = 118; n.gyro_notch1_cutoff = 100; n.gyro_notch2_hz = 128; n.gyro_notch2_cutoff = 110;
V(end + 1) = struct('name', 'Default + static notches on bending modes', 'c', n);
b = n; b.dterm_notch_hz = 118; b.dterm_notch_cutoff = 100; b.dyn_notch_count = 7; b.dyn_notch_min_hz = 40;
b.gyro_lpf1_type = 'PT3'; b.dterm_lpf1_type = 'PT3';
V(end + 1) = struct('name', 'Everything stacked', 'c', b);
e = d; e.dyn_notch_count = 0;
V(end + 1) = struct('name', 'Default without dynamic notch', 'c', e);
end

function R = stage4(P, out)
s = load(fullfile(out, 'stage_3.mat'));
C = da_corners(P);
V = variants(s.best, s.best_is_default);
V(1).pm_rate = 0; V(1).gm_rate = 0; V(1).pm_ang = 0; V(1).gm_ang = 0; V(1).n_pass = 0; V(1).n = 0; V(1).lag_limit = [NaN NaN];
T = struct('name', {}, 'chip', {}, 'rmsP', {}, 'rmsD', {}, 'rmsU', {}, 'err', {}, 'lag', {});
for v = 1:numel(V)
    m = da_margins_all(P, V(v).c, C);
    V(v).pm_rate = m.pm_rate; V(v).gm_rate = m.gm_rate; V(v).pm_ang = m.pm_ang; V(v).gm_ang = m.gm_ang;
    V(v).n_pass = m.n_pass; V(v).n = m.n; V(v).lag_limit = lag_limit(P, V(v).c);
    for ch = P.chips
        X = da_noise_td(P, ch{1});
        Y = da_td_run(P, V(v).c, X);
        M = da_td_metrics(P, Y.yP, Y.yD, X.fs);
        Yt = da_td_run(P, V(v).c, X, X.noise + X.truth);
        i0 = round(0.5 * X.fs) + 1;
        chp = P.chip.(ch{1});
        S = da_stack(V(v).c, chp.fs, chp.hw_fc, P.throttle, X.N.f1);
        T(end + 1) = struct('name', V(v).name, 'chip', ch{1}, 'rmsP', M.rmsP, 'rmsD', M.rmsD, 'rmsU', M.rmsU, ...
            'err', rms(Yt.yP(i0:end) - X.truth(i0:end)), 'lag', da_phase(P, S, ch{1})); %#ok<AGROW>
    end
end
R.T = T; R.V = V;
cases = {'nominal', {}; 'modes -15 %', {'mscale', 0.85}; 'modes +15 %', {'mscale', 1.15}; 'cell free to turn', {'mcase', 'slip'}; ...
    'rotor 392 Hz', {'f1_scale', 392 / 465}; 'rotor 565 Hz', {'f1_scale', 565 / 465}; ...
    'rpm error -3 %', {'rpm_err', -0.03}; 'rpm error +3 %', {'rpm_err', 0.03}; 'rpm dropout', {'dropout', true}; 'spin-up sweep', {'scenario', 'spinup'}};
Rb = struct('case', {}, 'chip', {}, 'variant', {}, 'dP', {}, 'dD', {}, 'defP', {}, 'defD', {});
for k = 1:size(cases, 1)
    for ch = P.chips
        X = da_noise_td(P, ch{1}, cases{k, 2}{:});
        a = da_td_run(P, V(1).c, X); Ma = da_td_metrics(P, a.yP, a.yD, X.fs);
        for v = 2:numel(V)
            b = da_td_run(P, V(v).c, X); Mb = da_td_metrics(P, b.yP, b.yD, X.fs);
            Rb(end + 1) = struct('case', cases{k, 1}, 'chip', ch{1}, 'variant', V(v).name, 'dP', 20 * log10(Mb.rmsP / Ma.rmsP), ...
                'dD', 20 * log10(Mb.rmsD / Ma.rmsD), 'defP', Ma.rmsP, 'defD', Ma.rmsD); %#ok<AGROW>
        end
    end
end
R.robust = Rb;
end

function R = stage5(P, ~)
C = da_corners(P);
d = da_cfg_default();
R.B = struct(); R.C = struct();
for ch = P.chips
    X = da_noise_td(P, ch{1});
    B = da_class_b(P, ch{1}, X, d, C);
    rows = struct('name', {}, 'rmsP', {}, 'rmsD', {}, 'rmsU', {}, 'err', {}, 'lag', {}, 'margins', {});
    for k = 1:numel(B)
        M = da_td_metrics(P, B(k).yP, B(k).yD, X.fs);
        mm = rmfield(B(k).margins, {'each', 'pass'});
        rows(end + 1) = struct('name', B(k).name, 'rmsP', M.rmsP, 'rmsD', M.rmsD, 'rmsU', M.rmsU, 'err', B(k).err, ...
            'lag', B(k).lag, 'margins', mm); %#ok<AGROW>
    end
    R.B.(ch{1}) = rows;
    R.C.(ch{1}) = da_class_c(X, P);
    Y = da_td_run(P, d, X, X.noise + X.truth);
    i0 = round(0.5 * X.fs) + 1;
    R.err_default.(ch{1}) = rms(Y.yP(i0:end) - X.truth(i0:end));
end
end

function R = stage6(P, out)
s = load(fullfile(out, 'stage_3.mat'));
V = variants(s.best, s.best_is_default);
ls = [0.25 1 4]; fsn = [0.25 1 4];
R.scale = zeros(0, 2); R.dBP = zeros(0, numel(V)); R.dBD = R.dBP;
for a = ls
    for b = fsn
        N = da_noise_model(P, 'ICM42688P', 'line_scale', a, 'frame_scale', b);
        q = zeros(2, numel(V));
        for v = 1:numel(V)
            Q = da_eval_cfg(P, V(v).c, N);
            q(:, v) = [Q.rmsP; Q.rmsD];
        end
        R.scale(end + 1, :) = [a b];
        R.dBP(end + 1, :) = 20 * log10(q(1, :) / q(1, 1));
        R.dBD(end + 1, :) = 20 * log10(q(2, :) / q(2, 1));
    end
end
R.names = {V.name};
[~, R.order] = sort(R.dBP, 2);
R.rank_holds = all(all(R.order == R.order(5, :)));
end
