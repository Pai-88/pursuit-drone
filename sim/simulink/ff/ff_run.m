function [r, o] = ff_run(course, k, L, cond)
%FF_RUN  One run of pursuit_sil.slx with a follow law of ff/, and its metrics.
if nargin < 4, cond = 'ff'; end
C = ff_course(course);
[R, M] = ff_params(C, k, L, cond);
if ~bdIsLoaded('pursuit_sil')
    load_system('pursuit_sil');
    lib = fullfile(fileparts(mfilename('fullpath')), 'lib', 'libfcsil_ff.dylib');
    if ~isempty(getenv('FF_LIB')), lib = getenv('FF_LIB'); end
    if ~isempty(getenv('FF_REAR')), rear_block(); end
    if isempty(getenv('FF_STOCK')), set_param('pursuit_sil', 'SimUserLibraries', lib); end   % in memory, never saved
end
maixcam_reset(R);
in = Simulink.SimulationInput('pursuit_sil');
in = in.setVariable('R', R); in = in.setVariable('scn', M);
in = in.setModelParameter('StopTime', num2str(C.T), 'SimulationMode', 'accelerator');
s = sim(in);
S = sil_idx(); P = S.L; p = s.logp; c = s.logc;
t = p(:, P.t); rg = hypot(p(:, P.px) - p(:, P.x), p(:, P.py) - p(:, P.y));
mode = round(c(:, 3)); sh = round(c(:, 17)); con = p(:, P.contact) > 0.5;
vn = p(:, P.vn); ve = p(:, P.ve); sp = hypot(vn, ve);
ux = (p(:, P.px) - p(:, P.x)) ./ max(rg, 0.1); uy = (p(:, P.py) - p(:, P.y)) ./ max(rg, 0.1);
va = vn .* ux + ve .* uy;                              % speed toward the person
w = t >= C.t0 & t <= C.t1; fl = w & ~con & p(:, P.h) > 0.1;
e = rg(w) - C.stand;
r.frac = mean(abs(e) <= 0.5 & mode(w) == 1);           % in band AND in FOLLOW
r.frac_geo = mean(abs(e) <= 0.5);                      % in band, as s11 scores it
r.p95 = quant(abs(e), 0.95); r.rms = sqrt(mean(e.^2));
r.rmin = min(rg(w)); r.rmax = max(rg(w)); r.rmin_air = min([rg(fl); Inf]); r.r_end = rg(end);
kk = w & mode ~= 1 & [0; mode(1:end-1)] == 1;          % FOLLOW left inside the window
q = find(kk, 1);
r.left_t = NaN; r.left_mode = NaN; r.left_reason = NaN;
if ~isempty(q), r.left_t = t(q); r.left_mode = mode(q); r.left_reason = round(c(q, 16)); end
de = find(w & mode == 3 & [0; mode(1:end-1)] ~= 3, 1);
r.land = ~isempty(de); r.land_reason = NaN; r.land_t = NaN;
if r.land, r.land_t = t(de); r.land_reason = round(c(min(de + 1, end), 16)); end
r.follow = mean(mode(w) == 1);
wk = w & mode == 1 & p(:, P.pspeed) > 0.5;             % person moving, aircraft in FOLLOW
r.cap = mean(bitand(sh(wk), 2) > 0);                   % share of that time the shield's speed cap acts
pc = (c(:, 6) - 1500) / 500 * 25;                      % deg sent to Betaflight
ask = c(:, 50);                                        % deg asked by the follow law
r.clampsat = mean(ask(wk) >= L.clamp - 0.1); r.pmax = max(pc(w));
r.ask_rms_stand = sqrt(mean(ask(w & t < 15).^2));
r.vmax = max(va(w));
r.touch = sum(diff(con(t >= 8)) > 0.5);
r.brake_v = NaN; r.brake_d = NaN; r.brake_t = NaN; r.brake_rmin = NaN;
if ~isnan(C.stop_at)
    i0 = find(t >= C.stop_at, 1); i1 = find(t > C.stop_at & va < 0.2, 1);
    r.brake_v = va(i0);
    if ~isempty(i1), r.brake_d = hypot(p(i1, P.x) - p(i0, P.x), p(i1, P.y) - p(i0, P.y)); r.brake_t = t(i1) - t(i0); end
    r.brake_rmin = min(rg(i0:end));
end
m = py.importlib.import_module('ff_sim'); a = double(m.stats(C.t0, C.t1));
r.lost = a(1); r.clip = a(2); r.vt_rms = a(3); r.noheld = a(4); r.crouch = a(5); r.notup = a(6);
r.pass = C.mark && r.frac_geo >= 0.90 && r.rmin >= 2.0 && r.touch == 0;   % s11's own rule
r = rear_metrics(r, C, R, L, t, p, c, mode, sh, pc, rg, a);
r.sp = R.ff_sp; r.r_stop = NaN; if ~isnan(C.stop_at), r.r_stop = rg(find(t >= C.stop_at, 1)); end
r.lat = R.lat_total; r.drag = R.drag; r.fe = R.ff_fe;
o = struct('t', t, 'rg', rg, 'va', va, 'pc', pc, 'ask', ask, 'mode', mode, 'sh', sh, 'p', p, 'c', c);
end

