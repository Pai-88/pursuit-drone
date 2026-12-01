function M = tb_metrics(P, S, Y)
%TB_METRICS  The study's outputs from one run's logs.
%   Truth is the horizontal distance and bearing from the aircraft to the person's body axis at the exposure.
t = S.t;

% estimation error while the follow law has an estimate of the true target
ok = ~isnan(Y.rhat);
okb = ~isnan(Y.bhat);
er = Y.rhat(ok) - Y.r(ok);
eb = wrapTo180(Y.bhat(okb) - Y.b(okb));
M.r_rms = rms0(er);
M.r_p95 = p95(abs(er));
M.r_bias = mean0(er);
M.b_rms = rms0(eb);
M.b_p95 = p95(abs(eb));
M.r_sse = sum(er .^ 2);  M.r_n = numel(er);     % pooled over runs by tb_summary
M.b_sse = sum(eb .^ 2);  M.b_n = numel(eb);
M.r_hist = histcounts(abs(er), 0:0.01:8);       % 1 cm bins, for the pooled 95th percentile
M.b_hist = histcounts(abs(eb), 0:0.05:60);      % 0.05 deg bins

% the same with the crossings left out (the filter on a clear view)
nox = ~inwin(t, S.t_x1 - 0.5, S.t_x1e + 1) & ~inwin(t, S.t_x2 - 0.5, S.t_x2e + 1);
M.r_rms_clear = rms0(Y.rhat(ok & nox) - Y.r(ok & nox));
M.b_rms_clear = rms0(wrapTo180(Y.bhat(okb & nox) - Y.b(okb & nox)));

% crouch window
cw = ok & inwin(t, S.t_c0, S.t_c1);
M.r_err_crouch = mean0(Y.rhat(cw) - Y.r(cw));

% mission: MIS-01
M.in_band = mean(abs(Y.r - P.fol.standoff) <= 0.5);
M.r_min = min(Y.r);
M.r_max = max(Y.r);
M.r2_min = min(Y.r2);
M.floor_ok = M.r_min >= 2.0;
M.mis01 = M.in_band >= 0.90 && M.r_min >= 2.0;

% crouch: the forward command (+ pitch) from the crouch starting until it ends, and the onset latch
ic = inwin(t, S.t_c0, S.t_c1);
i0c = find(t >= S.t_c0, 1);
M.fwd_pre = Y.pitch(max(i0c - 1, 1));
M.fwd_crouch = max(Y.pitch(ic));
M.fwd_onset = max(Y.pitch(inwin(t, S.t_c0, S.t_c0 + 1.0)));     % the crouch going down, 0.8 s, and just after
M.fwd_crouch_rise = M.fwd_crouch - max(M.fwd_pre, 0);
k = find(Y.onset & t >= S.t_c0 & t <= S.t_c1, 1);
if isempty(k), M.onset_lag = NaN; else, M.onset_lag = t(k) - S.t_c0; end
M.onset_off_crouch = mean(Y.onset(~inwin(t, S.t_c0 - 0.5, S.t_c1 + 2.0)));

% walk start: time for the aircraft to reach half the walker's peak speed on the first leg, after the walker did
i0 = find(t >= S.t_w1, 1);
i1 = find(t >= S.t_w1_end + 3, 1);
vp = S.speed1(i0:i1);
va = Y.v(i0:i1);
tt = t(i0:i1);
vh = 0.5 * max(vp);
ip = find(vp >= vh, 1);
ia = find(va >= vh, 1);
if isempty(ip) || isempty(ia), M.walk_lag = NaN; else, M.walk_lag = tt(ia) - tt(ip); end
w5 = inwin(t, S.t_w1, S.t_w1 + 6);
M.walk_exc = max(Y.r(w5)) - P.fol.standoff;

% crossings: lost lock, or the lock's track following the other person
Y_lost = find(Y.lock == 3, 1);
M.lost = ~isempty(Y_lost);
if M.lost, M.t_lost = t(Y_lost); else, M.t_lost = NaN; end
M.lost_x1 = M.lost && M.t_lost >= S.t_x1 - 1 && M.t_lost <= S.t_x1e + 3;
M.lost_x2 = M.lost && M.t_lost >= S.t_x2 - 1 && M.t_lost <= S.t_x2e + 3;
M.lost_x = M.lost_x1 || M.lost_x2;
wx = inwin(t, S.t_x1 - 1, S.t_x1e + 3) | inwin(t, S.t_x2 - 1, S.t_x2e + 3);
sw = Y.who == 2;                    % the lock's track took the second person's detection
M.swap = runlen(sw) >= 5;
M.swap_x = runlen(sw & wx) >= 5;
M.swap_cmd = runlen(sw & Y.lock == 1) >= 5;     % ... and the lock confirmed it and steered at them

% range source shares and how often the ToF used the wrong surface
M.src_tof = mean(Y.src == 1);
M.src_ground = mean(Y.src == 2);
M.src_box = mean(Y.src == 3);
hasT = ~isnan(Y.tofwho);
M.tof_on_target = mean0(double(Y.tofwho(hasT) == 1));
M.tof_on_room = mean0(double(Y.tofwho(hasT) == 0));
M.tof_on_other = mean0(double(Y.tofwho(hasT) == 2));
good = hasT & ~isnan(Y.rtof);
M.tof_err = mean0(Y.rtof(good) - Y.r(good));
M.resets = Y.resets;
e = P.wall_eps + 1e-9;
M.left_room = any(Y.x <= P.room.x(1) + e | Y.x >= P.room.x(2) - e | Y.y <= P.room.y(1) + e | Y.y >= P.room.y(2) - e);   % a wall strike
end

% ------------------------------------------------------------------------------
function m = inwin(t, a, b)
m = t >= a & t <= b;
end

function v = rms0(x)
if isempty(x), v = NaN; else, v = sqrt(mean(x .^ 2)); end
end

function v = mean0(x)
if isempty(x), v = NaN; else, v = mean(x); end
end

function v = p95(x)
if isempty(x), v = NaN; else, v = prctile(x, 95); end
end

function n = runlen(b)
%RUNLEN  Longest run of true.
n = 0;  c = 0;
for i = 1:numel(b)
    if b(i), c = c + 1;  n = max(n, c); else, c = 0; end
end
end
