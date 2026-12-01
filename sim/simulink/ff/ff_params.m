function [R, M] = ff_params(C, k, L, cond)
%FF_PARAMS  Plant, scenario and law of one run. cond: 'ff' (latency 45 to 150 ms, flow scale error) or 'mc' (draw as is).
d = mc_draw(k); d.t_wind = C.wt; d.clr = 0;
if isnan(C.wn) && k > 0, d.t_wind = 3; end
if isfield(L, 'rear'), C.rear = L.rear; end
ov = {'rear_fitted', double(C.rear)};
s = RandStream('mt19937ar', 'Seed', 91000000 + k); u = rand(s, 1, 4);
fe = 0;
if startsWith(cond, 'ff') && k > 0
    d.lat = 0.045 + 0.105 * u(1); if strcmp(cond, 'ff2'), d.lat = 0.045 + 0.095 * u(1); end; fe = -0.10 + 0.20 * u(2);
end
if C.v > 2 && k > 0, d.drag = d.drag * interp1([2.5 4.0], [0.102 0.0875], C.v) / 0.10; end
if C.id(1) == 'z', d.t_wind = 18; end
if ~isnan(C.refl), ov = [ov {'refl_person', C.refl}]; end
if isfinite(C.wall), ov = [ov {'walls', [C.wall Inf -Inf Inf]}]; end
if C.id(1) == 'z', ov = [ov {'walls', [-Inf 3.0 -Inf Inf]}]; end
R = mc_params('go', d, ov{:});
rm = 0; if isfield(L, 'rmode'), rm = L.rmode; end        % tof_rear_ff.m: 0 the parent's block, 1 the realistic one (est numbers)
R.rr = [rm; 0.80; 0.015; 0.02 * (2 * u(3) - 1); 0.03; 0.01; 0.002];
if isfield(L, 'drag'), R.drag = L.drag; end            % drag sweep on the nominal draw
R.cfg(3) = R.cfg(3) * (1 + fe); R.cfg(4) = R.cfg(4) * (1 + fe);
R.cfg(18) = L.clamp;                                   % fcsil_ff: follow clamp, deg (12 is the firmware's)
if isfield(L, 'G') && L.G > 0, R.cfg(20) = L.G; R.range_17_dark = 2.60 * L.G / 1.70; end   % hypothetical sensor (RANGE_DESIGN.md)
if isfield(L, 'sa'), R.cfg(21) = L.sa; R.cfg(22) = L.sT; end
R.cfg(19) = L.nocap;                                   % fcsil_ff: 1 takes the front SPEED cap away (diagnosis only)
so = C.stand; if isfield(L, 'sp') && C.v > 2, so = L.sp; L.bias = 0; end
R.ff_law = jsonencode(setfield(L, 'standoff', so)); %#ok<SFLD>
R.ff_sp = so + 0;
R.ff_fe = fe;
if isfield(L, 'lat') && k >= 0, q = pursuit_params('curve', 'go', 'lat_total', L.lat); for g = {'lat_total', 'L_board', 'T_cam', 'T_cam_steps'}, R.(g{1}) = q.(g{1}); end, end
M = mc_scn(C.T, d); S = sil_idx(); t = M(:, 1); dt = t(2) - t(1);
M(t >= 3, 1 + S.arm) = 1; M(:, 1 + S.script(1)) = 0;
if ~isnan(C.wn)
    M(:, 1 + S.wind(1)) = C.wn * (t >= C.wt); M(:, 1 + S.wind(2)) = 0;
end
if rm > 0                                               % silent rear bursts, 0.02 per s, 120 to 300 ms (est)
    sr = RandStream('mt19937ar', 'Seed', 92000000 + k); tt = 3.5;
    for i = 1:8, z = rand(sr, 1, 2); tt = tt - log(z(1)) / 0.02; M(t >= tt & t < tt + 0.12 + 0.18 * z(2), 1 + S.rear_dead) = 1; end
end
if C.id(1) == 'z'
    M(:, 1 + S.px) = 100; M(:, 1 + S.hidden) = 1; M(:, 1 + S.script(1)) = 1; M(:, 1 + S.script(5)) = 0.5; M(t >= 18, 1 + S.script(3)) = 12; return
end
if C.id(1) == 'q'                                       % s13: walks at the aircraft at 1.6 m/s from 22 s
    x = 3; v = 0; lim = max(-1.2, C.wall + 0.3);
    for i = 1:numel(t)
        v = v + max(-1.5 * dt, min(1.5 * dt, -1.6 * (t(i) >= 22) - v)); x = x + v * dt; M(i, 1 + S.px) = max(x, lim); M(i, 1 + S.pspeed) = abs(v);
    end
    return
end
x = C.stand; y = 0; v = 0;
for i = 1:numel(t)
    tk = t(i); want = 0; h = 0;
    for j = 1:size(C.seg, 1), if tk >= C.seg(j, 1) && tk < C.seg(j, 2), want = C.seg(j, 3); end, end
    for j = 1:size(C.turn, 1)
        q = C.turn(j, :);
        if q(2) > q(1), f = min(max((tk - q(1)) / (q(2) - q(1)), 0), 1); else, f = double(tk >= q(1)); end
        h = h + q(3) * f;
    end
    v = v + max(-C.a_dn * dt, min(C.a_up * dt, want - v));
    x = x + v * cos(h * pi / 180) * dt; y = y + v * sin(h * pi / 180) * dt;
    M(i, 1 + S.px) = x; M(i, 1 + S.py) = y; M(i, 1 + S.pspeed) = v;
end
end
