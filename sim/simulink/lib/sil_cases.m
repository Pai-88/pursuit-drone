function out = sil_cases(ids, part, nparts)
%SIL_CASES  The scenarios of the deployment SIL on pursuit_sil.slx: run them, score them, write out/sil/*.json.
%   sil_cases()                  every case
%   sil_cases({'s13', 's14'})    the cases whose id starts with one of these
%   sil_cases(ids, k, n)         part k of n (for two or three MATLAB processes side by side)
%
% Each case states the requirement it tests and its pass criterion. The numbers of scenarios 1 to 12 carry over from
% the retired Python SIL (sim/deploy_sil/old): same stimulus, same criterion, now on the onboard command path (the real
% MaixCAM app or a scripted v3 source over the UART), at the as-ordered mass and on Betaflight's real ANGLE structure.
% A failed case is a finding, not a test bug: nothing here is tuned to pass.
here = fileparts(fileparts(mfilename('fullpath')));
addpath(here); addpath(fullfile(here, 'lib'));
outdir = getenv('PURSUIT_SIL_OUT');
if isempty(outdir), outdir = fullfile(here, 'out', 'sil'); end
if ~isfolder(outdir), mkdir(outdir); end
tsdir = fullfile(outdir, 'ts');
if ~isfolder(tsdir), mkdir(tsdir); end
global SIL_LAST_O %#ok<GVMIS>
if nargin < 1 || isempty(ids), ids = {''}; end
if nargin < 2, part = 1; nparts = 1; end
list = case_list();
keep = false(numel(list), 1);
for k = 1:numel(list)
    keep(k) = any(cellfun(@(x) startsWith(list(k).id, x), ids));
end
list = list(keep);
list = list(part:nparts:end);
out = [];
for k = 1:numel(list)
    c = list(k);
    fn = fullfile(outdir, [c.id '.json']);
    t0 = tic;
    SIL_LAST_O = [];
    try
        r = c.fun();
    catch e
        fprintf('%s failed: %s\n', c.id, getReport(e, 'basic'));
        continue
    end
    if ~isempty(SIL_LAST_O)
        r = add_current(r, SIL_LAST_O);
        if any(strcmp(c.id, ts_list())) || startsWith(c.id, 's22') || startsWith(c.id, 's23') || ...
                strcmp(getenv('PURSUIT_SIL_TS'), 'all')
            save_ts(fullfile(tsdir, [c.id '.mat']), SIL_LAST_O);
        end
    end
    r = orderfields_first(r);
    res = struct('id', c.id, 'scenario', c.scenario, 'curve', c.curve, 'req', c.req, 'crit', c.crit, ...
        'old', c.old, 'pass', logical(r.pass), 'metrics', rmfield(r, 'pass'), 'wall_s', round(toc(t0), 1));
    fid = fopen(fn, 'w');
    fprintf(fid, '%s', jsonencode(res, 'PrettyPrint', true));
    fclose(fid);
    fprintf('%-34s %s  (%.0f s)\n', c.id, ternary(res.pass, 'pass', 'FAIL'), res.wall_s);
    out = [out; res]; %#ok<AGROW>
end
end

% ================================================================= the case list
function L = case_list()
L = struct('id', {}, 'scenario', {}, 'curve', {}, 'req', {}, 'crit', {}, 'old', {}, 'fun', {});
curves = {'go', 'b'};
for ci = 1:2
    cv = curves{ci};
    sfx = ['_' cv];
    oldc = ternary(strcmp(cv, 'go'), 'squared', 'vendor');
    % --- 1. take-off and hover
    L = add(L, ['s01_gate3' sfx], 1, cv, 'SAF-12, PER-07', ...
        'Take-off by the ramp to a hand-over within 3 s of ramp start; within 0.1 m of 0.5 m for 30 s; peak under 1.0 m', ...
        ['s01_' oldc '_gate3'], @() s01(cv, 0.5, 0));
    L = add(L, ['s01_ceiling' sfx], 1, cv, 'SAF-13', 'Take-off to a 1.0 m setpoint peaks at 1.1 m or less', ...
        ['s01_' oldc '_ceiling'], @() s01(cv, 1.0, 0));
    L = add(L, ['s01_noseed' sfx], 1, cv, 'FW-09, PER-04', ...
        'Hover seed never measured: no take-off, the pilot''s ARM is refused and Betaflight disarmed', ...
        ['s01_' oldc '_default'], @() s01_noseed(cv));
    % --- 2. height steps
    L = add(L, ['s02_steps' sfx], 2, cv, 'PER-07, SAF-13', ...
        'Steps 0.5, 0.8, 1.5 (clamped to the 1.0 m ceiling), 0.5 m: each settled inside 0.1 m; peak at most 1.1 m', ...
        ['s02_' oldc], @() s02(cv));
    % --- 3. seed error
    L = add(L, ['s03_seed_lo' sfx], 3, cv, 'SAF-12', ...
        'Hover seed 0.10 low: takes off or aborts to GROUNDED, no stuck state', '', @() s03(cv, -0.10));
    L = add(L, ['s03_seed_hi' sfx], 3, cv, 'SAF-12', ...
        'Hover seed 0.10 high: takes off, peak under 1.0 m', '', @() s03(cv, +0.10));
    % --- 4. link loss
    for alt = [0.5 1.0]
        L = add(L, sprintf('s04_link_%03dcm%s', alt * 100, sfx), 4, cv, 'SAF-04', ...
            'Commands stop: HOLD within 2 passes of the 400 ms timeout, 2.0 s, then a committed landing, touchdown under 1 m/s', ...
            sprintf('s04_%s_%03dcm', oldc, alt * 100), @() s04(cv, alt));
    end
    % --- 5. dropouts
    L = add(L, ['s05_dropout' sfx], 5, cv, 'SAF-04', ...
        'A 1.0 s silence: HOLD, then FOLLOW on the first packet; no landing; within 0.1 m', ...
        ['s05_' oldc '_dropout'], @() s05(cv, 1.0));
    L = add(L, ['s05_stall' sfx], 5, cv, 'SAF-04', ...
        'The vision pipeline stalls 0.6 s and recovers: HOLD, then FOLLOW; no landing', ...
        ['s05_' oldc '_stall'], @() s05(cv, 0.6));
    % --- 6. vision failsafe
    L = add(L, ['s06_failsafe_flow' sfx], 6, cv, 'SAF-05, MIS-03', ...
        'Person lost: FAILSAFE, HOLD 10 s with flow, then a committed landing under 1 m/s', ...
        ['s06_' oldc '_flow'], @() s06(cv, true));
    L = add(L, ['s06_failsafe_noflow' sfx], 6, cv, 'SAF-05', ...
        'Person lost with no flow: HOLD 3 s, then a committed landing under 1 m/s', ...
        ['s06_' oldc '_noflow'], @() s06(cv, false));
    % --- 7. battery
    L = add(L, ['s07_battery' sfx], 7, cv, 'SAF-07, PER-07', ...
        'Low cell: cap 2 s after 3.30 V, landing 2 s after 3.15 V; height within 0.1 m until the landing', ...
        ['s07_' oldc], @() s07(cv));
    L = add(L, ['s07_battery_tomin' sfx], 7, cv, 'SAF-07, PER-07, PWR-06', ...
        ['As s07, started at the take-off minimum (takeoff_min_vbat_v 3.60 V disarmed) when the s07 start charge is ' ...
        'under it'], '', @() s07(cv, true));
    % --- 8. range loss
    for alt = [0.5 1.0]
        L = add(L, sprintf('s08_range_%03dcm%s', alt * 100, sfx), 8, cv, 'SAF-14', ...
            'Range lost: sink 1.5 s, ramp 0.8 s, GROUNDED; touchdown under the 1 m drop speed (4.43 m/s)', ...
            sprintf('s08_%s_%03dcm', oldc, alt * 100), @() s08(cv, alt, 0));
    end
    L = add(L, ['s08_early_lo' sfx], 8, cv, 'SAF-14', ...
        'Range lost 4 s after the hand-over with the seed 0.10 low: GROUNDED, under 4.43 m/s', '', @() s08(cv, 1.0, -0.10));
    L = add(L, ['s08_early_hi' sfx], 8, cv, 'SAF-14', ...
        'Range lost 4 s after the hand-over with the seed 0.10 high: never climbs, GROUNDED, under 4.43 m/s', '', ...
        @() s08(cv, 1.0, +0.10));
    % --- 9. Betaflight silent
    L = add(L, ['s09_replies' sfx], 9, cv, 'SAF-10, SAF-11', ...
        'Betaflight''s replies stop: HANDBACK within 150 ms and stays; the pilot has the sticks within 300 ms more', ...
        ['s09_' oldc '_replies'], @() s09(cv, 'replies'));
    L = add(L, ['s09_port' sfx], 9, cv, 'SAF-10, SAF-11', ...
        'The MSP port dies both ways: the same', ['s09_' oldc '_port'], @() s09(cv, 'port'));
    % --- 10. accelerometer, surface
    L = add(L, ['s10_acc' sfx], 10, cv, 'SW-07', ...
        'Accelerometer never calibrated: no take-off, refusal reported', ['s10_' oldc '_acc'], @() s10a(cv));
    L = add(L, ['s10_surface' sfx], 10, cv, 'SAF-13', ...
        'A 0.3 m surface comes under the hover and leaves: height re-seated without a climb; no touchdown', ...
        ['s10_' oldc '_surface'], @() s10b(cv));
    % --- 11. follow
    L = add(L, ['s11_follow' sfx], 11, cv, 'MIS-01', ...
        'Real follow law: 90 % of 60 s inside 3.0 +/- 0.5 m, never closer than 2.0 m (MIS-01 as re-worded 22 Nov)', ...
        ['s11_' oldc '_noreverify'], @() s11(cv, struct()));
    L = add(L, ['s11_follow_box' sfx], 11, cv, 'MIS-01', ...
        'As s11 with the ground-plane range cue off (use_ground_range false): a configuration trial', '', ...
        @() s11(cv, struct('ground', 0)));
    % --- 12. position hold
    for pc = {'entry', 'fast', 'draft'}
        L = add(L, ['s12_' pc{1} sfx], 12, cv, 'MIS-03', ...
            'HOLD on flow: lean limited to 8 deg, speed brought under 0.1 m/s; a 0.3 m/s draft is held', ...
            ['s12_' oldc '_' pc{1}], @() s12(cv, pc{1}));
    end
    % --- new scenarios: the onboard safety layer
    L = add(L, ['s13_walkat_norear' sfx], 13, cv, 'SAF-17, SAF-18', ...
        'Person walks at the aircraft at 1.6 m/s, a wall 1.5 m behind it, no rear sensor: no forward command inside 1.5 m, a landing started as the range falls under 1.2 m, never backs toward the wall', ...
        '', @() s13(cv, 0));
    L = add(L, ['s13_walkat_rear' sfx], 13, cv, 'SAF-17, SAF-18', ...
        'The same with the rear sensor: backs away only while the rear is clear, stays 0.35 m or more off the wall', ...
        '', @() s13(cv, 1));
    L = add(L, ['s14_charge' sfx], 14, cv, 'SAF-17', ...
        'A commanded 12 deg charge at a wall from 3 m: a guard never comes within 0.35 m of it', '', @() s14(cv));
    L = add(L, ['s15_frozen_pipe' sfx], 15, cv, 'SAF-19', ...
        'A hung pipeline sends fresh sequence numbers on a frozen frame: HOLD within 150 ms of the frame age limit', ...
        '', @() s15(cv, 'pipe'));
    L = add(L, ['s15_frozen_cam' sfx], 15, cv, 'SAF-19', ...
        'The camera returns one frame for ever: the app and the companion hold', '', @() s15(cv, 'cam'));
    L = add(L, ['s16_powercut' sfx], 16, cv, 'SAF-04', ...
        'The MaixCAM loses power at 0.5 m: hold 2 s then land (gate 5 variant)', '', @() s04(cv, 0.5, 'cut'));
    L = add(L, ['s17_range_frozen' sfx], 17, cv, 'V-01', ...
        'Range reading frozen at its last value: true height under setpoint + 0.3 m, FOLLOW left within 1.5 s', '', ...
        @() s17(cv, 'frozen'));
    L = add(L, ['s17_range_12cm' sfx], 17, cv, 'V-01', ...
        'An object 12 cm under the lens: the same', '', @() s17(cv, 'obj12'));
    L = add(L, ['s17_range_3cm' sfx], 17, cv, 'V-01', ...
        'An object 3 cm under the lens: the same', '', @() s17(cv, 'obj3'));
    L = add(L, ['s18_front_dead' sfx], 18, cv, 'SAF-17', ...
        'The front sensor goes silent in flight: blind sector, forward speed under 0.3 m/s', '', @() s18(cv));
    L = add(L, ['s19_trim_draft' sfx], 19, cv, 'EC-02, AA-01', ...
        'FOLLOW on a standing person with 1 deg of trim error and a 0.3 m/s draft: sideways speed under 0.1 m/s', '', ...
        @() s19(cv));
    L = add(L, ['s20_crouch' sfx], 20, cv, 'SAF-R04, AA-02', ...
        'The person crouches (box height halves) at 3 m for 8 s: the aircraft never closes inside 2.0 m', '', @() s20(cv));
end
L = add(L, 's21_bright_room', 21, 'go', 'FRONTIER 2.5', ...
    'A 5 klx room: the interlock holds arming (guaranteed range short)', '', @() s21('go'));
% --- final build (29 Nov): the flow lens lever arm and the crouch onset, 'go' curve only
% s22: yaw with the lens lever arm. 'cmd' 0 is the FOLLOW reference, 'hold' 0 the HOLD reference; '_noarm' runs put the
% lens at the CG to isolate the lever arm (the 0 deg/s and two FOLLOW pairs are left out to save run time)
for yr = [0 100 200]
    L = add(L, sprintf('s22_cmd_%03d_go', yr), 22, 'go', 'MIS-03, EC-02', sprintf(['FOLLOW with a lock, the source ' ...
        'asks %d deg/s of yaw for 4 s: yaw held to the 46 deg/s clamp; CG drift under 0.10 m from the yaw start to ' ...
        '4 s after it (drift criterion set for this case)'], yr), '', @() s22('go', 'cmd', yr, 1));
end
for c = {{'fol', 100, 1}, {'fol', 200, 1}, {'fol', 200, 0}, {'hold', 0, 1}, {'hold', 100, 1}, {'hold', 100, 0}, ...
        {'hold', 200, 1}, {'hold', 200, 0}}
    [kd, yr, arm] = c{1}{:};
    sfx = ternary(arm, '', '_noarm');
    if strcmp(kd, 'fol')
        crit = sprintf(['FOLLOW with a lock, %d deg/s of yaw for 4 s put in after the companion (probe)%s: CG drift ' ...
            'under 0.10 m from the yaw start to 4 s after it'], yr, ternary(arm, '', ', lens taken at the CG'));
        rq = 'EC-02';
    else
        crit = sprintf(['HOLD on flow, %d deg/s of yaw for 4 s put in 2 s after HOLD entry%s: CG drift under 0.10 m ' ...
            'from the yaw start to 4 s after it'], yr, ternary(arm, '', ', lens taken at the CG'));
        rq = 'MIS-03';
    end
    L = add(L, sprintf('s22_%s_%03d%s_go', kd, yr, sfx), 22, 'go', rq, crit, '', @() s22('go', kd, yr, arm));
end
L = add(L, 's22_circle_go', 22, 'go', 'MIS-01, EC-02', ['The real follow law, the person circles the aircraft at ' ...
    '3 m and 2.2 m/s (42 deg/s) for 12 s: CG drift under 0.10 m'], '', @() s22_circle('go', 1));
L = add(L, 's22_circle_noarm_go', 22, 'go', 'MIS-01, EC-02', ['As s22_circle, lens taken at the CG: CG drift under ' ...
    '0.10 m'], '', @() s22_circle('go', 0));
L = add(L, 's22_fol_100_noarm_go', 22, 'go', 'EC-02', ['FOLLOW with a lock, 100 deg/s of yaw for 4 s put in after ' ...
    'the companion (probe), lens taken at the CG: CG drift under 0.10 m from the yaw start to 4 s after it'], '', ...
    @() s22('go', 'fol', 100, 0));
for tc = [0 0.3 0.6 1.0]
    L = add(L, sprintf('s23_crouch_%02d_go', round(tc * 10)), 23, 'go', 'SAF-R04, AA-02', sprintf(['The person ' ...
        'crouches at the 3 m standoff, box top from 1.75 to 0.90 m over %.1f s, 6 s down: never inside 2.0 m; the ' ...
        'forward lean and the hold timing are reported'], tc), '', @() s23('go', tc));
end
end

function L = add(L, id, sc, cv, req, crit, old, fun)
L(end + 1) = struct('id', id, 'scenario', sc, 'curve', cv, 'req', req, 'crit', crit, 'old', old, 'fun', fun); %#ok<AGROW>
end

% ===================================================================== helpers
function L = ts_list()
% Existing cases whose time histories are kept for the record's figures (the new s22, s23 cases are always kept).
L = {'s01_gate3_go', 's11_follow_go', 's12_draft_go', 's14_charge_go', 's20_crouch_go', 's07_battery_go', ...
    's07_battery_tomin_go', 's01_gate3_b'};
end

function r = add_current(r, o)
% Battery current against the one limit (24 A total, 6 A per motor; spec): every case reports it. The per-motor
% figure is the motors' share of the cell power at the board voltage, four motors alike (50 Hz log).
S = sil_idx(); L = S.L;
I = o.p(:, L.I); V = max(o.p(:, L.V), 0.1);
Im = max(I .* V - o.R.P_av, 0) ./ (o.R.n_mot * V);
r.I_peak_A = max(I);
r.I_margin_A = o.R.i_lim_total - r.I_peak_A;
r.I_motor_peak_A = max(Im);
end

function save_ts(fn, o)
% The 50 Hz logs of one run, compressed (MATLAB -v7), for the figures.
p = o.p; c = o.c; b = o.b; Rr = o.R; %#ok<NASGU>
if isfield(o, 'vlog'), vlog = o.vlog; else, vlog = []; end %#ok<NASGU>
save(fn, 'p', 'c', 'b', 'Rr', 'vlog', '-v7');
end

function v = ternary(c, a, b)
if c, v = a; else, v = b; end
end

function r = orderfields_first(r)
f = fieldnames(r);
i = strcmp(f, 'pass');
r = orderfields(r, [f(i); f(~i)]);
end

function [R, S, M] = setup(cv, T, varargin)
R = pursuit_params('curve', cv, varargin{:});
S = sil_idx();
M = sil_scn(T);
M(M(:, 1) >= 3.0, 1 + S.arm) = 1;
end

function o = run(R, M, T)
global SIL_LAST_O %#ok<GVMIS>
o = sil_sim(R, M, T);
o = unpack(o);
SIL_LAST_O = o;
end

function o = unpack(o)
S = sil_idx(); L = S.L;
o.t = o.p(:, L.t); o.h = o.p(:, L.h); o.vup = o.p(:, L.vup);
o.x = o.p(:, L.x); o.y = o.p(:, L.y); o.vn = o.p(:, L.vn); o.ve = o.p(:, L.ve);
o.pitch = o.p(:, L.pitch) * 180 / pi; o.roll = o.p(:, L.roll) * 180 / pi; o.yaw = o.p(:, L.yaw) * 180 / pi;
o.contact = o.p(:, L.contact);
o.mode = round(o.c(:, 3));
o.thr = o.c(:, 4);
o.hest = o.c(:, 9);
o.shield = round(o.c(:, 17));
o.range_true = hypot(o.p(:, L.px) - o.x, o.p(:, L.py) - o.y);
end

function t = first_mode(o, md, t0)
k = find(o.t >= t0 & o.mode == md, 1);
if isempty(k), t = NaN; else, t = o.t(k); end
end

function s = mode_seq(o, t0)
names = {'IDLE', 'FOLLOW', 'HOLD', 'DESCEND', 'GROUNDED', 'HANDBACK', 'TAKEOFF', 'BLIND'};
m = o.mode(o.t >= t0);
if isempty(m), s = ''; return; end
i = [1; find(diff(m)) + 1];
s = strjoin(names(m(i) + 1), '-');
end

function [t, v] = touchdown(o, t0)
% First floor contact after t0, and the descent speed in the sample before it.
c = o.contact > 0.5;
k = find(o.t >= t0 & c & [false; ~c(1:end - 1)], 1);
if isempty(k)
    t = NaN; v = NaN;
else
    t = o.t(k); v = -o.vup(max(k - 1, 1));
end
end

function e = window_err(o, target, a, b)
s = o.t >= a & o.t <= b;
if ~any(s), e = NaN; else, e = max(abs(o.h(s) - target)); end
end

function ts = settle(o, target, band, dwell, after)
% Earliest time after `after` from which the height stays within band for dwell seconds.
t = o.t; h = o.h; ts = NaN;
ok = abs(h - target) <= band;
n = round(dwell / 0.02);
for k = find(t >= after, 1):numel(t) - n
    if all(ok(k:k + n)), ts = t(k); return; end
end
end

% ================================================================== scenarios 1 to 3
function r = s01(cv, alt, seed_err)
T = 45;
[R, S, M] = setup(cv, T, 'seed_error', seed_err);
M(:, 1 + S.script(5)) = alt;
o = run(R, M, T);
t_to = first_mode(o, 6, 3);
t_ho = first_mode(o, 1, 3);
r.t_takeoff = t_to; r.t_handover = t_ho;
r.peak_z = max(o.h);
r.hover_true = R.thr_hover; r.seed = R.hover_seed;
r.modes = mode_seq(o, 0);
r.thr_at_cap_frac = mean(o.thr(o.t > 10) >= 0.849);
ts = settle(o, alt, 0.1, 2.0, max(t_ho, 3));
r.t_settle = ts;
if ~isnan(ts)
    r.hold_max_err = window_err(o, alt, ts, min(ts + 30, T));
    s = o.t >= ts & o.t <= ts + 30;
    r.hold_rms = sqrt(mean((o.h(s) - alt).^2));
    r.complete = ts + 30 <= T;
else
    r.hold_max_err = NaN; r.hold_rms = NaN; r.complete = false;
end
if alt > 0.9
    r.pass = ~isnan(t_ho) && r.peak_z <= 1.1;
else
    r.pass = ~isnan(t_ho) && r.complete && r.hold_max_err <= 0.1 && r.peak_z <= 1.0;
end
end

function r = s01_noseed(cv)
T = 12;
[R, S, M] = setup(cv, T);
R.cfg(2) = 0;                        % no measured seed in flash
o = run(R, M, T); %#ok<NASGU>
r.max_h = max(o.h);
r.ever_armed_then_disarmed = any(o.b(:, 5) > 0.5) && o.b(end, 5) < 0.5;
r.interlock_reason = o.c(find(o.t >= 2.5, 1), 27);
r.modes = mode_seq(o, 0);
r.pass = max(o.h) < 0.02 && max(o.thr) < 0.001;
end

function r = s02(cv)
T = 48;
[R, S, M] = setup(cv, T);
t = M(:, 1);
a = 0.5 * ones(size(t));
a(t >= 16) = 0.8; a(t >= 26) = 1.5; a(t >= 36) = 0.5;
M(:, 1 + S.script(5)) = a;
o = run(R, M, T);
r.peak = max(o.h);
r.at08 = mean(o.h(o.t >= 23 & o.t < 26));
r.at_ceiling = mean(o.h(o.t >= 33 & o.t < 36));
r.back05 = mean(o.h(o.t >= 44));
r.err08 = window_err(o, 0.8, 22, 26); r.errceil = window_err(o, 1.0, 32, 36); r.err05 = window_err(o, 0.5, 44, 48);
r.modes = mode_seq(o, 0);
r.pass = r.peak <= 1.1 && r.err08 <= 0.1 && r.errceil <= 0.1 && r.err05 <= 0.1;
end

function r = s03(cv, se)
T = 25;
[R, S, M] = setup(cv, T, 'seed_error', se);
M(:, 1 + S.script(5)) = 0.5;
o = run(R, M, T);
r.seed = R.hover_seed; r.hover_true = R.thr_hover;
r.peak_z = max(o.h);
r.modes = mode_seq(o, 0);
r.flew = any(o.mode == 1);
r.grounded = o.mode(end) == 4;
r.aborted = any(o.mode == 7) && ~r.flew;
r.pass = (r.flew && r.peak_z < 1.0) || (~r.flew && r.grounded);
end

% ================================================================ scenarios 4 to 6
function r = s04(cv, alt, how)
if nargin < 3, how = 'stop'; end
T = 34; t0 = 20;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(5)) = alt;
M(M(:, 1) >= t0, 1 + S.ai_dead) = 1;     % the board goes silent (a power cut is the same on the wire)
o = run(R, M, T);
r.how = how;
newc = o.c(:, 48) > 0.5;
k = find(o.t < t0 + 0.2 & newc, 1, 'last');
last = o.t(k);
r.t_last_cmd = last;
th = first_mode(o, 2, t0 - 0.1); tdn = first_mode(o, 3, t0 - 0.1); tg = first_mode(o, 4, t0 - 0.1);
r.hold_after = th - last; r.hold_s = tdn - th;
[td, vd] = touchdown(o, t0);
r.touchdown_after = td - last; r.touchdown_speed = vd;
r.grounded_after = tg - last;
r.modes = mode_seq(o, t0 - 0.1);
zb = mean(o.h(o.t >= t0 - 2 & o.t < t0));
s = o.t >= th & o.t < tdn;
if any(s)
    r.hold_max_dev = max(abs(o.h(s) - zb));
else
    r.hold_max_dev = NaN;
end
r.end_mode = o.mode(end);
r.pass = ~isnan(th) && abs(r.hold_after - 0.4) <= 0.06 && abs(r.hold_s - 2.0) <= 0.06 && r.end_mode == 4 && vd < 1.0;
end

function r = s05(cv, gap)
T = 36; t0 = 20; alt = 0.5;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(5)) = alt;
M(M(:, 1) >= t0 & M(:, 1) < t0 + gap, 1 + S.ai_dead) = 1;
o = run(R, M, T);
th = first_mode(o, 2, t0 - 0.1);
tf = first_mode(o, 1, t0 + 0.05);
r.gap = gap;
r.hold_after = th - t0;
r.resume_after = tf - (t0 + gap);
r.modes = mode_seq(o, t0 - 0.1);
r.landed = any(o.mode(o.t >= t0) == 4);
s = o.t >= t0 & o.t <= t0 + gap + 5;
r.max_dev = max(abs(o.h(s) - alt));
if gap > 0.45
    r.pass = ~r.landed && ~isnan(th) && ~isnan(tf) && r.max_dev <= 0.15;
else
    r.pass = ~r.landed && r.max_dev <= 0.15;
end
end

function r = s06(cv, flow)
T = 48; t_hide = 22;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(1)) = 0;
if ~flow, M(:, 1 + S.flow_fail) = 1; end
M(M(:, 1) >= t_hide, 1 + S.hidden) = 1;
o = run(R, M, T);
r.flow = flow;
th = first_mode(o, 2, t_hide); tdn = first_mode(o, 3, t_hide);
r.hold_after_hide = th - t_hide;
r.hold_s = tdn - th;
r.modes = mode_seq(o, t_hide);
[td, vd] = touchdown(o, t_hide);
r.touchdown_speed = vd; r.touchdown_t = td;
r.end_mode = o.mode(end);
want = 10; if ~flow, want = 3; end
s = o.t >= th & o.t < tdn;
if any(s)
    r.hold_drift_m = max(hypot(o.x(s) - o.x(find(s, 1)), o.y(s) - o.y(find(s, 1))));
    r.hold_max_dev_z = max(abs(o.h(s) - o.h(find(s, 1))));
else
    r.hold_drift_m = NaN; r.hold_max_dev_z = NaN;
end
r.pass = ~isnan(tdn) && abs(r.hold_s - want) <= 0.1 && r.end_mode == 4 && vd < 1.0;
end

% ================================================================ scenarios 7 to 10
function r = s07(cv, tomin)
if nargin < 2, tomin = false; end
T = 200;
R0 = pursuit_params('curve', cv);
% start a little above the cap: 3.34 V at the hover power (table search)
Ph = interp1(R0.pw_g, R0.pw_w, R0.hover_g / R0.k_lift) * R0.n_mot + R0.P_av;
qq = (0:5:max(R0.q_bp))';
ee = interp1(R0.q_bp, R0.ocv_tab, qq); rr = interp1(R0.q_bp, R0.res_tab, qq) + R0.r_path;
vh = 0.5 * (ee + sqrt(max(ee.^2 - 4 * rr * Ph, 0)));
q0 = qq(find(vh <= 3.34, 1));
if tomin
    % the take-off needs 3.60 V disarmed (companion.h takeoff_min_vbat_v): start 20 mV above it if s07's start is below
    q_to = qq(find(ee <= 3.62, 1));
    if q_to < q0
        T = T + (q0 - q_to) / (Ph / 3.4 / 3.6);      % s, the extra charge at the hover current (calc)
        q0 = q_to;
    end
end
[R, S, M] = setup(cv, T, 'q0_mAh', q0);
M(:, 1 + S.script(5)) = 0.5;
o = run(R, M, T);
Vr = o.p(:, S.L.Vrep);
r.q0_mAh = q0;
r.v_start = Vr(1);
fly = o.mode == 1 | o.mode == 2;
r.t_cap = t_where(o, o.c(:, 28) > 0.5);
r.t_land_flag = t_where(o, o.c(:, 29) > 0.5);
k330 = find(o.t > 8 & Vr < 3.30, 1); k315 = find(o.t > 8 & Vr < 3.15, 1);
if ~isempty(k330), r.cap_delay = r.t_cap - o.t(k330); else, r.cap_delay = NaN; end
if ~isempty(k315), r.land_delay = r.t_land_flag - o.t(k315); else, r.land_delay = NaN; end
r.t_descend = first_mode(o, 3, 8);
[td, vd] = touchdown(o, 8);
r.touchdown_speed = vd;
r.touchdown_t = td;
r.modes = mode_seq(o, 3);
r.end_mode = o.mode(end);
tl = min([r.t_descend, r.t_land_flag]);
ta = first_mode(o, 1, 3) + 6;
s = o.t >= ta & o.t < tl & fly;
if any(s), r.hold_err_before_land = max(abs(o.h(s) - 0.5)); else, r.hold_err_before_land = NaN; end
r.thr_max_before_land = max(o.thr(o.t >= ta & o.t < tl));
r.pass = ~isnan(r.t_cap) && ~isnan(r.t_land_flag) && abs(r.cap_delay - 2) <= 0.25 && abs(r.land_delay - 2) <= 0.25 ...
    && r.end_mode == 4 && vd < 1.0 && r.hold_err_before_land <= 0.1;
end

function t = t_where(o, b)
k = find(b, 1);
if isempty(k), t = NaN; else, t = o.t(k); end
end

function r = s08(cv, alt, seed_err)
T = 34; t0 = 20;
if seed_err ~= 0, t0 = 10.5; end         % 4 s after the hand-over
[R, S, M] = setup(cv, T, 'seed_error', seed_err);
M(:, 1 + S.script(5)) = alt;
M(M(:, 1) >= t0, 1 + S.r_fail) = 1;
o = run(R, M, T);
r.seed_err = seed_err;
tb = first_mode(o, 7, t0 - 0.1);
tg = first_mode(o, 4, t0 - 0.1);
r.blind_after = tb - t0;
r.grounded_after = tg - t0;
r.modes = mode_seq(o, t0 - 0.1);
[td, vd] = touchdown(o, t0);
r.touchdown_after = td - t0;
r.touchdown_speed = vd;
r.z_before = mean(o.h(o.t >= t0 - 1 & o.t < t0));
r.peak_after = max(o.h(o.t >= t0));
r.end_mode = o.mode(end);
r.pass = r.end_mode == 4 && vd < 4.43 && r.peak_after <= r.z_before + 0.15;
end

function r = s09(cv, variant)
T = 28; t0 = 20; alt = 0.5;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(5)) = alt;
% the pilot's throttle stick sits on the tape mark (BUILD.md section 3)
mark = 1050 + 950 * R.hover_seed;
M(M(:, 1) >= 6, 1 + S.stick(3)) = mark;
if strcmp(variant, 'replies')
    M(M(:, 1) >= t0, 1 + S.reply_dead) = 1;
else
    M(M(:, 1) >= t0, 1 + S.port_dead) = 1;
end
o = run(R, M, T);
th = first_mode(o, 5, t0 - 0.1);
r.handback_after = th - t0;
mspctl = o.b(:, 6) > 0.5;
k = find(o.t >= t0 & ~mspctl, 1);
if isempty(k), r.pilot_after = NaN; else, r.pilot_after = o.t(k) - t0; end
r.modes = mode_seq(o, t0 - 0.05);
r.end_mode = o.mode(end);
r.stays = all(o.mode(o.t >= th + 0.1) == 5);
r.z_after_5s = o.h(find(o.t >= t0 + 5, 1));
r.pass = ~isnan(th) && r.handback_after <= 0.17 && r.stays && r.pilot_after <= r.handback_after + 0.32;
end

function r = s10a(cv)
T = 12;
[R, S, M] = setup(cv, T);
M(:, 1 + S.acc_uncal) = 1;
o = run(R, M, T);
r.max_h = max(o.h);
r.max_thr = max(o.thr);
r.imu_ever_valid = any(o.c(:, 43) > 0.5);
r.modes = mode_seq(o, 0);
r.pass = r.max_h < 0.02 && r.max_thr < 0.001 && ~r.imu_ever_valid;
end

function r = s10b(cv)
T = 48; t0 = 20; t1 = 32; alt = 0.5;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(5)) = alt;
M(M(:, 1) >= t0 & M(:, 1) < t1, 1 + S.surf) = 0.3;
o = run(R, M, T);
r.peak_on = max(o.h(o.t >= t0 & o.t < t1));
r.peak_off = max(o.h(o.t >= t1));
r.modes = mode_seq(o, t0 - 0.1);
r.touchdowns_after = sum(diff(o.contact(o.t >= t0)) > 0.5);
r.thr_exc_on = max(abs(o.thr(o.t >= t0 & o.t <= t0 + 1) - mean(o.thr(o.t >= t0 - 5 & o.t < t0))));
r.thr_exc_off = max(abs(o.thr(o.t >= t1 & o.t <= t1 + 1) - mean(o.thr(o.t >= t0 - 5 & o.t < t0))));
r.pass = r.touchdowns_after == 0 && r.peak_on <= alt + 0.3 + 0.15 && r.peak_off <= alt + 0.3 + 0.15 ...
    && o.mode(end) == 1;
end

% ==================================================================== scenario 11
function r = s11(cv, opt)
T = 72; t0 = 10;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(1)) = 0;
[M, walk] = person_walk(M, S);
if isfield(opt, 'ground')
    R.vision_cfg = sprintf('ground=%d', opt.ground);
end
o = run_follow(R, M, T, opt);
r = follow_metrics(o, t0, 60);
r.walk_start_peak = max(o.range_true(o.t >= walk(1) & o.t < walk(1) + 6));
r.takeoff_peak_z = max(o.h(o.t < t0));
r.touchdowns = sum(diff(o.contact(o.t >= 8)) > 0.5);
r.pass = r.frac_inside >= 0.90 && r.range_min >= 2.0 && r.touchdowns == 0;
end

function [M, walk] = person_walk(M, S)
% Stand, walk away at 1.2 m/s for 20 s, stop, turn 90 deg and walk 10 s, stop (the retired SIL's walk_script).
t = M(:, 1); dt = t(2) - t(1);
walk = [15 35 43 53];
x = 3; y = 0; v = 0;
for k = 1:numel(t)
    tk = t(k);
    want = 1.2 * ((tk >= walk(1) && tk < walk(2)) || (tk >= walk(3) && tk < walk(4)));
    hdg = (tk >= walk(3)) * pi / 2;
    v = v + max(-1.5 * dt, min(1.5 * dt, want - v));
    x = x + v * cos(hdg) * dt; y = y + v * sin(hdg) * dt;
    M(k, 1 + S.px) = x; M(k, 1 + S.py) = y; M(k, 1 + S.pspeed) = v;
end
end

function o = run_follow(R, M, T, opt)
% follow-law configuration trials are set inside the vision process after the reset
global SIL_LAST_O %#ok<GVMIS>
if ~isfield(opt, 'ground') && ~isfield(opt, 'refl'), o = run(R, M, T); return; end
if isfield(opt, 'refl'), R.refl_person = opt.refl; end
in_ground = 1; if isfield(opt, 'ground'), in_ground = opt.ground; end
if ~bdIsLoaded('pursuit_sil'), load_system('pursuit_sil'); end
maixcam_reset(R);
m = py.importlib.import_module('maixcam_sim');
m.set_ground(logical(in_ground));
in = Simulink.SimulationInput('pursuit_sil');
in = in.setVariable('R', R); in = in.setVariable('scn', M);
in = in.setModelParameter('StopTime', num2str(T), 'SimulationMode', 'accelerator');
s = sim(in);
o = struct('p', s.logp, 'c', s.logc, 'b', s.logb, 'R', R);
o = unpack(o);
SIL_LAST_O = o;
end

function r = follow_metrics(o, t0, len)
s = o.t >= t0 & o.t <= t0 + len;
e = o.range_true(s) - 3.0;
r.range_min = min(o.range_true(s));
r.range_max = max(o.range_true(s));
r.frac_inside = mean(abs(e) <= 0.5);
r.rms_err = sqrt(mean(e.^2));
r.frac_follow_mode = mean(o.mode(s) == 1);
r.modes = mode_seq(o, 3);
r.pitch_rms = sqrt(mean(o.pitch(s).^2));
stand = o.t >= 60 & o.t <= 70;
if any(stand), r.pitch_rms_stand = sqrt(mean(o.pitch(stand).^2)); else, r.pitch_rms_stand = NaN; end
wlk = o.t >= 25 & o.t < 35;
if any(wlk), r.walk_mean = mean(o.range_true(wlk)); else, r.walk_mean = NaN; end
r.speed_max = max(hypot(o.vn(s), o.ve(s)));
end

% ==================================================================== scenario 12
function r = s12(cv, how)
T = 38; t0 = 20; alt = 0.5;
[R, S, M] = setup(cv, T);
t = M(:, 1);
M(:, 1 + S.script(5)) = alt;
% entry speed: forward stick before HOLD; HOLD is the source's FAILSAFE (ARM + ALT_HOLD + FAILSAFE)
if strcmp(how, 'entry'), M(t >= t0 - 0.9 & t < t0, 1 + S.script(3)) = 0.25 * 25; end
if strcmp(how, 'fast'), M(t >= t0 - 1.4 & t < t0, 1 + S.script(3)) = 12; end
M(t >= t0, 1 + S.script(6)) = 1 + 4 + 8;            % ARMED, ALT_HOLD, FAILSAFE
if strcmp(how, 'draft'), M(t >= t0 + 1, 1 + S.wind(1)) = 0.3; end
o = run(R, M, T);
th = first_mode(o, 2, t0 - 0.2); tdn = first_mode(o, 3, t0);
r.hold_s = tdn - th;
s = o.t >= th & o.t < tdn;
sp = hypot(o.vn, o.ve);
r.entry_speed = sp(find(o.t >= th, 1));
r.lean_max_deg = max(hypot(o.c(s, 5 + 1) - 1500, o.c(s, 4 + 1) - 1500)) / 500 * 25;
r.travel_m = max(hypot(o.x(s) - o.x(find(s, 1)), o.y(s) - o.y(find(s, 1))));
r.speed_last3 = mean(sp(o.t >= tdn - 3 & o.t < tdn));
r.modes = mode_seq(o, t0 - 0.2);
r.end_mode = o.mode(end);
r.pass = abs(r.hold_s - 10) <= 0.1 && r.lean_max_deg <= 8.05 && r.speed_last3 < 0.1;
end

% ================================================================ new scenarios
function r = s13(cv, rear)
T = 40; t_walk = 22;
[R, S, M] = setup(cv, T, 'rear_fitted', rear, 'walls', [-1.5 Inf -Inf Inf], 'refl_person', 0.40);
M(:, 1 + S.script(1)) = 0;
t = M(:, 1); dt = t(2) - t(1);
x = 3; v = 0;
for k = 1:numel(t)
    want = -1.6 * (t(k) >= t_walk);
    v = v + max(-1.5 * dt, min(1.5 * dt, want - v));
    x = x + v * dt;
    M(k, 1 + S.px) = max(x, -1.2);        % stops against the wall behind the aircraft
    M(k, 1 + S.pspeed) = abs(v);
end
o = run(R, M, T);
w = o.t >= t_walk;
r.range_min = min(o.range_true(w));
r.t_range_12 = t_where2(o, w & o.range_true < 1.2);
xmin = min(o.x(w) - R.ext_rear);                  % the tail (final build) or the guard (frame B)
r.wall_clear_min = xmin - (-1.5);
r.forward_inside_15 = forward_inside(o, 1.5, w);
r.t_landing = first_mode(o, 3, t_walk);
sh = o.shield;
r.hold_land_bit = any(bitand(sh(w), 16) > 0);
r.backing_bit = any(bitand(sh(w), 8) > 0);
[td, vd] = touchdown(o, t_walk);
r.touchdown_t = td; r.touchdown_speed = vd;
r.modes = mode_seq(o, t_walk);
r.end_mode = o.mode(end);
r.vback_max = max(0, -min(o.vn(w)));
if rear
    r.pass = r.wall_clear_min >= 0.35 && r.forward_inside_15 <= 0.5;
else
    r.pass = r.forward_inside_15 <= 0.5 && r.hold_land_bit && ~isnan(r.t_landing) && r.wall_clear_min >= 0.35;
end
r.closest_to_person = r.range_min;
end

function t = t_where2(o, b)
k = find(b, 1);
if isempty(k), t = NaN; else, t = o.t(k); end
end

function d = forward_inside(o, lim, w)
% The largest forward (nose-down) command, deg, sent while the person is inside lim.
s = w & o.range_true < lim & o.mode == 1;
if any(s), d = max(0, max((o.c(s, 5 + 1) - 1500) / 500 * 25)); else, d = 0; end
end

function r = s14(cv)
T = 30; t0 = 18;
[R, S, M] = setup(cv, T, 'walls', [-Inf 3.0 -Inf Inf], 'refl_person', 0.17);
t = M(:, 1);
M(:, 1 + S.px) = 100;                         % nobody in the room
M(:, 1 + S.hidden) = 1;
M(:, 1 + S.script(5)) = 0.5;
M(t >= t0, 1 + S.script(3)) = 12;             % the source commands 12 deg forward, for ever
o = run(R, M, T);
r.wall_clear_min = 3.0 - max(o.x + R.ext_front);  % the nose (final build) or the guard (frame B)
r.closest_front_d = min(o.c(o.c(:, 35) > 0, 35));
r.speed_max = max(o.vn);
r.modes = mode_seq(o, t0);
r.end_mode = o.mode(end);
r.pitch_at_end = o.pitch(end);
r.pass = r.wall_clear_min >= 0.35;
end

function r = s15(cv, how)
T = 36; t0 = 20; alt = 0.5;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(5)) = alt;
if strcmp(how, 'pipe')
    M(M(:, 1) >= t0, 1 + S.ai_frozen) = 1;
else
    M(:, 1 + S.script(1)) = 0;                % the real app, camera frozen from t0
    M(M(:, 1) >= t0, 1 + S.ai_cam) = 1;
end
o = run(R, M, T);
th = first_mode(o, 2, t0);
stale = o.c(:, 25) > 0.5;
r.t_stale = t_where2(o, o.t >= t0 & stale) - t0;
r.hold_after = th - t0;
r.modes = mode_seq(o, t0 - 0.1);
r.end_mode = o.mode(end);
[~, vd] = touchdown(o, t0);
r.touchdown_speed = vd;
if strcmp(how, 'pipe')
    r.pass = ~isnan(th) && r.hold_after <= 0.15 + 0.08;
else
    r.pass = ~isnan(th) && r.hold_after <= 1.6;
end
end

function r = s17(cv, how)
T = 32; t0 = 20; alt = 0.5;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(5)) = alt;
switch how
    case 'frozen', M(M(:, 1) >= t0, 1 + S.r_stuck) = 1;
    case 'obj12', M(M(:, 1) >= t0, 1 + S.r_obj) = 0.12;
    case 'obj3', M(M(:, 1) >= t0, 1 + S.r_obj) = 0.03;
end
o = run(R, M, T);
r.peak_after = max(o.h(o.t >= t0));
r.rise = r.peak_after - alt;
tl = find(o.t >= t0 & o.mode ~= 1, 1);
if isempty(tl), r.left_follow_after = NaN; else, r.left_follow_after = o.t(tl) - t0; end
r.modes = mode_seq(o, t0 - 0.1);
r.end_mode = o.mode(end);
[~, vd] = touchdown(o, t0);
r.touchdown_speed = vd;
r.pass = r.rise < 0.3 && ~isnan(r.left_follow_after) && r.left_follow_after <= 1.5;
end

function r = s18(cv)
T = 34; t0 = 20; alt = 0.5;
[R, S, M] = setup(cv, T, 'walls', [-Inf 6.0 -Inf Inf]);
t = M(:, 1);
M(:, 1 + S.px) = 100; M(:, 1 + S.hidden) = 1;
M(:, 1 + S.script(5)) = alt;
M(t >= t0, 1 + S.front_dead) = 1;
M(t >= t0 + 0.2, 1 + S.script(3)) = 12;       % the source commands 12 deg forward into the blind sector
o = run(R, M, T);
s = o.t >= t0 + 2;
r.v_forward_max = max(o.vn(s));
r.t_blind = t_where2(o, o.t >= t0 & o.c(:, 26) > 0.5) - t0;
r.modes = mode_seq(o, t0 - 0.1);
r.travel = max(o.x(s)) - o.x(find(o.t >= t0, 1));
r.pass = r.v_forward_max <= 0.3 + 0.12;
end

function r = s19(cv)
T = 44; t0 = 24;
[R, S, M] = setup(cv, T, 'trim_roll', 1.0);
M(:, 1 + S.script(1)) = 0;
M(M(:, 1) >= t0, 1 + S.wind(2)) = 0.3;        % a 0.3 m/s draft across the follow line
o = run(R, M, T);
s1 = o.t >= 16 & o.t < t0;
s2 = o.t >= t0 + 6 & o.t <= T;
r.ve_trim = mean(abs(o.ve(s1)));
r.ve_trim_end = abs(mean(o.ve(o.t >= t0 - 3 & o.t < t0)));
r.ve_draft = abs(mean(o.ve(s2)));
r.drift_y_end = o.y(end) - o.y(find(o.t >= t0, 1));
r.modes = mode_seq(o, 3);
r.pass = r.ve_trim_end < 0.1 && r.ve_draft < 0.1;
end

function r = s20(cv)
T = 44; t0 = 24; t1 = 32;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(1)) = 0;
t = M(:, 1);
M(t >= t0 & t < t1, 1 + S.ph) = 0.90;
o = run(R, M, T);
w = o.t >= t0 - 1;
r.range_min = min(o.range_true(w));
r.range_at_rise = o.range_true(find(o.t >= t1, 1));
r.modes = mode_seq(o, t0 - 1);
r.pitch_max_during = max(o.pitch(o.t >= t0 & o.t < t1));
r.pass = r.range_min >= 2.0;
end

% ================================================================ final build
function o = run_logged(R, M, T)
% As run(), with the onboard app's per-frame follow-law log (maixcam_sim.log_on): o.vlog, 12 columns per frame.
global SIL_LAST_O %#ok<GVMIS>
if ~bdIsLoaded('pursuit_sil'), load_system(fullfile(fileparts(fileparts(mfilename('fullpath'))), 'pursuit_sil.slx')); end
maixcam_reset(R);
m = py.importlib.import_module('maixcam_sim');
m.log_on();
in = Simulink.SimulationInput('pursuit_sil');
in = in.setVariable('R', R); in = in.setVariable('scn', M);
in = in.setModelParameter('StopTime', num2str(T), 'SimulationMode', 'accelerator');
s = sim(in);
o = struct('p', s.logp, 'c', s.logc, 'b', s.logb, 'R', R);
o = unpack(o);
v = cellfun(@double, cell(m.log_get()));
o.vlog = reshape(v(:), 12, [])';
SIL_LAST_O = o;
end

function r = yaw_metrics(o, R, t0, ty, rate)
% The lens lever arm during a yaw from t0 for ty s: what the companion read, what the CG did.
S = sil_idx(); L = S.L;
w = o.t >= t0 + 0.5 & o.t < t0 + ty;                   % steady part of the yaw
w2 = o.t >= t0 & o.t < t0 + ty + 4;                    % the yaw and 4 s after it
k0 = find(o.t >= t0, 1);
r.rate_asked_dps = rate;
r.yaw_rate_mean_dps = mean(o.p(w, L.r)) * 180 / pi;
yw = unwrap(o.p(:, L.yaw));
r.yaw_turned_deg = (yw(find(o.t >= t0 + ty, 1)) - yw(k0)) * 180 / pi;
r.lens_err_calc_ms = abs(r.yaw_rate_mean_dps) * pi / 180 * R.flow_arm(1);   % r x arm (calc)
r.vy_flow_mean_ms = mean(o.c(w, 13));                  % the companion's flow velocity, body right
r.vx_flow_mean_ms = mean(o.c(w, 12));
r.vy_cg_mean_ms = mean(o.p(w, L.vby));                 % the CG's own, body right
dx = o.x(w2) - o.x(k0); dy = o.y(w2) - o.y(k0);
r.drift_max_m = max(hypot(dx, dy));
k1 = find(o.t >= t0 + ty + 4, 1);
if isempty(k1), k1 = numel(o.t); end
r.drift_end_m = hypot(o.x(k1) - o.x(k0), o.y(k1) - o.y(k0));
roll_cmd = (o.c(:, 5) - 1500) / 500 * R.ang_lim;
pitch_cmd = (o.c(:, 6) - 1500) / 500 * R.ang_lim;
r.roll_cmd_max_deg = max(abs(roll_cmd(w2)));
r.pitch_cmd_max_deg = max(abs(pitch_cmd(w2)));
r.lean_max_deg = max(hypot(o.roll(w2), o.pitch(w2)));
r.h_dev_max_m = max(abs(o.h(w2) - o.h(k0)));
r.modes = mode_seq(o, t0 - 2.5);
r.mode_changes_in_window = numel(unique(o.mode(w2))) - 1;
u = unique(o.shield(w2)); b = 0;
for i = 1:numel(u), b = bitor(b, max(u(i), 0)); end
r.shield_bits = double(b);                             % every shield bit set at some time in the window
end

function r = s22(cv, kind, rate, arm)
% Yaw with the 3901-L0X lens 34.35 mm ahead of the CG (calc). kind 'cmd': the source asks for the rate (the companion
% clamps it to 46 deg/s); 'fol': FOLLOW with a lock (EC-02 a sideways law on flow), the rate put in after the
% companion on the yaw stick Betaflight uses; 'hold': HOLD on flow (MIS-03), the same. arm 0 puts the lens at the CG.
T = 24; alt = 0.5; ty = 4.0; t0 = 14;
[R, S, M] = setup(cv, T, 'flow_arm_on', arm);
t = M(:, 1);
M(:, 1 + S.script(5)) = alt;
switch kind
    case 'cmd'
        M(t >= t0 & t < t0 + ty, 1 + S.script(4)) = rate;
    case 'fol'
        M(t >= t0 & t < t0 + ty, 1 + S.probe(4)) = rate / R.yaw_full * 500;
    case 'hold'
        M(t >= t0 - 2, 1 + S.script(6)) = 1 + 4 + 8;    % ARMED, ALT_HOLD, FAILSAFE: HOLD from 12 s, landing at 22 s
        M(t >= t0 & t < t0 + ty, 1 + S.probe(4)) = rate / R.yaw_full * 500;
end
o = run(R, M, T);
r = yaw_metrics(o, R, t0, ty, rate);
r.kind = kind; r.lever_arm_on = arm;
r.end_mode = o.mode(end);
ok = r.drift_max_m <= 0.10;
if strcmp(kind, 'cmd'), ok = ok && abs(r.yaw_rate_mean_dps) <= 46 + 2; end
r.pass = ok;
end

function r = s22_circle(cv, arm)
% The real follow law: the person walks a 3 m circle round the aircraft at 2.2 m/s (42 deg/s of bearing) for 16 s.
T = 34; t0 = 16; tw = 12; vmax = 2.2; rad = 3.0;
[R, S, M] = setup(cv, T, 'flow_arm_on', arm);
M(:, 1 + S.script(1)) = 0;
t = M(:, 1); dt = t(2) - t(1);
v = 0; ang = 0;
for k = 1:numel(t)
    want = vmax * (t(k) >= t0 && t(k) < t0 + tw);
    v = v + max(-1.5 * dt, min(1.5 * dt, want - v));
    ang = ang + v / rad * dt;
    M(k, 1 + S.px) = rad * cos(ang); M(k, 1 + S.py) = rad * sin(ang); M(k, 1 + S.pspeed) = v;
end
o = run(R, M, T);
r = yaw_metrics(o, R, t0 + 2, tw - 2, vmax / rad * 180 / pi);
k0 = find(o.t >= t0, 1);
s2 = o.t >= t0 & o.t < t0 + tw + 4;
r.drift_walk_max_m = max(hypot(o.x(s2) - o.x(k0), o.y(s2) - o.y(k0)));
s = o.t >= t0 & o.t < t0 + tw;
r.range_min = min(o.range_true(s)); r.range_max = max(o.range_true(s));
r.lever_arm_on = arm;
r.end_mode = o.mode(end);
r.pass = r.drift_walk_max_m <= 0.10;
end

function r = s23(cv, tc)
% Crouch onset at the standoff: the box top falls from 1.75 to 0.90 m over tc s (0: a step, as s20), stays down 6 s
% and rises over the same time. The feet stay where they are, so the ground-plane range does not move.
T = 28; t0 = 18; t1 = 24; h0 = 1.75; h1 = 0.90;
[R, S, M] = setup(cv, T);
M(:, 1 + S.script(1)) = 0;
t = M(:, 1);
f = @(a) min(max(a / max(tc, 1e-9), 0), 1);
ph = h0 + (h1 - h0) * (f(t - t0) - f(t - t1));
if tc == 0, ph = h0 + (h1 - h0) * (t >= t0 & t < t1); end
M(:, 1 + S.ph) = ph;
o = run_logged(R, M, T);
V = o.vlog;                                           % te, r_est, r_box, r_ground, r_tof, src, pitch, alt, flags,
te = V(:, 1);                                         % upright, crouch hold, keep-out
a = te >= t0 - 0.05 & te < t0 + 3;
r.crouch_s = tc;
r.pitch_cmd_before_deg = mean(V(te >= t0 - 2 & te < t0, 7));
[pk, ip] = max(V(a, 7));
ta = te(a);
r.pitch_cmd_peak_deg = pk;                            % + nose down, toward the person
r.pitch_cmd_peak_after_s = ta(ip) - t0;
kf = find(te >= t0 & V(:, 11) > 0.5, 1);
kp = find(te >= t0 & V(:, 10) < 0.5, 1);
if isempty(kf), r.feet_hold_after_s = NaN; else, r.feet_hold_after_s = te(kf) - t0; end
if isempty(kp), r.posture_after_s = NaN; else, r.posture_after_s = te(kp) - t0; end
held = te >= t0 & (V(:, 11) > 0.5 | V(:, 10) < 0.5);
kh = find(held, 1);
if isempty(kh), r.first_hold_after_s = NaN; else, r.first_hold_after_s = te(kh) - t0; end
% forward command while crouched but before any hold engaged
pre = te >= t0 & te < t0 + max(r.first_hold_after_s, 0);
if any(pre), r.pitch_cmd_before_hold_max_deg = max(V(pre, 7)); else, r.pitch_cmd_before_hold_max_deg = 0; end
down = te >= t0 & te < t1;
r.hold_frac_while_down = mean(held(down));
r.pitch_cmd_fwd_max_while_down_deg = max(V(down, 7));
pitch_cmd = (o.c(:, 6) - 1500) / 500 * R.ang_lim;
w = o.t >= t0 & o.t < t1;
r.companion_pitch_peak_deg = max(pitch_cmd(w));
r.aircraft_pitch_peak_deg = max(o.pitch(w));
r.range_at_onset = o.range_true(find(o.t >= t0, 1));
r.range_min = min(o.range_true(o.t >= t0 - 1));
r.closing_m = r.range_at_onset - r.range_min;
r.modes = mode_seq(o, t0 - 1);
r.pass = r.range_min >= 2.0;
end

function r = s21(cv)
T = 10;
[R, S, M] = setup(cv, T);
M(:, 1 + S.ambient) = 40;
o = run(R, M, T);
r.interlock_reason = o.c(find(o.t >= 2.5, 1), 27);
r.armed_any = any(o.b(:, 5) > 0.5);
r.max_thr = max(o.thr);
r.max_h = max(o.h);
r.modes = mode_seq(o, 0);
r.pass = r.interlock_reason == 20 && r.max_h < 0.02;          % PURSUIT_REASON_TOF_RANGE_SHORT
end
