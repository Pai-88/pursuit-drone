function D = tb_draws(P, seed)
%TB_DRAWS  The random inputs of one run, drawn once per seed and reused by every configuration (common random numbers).
s = RandStream('mt19937ar', 'Seed', 100000 + seed);
N = P.N;  T = P.tof;  C = P.cam;  A = P.air;  H = P.people;
a = P.det.edge_ar;
e = randn(s, N, 4, 2);
for i = 2:N
    e(i, :, :) = a * e(i - 1, :, :) + sqrt(1 - a^2) * e(i, :, :);
end
D.edge = e;
D.upd = rand(s, N, 2);
D.score = randn(s, N, 2);
D.att = C.att_sigma * randn(s, N, 1);
D.hdg = C.hdg_sigma * randn(s, N, 1);
D.hgt = C.height_sigma * randn(s, N, 1) + C.height_bias * randn(s);
D.flow = A.flow_sigma * randn(s, N, 2);
D.flow_scale = A.flow_scale * randn(s);
D.tof_u = rand(s, N, 16);
D.tof_n = randn(s, N, 16);
D.rho = [exp(log(H.rho_lo) + (log(H.rho_hi) - log(H.rho_lo)) * rand(s)), ...
         exp(log(H.rho_lo) + (log(H.rho_hi) - log(H.rho_lo)) * rand(s)), ...
         T.rho_wall(1) + diff(T.rho_wall) * rand(s), ...
         T.rho_floor(1) + diff(T.rho_floor) * rand(s)];
z = clip(randn(s), -3, 3);                       % part-to-part spread: typical is the mean, minimum is 3 sigma below
D.q = z;
D.r90.dark = [T.r90_inner_dark(1) + z * diff(flip(T.r90_inner_dark)) / 3, ...
              T.r90_corner_dark(1) + z * diff(flip(T.r90_corner_dark)) / 3];
D.r90.k5 = [T.r90_inner_5k(1) + z * diff(flip(T.r90_inner_5k)) / 3, ...
            T.r90_corner_5k(1) + z * diff(flip(T.r90_corner_5k)) / 3];
D.seed = seed;
D.hsv = [180 * rand(s, 2, 1), 110 + 120 * rand(s, 2, 1), 90 + 130 * rand(s, 2, 1)];   % clothes, HSV (est)
phase = P.dt * rand(s);                          % the ToF frame clock against the camera's
D.tof_age = -T.proc_s + mod(T.proc_s - phase, P.dt);   % s, newest ToF frame relative to the exposure
end
