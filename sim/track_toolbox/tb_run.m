function [R, Ys] = tb_run(P, S, D, cfgs, links)
%TB_RUN  Closed-loop runs of one seed, one per configuration, stepped side by side. MATLAB: scene, sensors, follower,
%   scoring. One runner process per configuration: the real tracker, lock, range fusion, target filter and follow law,
%   or the same with a toolbox filter in place of TargetKF.
%   cfgs(j).tune   the filter (tb_filters)
%   cfgs(j).range  'box' (no range fusion), 'camera' (ground plane and box), 'asis' (ToF, rangefuse.py as written),
%                  'gated' (the flight code's onboard rules), 'camrule' (the same rules with no ToF frame)
%   cfgs(j).L      s, exposure to motor command
%   links(j)       the pipes to runner j (tb_link); at most as many configurations as links
%   The follower is a kinematic point. The commanded pitch sets the forward acceleration g tan(theta) less a linear
%   drag, the commanded yaw rate sets the heading rate. Both act after L plus the 0.10 s response the follow law itself
%   assumes (ControlConfig.fc_response_s), as a pure delay. No attitude, rotor or Betaflight model. The walls are solid
%   (a strike is scored). The companion's shield is not modelled.

N = P.N;  dt = P.dt;  C = P.cam;  A = P.air;  T = P.tof;  hs = dt / P.nsub;
K = numel(cfgs);
lim = [P.room.x(1) + P.wall_eps, P.room.x(2) - P.wall_eps, P.room.y(1) + P.wall_eps, P.room.y(2) - P.wall_eps];
names = {'box', 'camera', 'asis', 'gated', 'camrule'};
st = repmat(struct('px', S.a0(1), 'py', S.a0(2), 'psi', S.psi0, 'v', 0, 'th', 0, 'pxh', S.a0(1), 'pyh', S.a0(2), ...
    'ic', 0, 'Tact', 0, 'useTof', false, 'isRef', false, 'ref', [], 'tv', zeros(1, 6), 'stdb', 0, 'resets', 0, ...
    'pah', [0 0], 'vah', [0 0], 'zw', zeros(16, 1), 'h', struct('init', false, 'resets', 0), ...
    'rho', D.rho, 'r90', D.r90.dark, 'k5', false, 'closest', false), K, 1);
ct = inf(N + 1, K);  cw = zeros(N + 1, K);  cp = zeros(N + 1, K);
nanN = nan(N, K);
Y = struct('r', nanN, 'b', nanN, 'rhat', nanN, 'bhat', nanN, 'rdot', nanN, 'x', nanN, 'y', nanN, 'psi', nanN, ...
    'v', nanN, 'pitch', nanN, 'yaw', nanN, 'src', zeros(N, K), 'lock', zeros(N, K), 'who', zeros(N, K), ...
    'r2', nanN, 'rtof', nanN, 'tofwho', nanN, 'upright', true(N, K), 'onset', false(N, K));

for j = 1:K
    c = cfgs(j);
    rmode = find(strcmp(c.range, names));
    st(j).Tact = c.L + A.resp_delay;
    st(j).useTof = rmode == 3 || rmode == 4;
    st(j).isRef = ~strcmp(c.tune.type, 'kf');
    if st(j).isRef
        st(j).ref = sprintf('tb_ref_%d_mex', j);
        st(j).tv = [double(strcmp(c.tune.type, 'imm')), c.tune.sig_a, c.tune.sig_a_ct, c.tune.sig_w, c.tune.p_cv, c.tune.p_ct];
        st(j).stdb = rad2deg(c.tune.angle_std_px / C.f);
        fcode = 2;  kt = [0 0 0 0];
    else
        fcode = 1;  kt = [c.tune.angle_std_px, c.tune.accel_ang, c.tune.accel_rng, c.tune.gate];
    end
    o = c.opt;  margin = P.gate.margin;
    if ~isnan(o.margin), margin = o.margin; end
    if ~isnan(o.rho1), st(j).rho(1) = o.rho1; end
    if ~isnan(o.rhow), st(j).rho(3) = o.rhow; end
    if ~isnan(o.partz)
        st(j).r90 = [T.r90_inner_dark(1) + o.partz * (T.r90_inner_dark(1) - T.r90_inner_dark(2)) / 3, ...
                     T.r90_corner_dark(1) + o.partz * (T.r90_corner_dark(1) - T.r90_corner_dark(2)) / 3];
    end
    if o.k5, st(j).r90 = D.r90.k5;  st(j).k5 = true; end
    st(j).closest = o.closest;
    onset = 1;
    if isfield(o, 'onset') && ~isnan(o.onset), onset = o.onset; end
    send(links(j), [1, fcode, rmode, c.L, S.h1_enrol, kt, margin, D.seed, D.hsv(1, :), D.hsv(2, :), onset]);
end
for j = 1:K, recv(links(j)); end

for k = 1:N
    t = S.t(k);
    nedge = reshape(D.edge(k, :, :), 4, 2)';
    for j = 1:K
        s = st(j);
        [msg, lg, s.vah, s.zw] = tb_frame_mex([s.px, s.py, s.psi, s.v, s.th, s.pxh, s.pyh], t, S.p1(k, :), S.hdg1(k), ...
            S.h1, S.c1(k), S.p2, S.hdg2, S.h2, nedge, D.upd(k, :), D.score(k, :), D.hdg(k), D.att(k), D.hgt(k), ...
            D.flow(k, :), D.flow_scale, D.tof_age, s.useTof, s.rho, s.k5, s.r90, D.tof_u(k, :)', D.tof_n(k, :)', s.closest);
        s.pah = [s.pxh, s.pyh];
        Y.r(k, j) = lg(1);  Y.b(k, j) = lg(2);  Y.r2(k, j) = lg(3);
        Y.x(k, j) = s.px;  Y.y(k, j) = s.py;  Y.psi(k, j) = s.psi;  Y.v(k, j) = s.v;
        send(links(j), msg);
        st(j) = s;
    end
    for j = 1:K
        s = st(j);
        while true                               % the runner's answer, with any calls to the toolbox filter
            m = recv(links(j));
            if m(1) == 10, break; end
            if m(2) == 2
                [o, s.h] = tb_ref_call(s.ref, s.h, 2, s.tv, m(3), m(4), m(6), s.stdb, m(8), s.pah, s.vah);
            else
                [o, s.h] = tb_ref_call(s.ref, s.h, m(2), s.tv, m(3), 0, 0, 0, 0, s.pah, s.vah);
            end
            s.resets = s.h.resets;
            send(links(j), o(1:8));
        end
        Y.pitch(k, j) = m(2);  Y.yaw(k, j) = m(3);
        Y.lock(k, j) = m(4);  Y.who(k, j) = m(5);  Y.rhat(k, j) = m(6);  Y.bhat(k, j) = m(7);  Y.rdot(k, j) = m(8);
        Y.src(k, j) = m(9);  Y.rtof(k, j) = m(10);  Y.upright(k, j) = m(11) > 0.5;  Y.onset(k, j) = m(14) > 0.5;
        if ~s.isRef, s.resets = m(12); end
        if m(13) > 0                             % which surface the zones in use really saw
            Y.tofwho(k, j) = mode(s.zw(bitget(uint32(m(13)), 1:16) > 0));
        end

        % the follower moves
        ct(k, j) = t + s.Tact;  cw(k, j) = m(3);  cp(k, j) = m(2);
        [xn, s.ic] = tb_move_mex([s.px, s.py, s.psi, s.v, s.th], t, k, s.ic, ct(:, j), cw(:, j), cp(:, j), hs, P.nsub, A.g, A.c, lim);
        s.px = xn(1);  s.py = xn(2);  s.psi = xn(3);  s.v = xn(4);  s.th = xn(5);
        s.pxh = s.pxh + s.vah(1) * dt;
        s.pyh = s.pyh + s.vah(2) * dt;
        st(j) = s;
    end
end

f = fieldnames(Y);
Ys = cell(K, 1);
for j = 1:K
    y = struct();
    for i = 1:numel(f), y.(f{i}) = Y.(f{i})(:, j); end
    y.resets = st(j).resets;
    Ys{j} = y;
    M = tb_metrics(P, S, y);
    if j == 1, R = repmat(M, K, 1); else, R(j) = M; end
end
end

function send(c, v)
fwrite(c.out, [numel(v), v], 'double');
end

function m = recv(c)
n = fread(c.in, 1, 'double');
m = fread(c.in, n, 'double')';
end