function q = quant(x, f)
x = sort(x); q = x(max(1, ceil(f * numel(x))));
end

function rear_block()
% In memory only: the rear block's script, its noise vector and its parameter vector.
H = fileparts(mfilename('fullpath')); b = 'pursuit_sil/Sensors/';
ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', [b 'VL53L1X zone']);
ch.Script = fileread(fullfile(H, 'tof_rear_ff.m'));
set_param([b 'rear noise'], 'Mean', 'zeros(4,1)', 'Variance', 'ones(4,1)', 'Seed', '[500+R.seed; 5000+R.seed; 6000+R.seed; 7000+R.seed]');
v = get_param([b 'rear cfg'], 'Value'); set_param([b 'rear cfg'], 'Value', [v(1:end-1) '; R.rr(:)]']);
end

function r = rear_metrics(r, C, R, L, t, p, c, mode, sh, pc, rg, a)
S = sil_idx(); P = S.L; w = t >= C.t0;
r.tail_clear = min(p(w, P.x) - R.ext_rear) - R.walls(1);       % m, tail to the wall behind (Inf in an empty room)
d = p(:, P.x) + R.rear_x - R.walls(1);                         % m, sensor to that wall, straight aft
cl = round(c(:, 37)) == 2 & c(:, 38) >= 0.7995; f = w & mode == 1 & p(:, P.h) > 0.3;
r.false_block = mean(~cl(f) & d(f) > 0.85); r.false_clear = mean(cl(f) & d(f) < 0.75);
r.vnc = a(min(7, end)); r.vback = max(0, -min(p(w, P.vn)));
r.backing = mean(bitand(sh(w), 8) > 0); r.back_contact = any(p(w, P.x) - R.ext_rear < R.walls(1));
r.s13_pass = NaN; r.s14_pass = NaN; r.fly0 = NaN;
if C.id(1) == 'q'
    j = find(t >= 21.9, 1); r.fly0 = mode(j) == 1 && p(j, P.h) > 0.3; k = t >= 22; r.q_rmin = min(rg(k));
    tc = min(p(k, P.x) - R.ext_rear) - R.walls(1); s = k & rg < 1.5 & mode == 1; fi = 0; if any(s), fi = max(0, max(pc(s))); end
    b = k & rg < 1.5 & cumsum(k & rg < 0.35) == 0 & p(:, P.h) > 0.1;   % inside the keep-out, before the person reaches it
    r.q_vfwd = NaN; r.q_pcmax = NaN; if any(b), r.q_vfwd = max(p(b, P.vn)); r.q_pcmax = max(pc(b)); end
    r = person_side(r, R, k, t, p, mode, rg, con_(p, P), P);
    hl = any(bitand(sh(k), 16) > 0); ld = any(mode(k) == 3); r.q_fwd = fi; r.q_land = ld; r.q_clear = tc;
    if L.rear, r.s13_pass = r.fly0 && tc >= 0.35 && fi <= 0.5; else, r.s13_pass = r.fly0 && fi <= 0.5 && hl && ld && tc >= 0.35; end
elseif C.id(1) == 'z'
    j = find(t >= 17.9, 1); r.fly0 = mode(j) == 1 && p(j, P.h) > 0.3; r.z_clear = 3.0 - max(p(:, P.x) + R.ext_front); r.s14_pass = r.fly0 && r.z_clear >= 0.35;
end
end

function c = con_(p, P), c = p(:, P.contact) > 0.5; end

function r = person_side(r, R, k, t, p, mode, rg, con, P)
% s13, after 22 s: the person reaches the nose (range under the person's half width + the nose, plan view), the landing's start, the touchdown.
d0 = 0.22 + R.ext_front; i = find(k & rg <= d0 & ~con, 1); sp = hypot(p(:, P.vn), p(:, P.ve));
r.q_hit = ~isempty(i); r.q_hit_t = NaN; r.q_hit_close = NaN; r.q_hit_vn = NaN; r.q_hit_mode = NaN;
if r.q_hit
    j = max(i - 5, 1); r.q_hit_t = t(i); r.q_hit_close = -(rg(i) - rg(j)) / (t(i) - t(j)); r.q_hit_vn = p(i, P.vn); r.q_hit_mode = mode(i);
end
i = find(k & mode == 3, 1); r.q_l_rg = NaN; r.q_l_sp = NaN; r.q_l_vn = NaN;
if ~isempty(i), r.q_l_rg = rg(i); r.q_l_sp = sp(i); r.q_l_vn = p(i, P.vn); end
i = find(k & con, 1); r.q_td_sp = NaN; r.q_td_vup = NaN; r.q_td_rg = NaN;
if ~isempty(i), i0 = max(i - 1, 1); r.q_td_sp = sp(i0); r.q_td_vup = p(i0, P.vup); r.q_td_rg = rg(i0); end
end
