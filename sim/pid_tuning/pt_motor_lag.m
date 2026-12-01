function M = pt_motor_lag(masses_g)
%PT_MOTOR_LAG  Small-signal motor time constant at hover from rotor inertia, torque, Kv and resistance.
%   J dw/dt = Kt (V - Ke w) / R - Q(w), Q = Q0 (w / w0)^2, so tau = J / (Kt Ke / R + 2 Q0 / w0).
%   Thrust goes as w^2, so a small thrust change has the same tau.
if nargin < 1, masses_g = [103 125 128 131.69]; end
Kv = 18000;                       % rpm/V (spec, RCinpower GTS V3 1003 manual)
Kt = 60 / (2 * pi * Kv);          % N m/A = V s/rad (calc)
Rw = [0.068 0.068 0.162];         % ohm, low, nominal, high: 68 mOhm in the manual, 162 mOhm on some listings (spec, conflicting)
Resc = [0.010 0.020 0.030];       % ohm, ESC FETs and leads in the loop (est)
Rb = [0.005 0.008 0.016];         % ohm, source seen through the duty at hover (est)
R = Rw + Resc + Rb;
mp = 0.5e-3;                      % kg, one Gemfan 2015 two-blade prop (cad mass table, 2.0 g for four)
Rp = 25.4e-3;                     % m, tip radius (spec)
Jp = mp * Rp^2 / 3 * [0.55 0.80 1.00];   % uniform blade is the upper bound; real blades carry mass inboard (est)
mb = [1.0 1.2 1.4] * 1e-3;        % kg, bell, magnets and shaft of a 3.45 g motor (est)
rb = [5.2 5.8 6.2] * 1e-3;        % m, radius of gyration of the bell (est; bell outer radius 6.75 mm)
Jb = mb .* rb.^2;
J = Jp + Jb;
QT = [4.0 5.56 7.0] * 1e-3;       % m, torque per thrust (est; sim/dyn_toolbox dt_params 1.5e-3 / 0.270)
M.Kt = Kt; M.J = J; M.R = R; M.Jp = Jp; M.Jb = Jb;
n = numel(masses_g);
M.mass_g = masses_g;
M.w0_rpm = zeros(1, n); M.tau_nom = zeros(1, n); M.tau_lo = zeros(1, n); M.tau_hi = zeros(1, n);
for k = 1:n
    Tg = masses_g(k) / 4;
    w0 = 25500 * sqrt(Tg / 27.55) * 2 * pi / 60;    % rad/s (est, docs/record/notes/heat.md section 3)
    Tn = Tg * 9.80665e-3;
    bq = 2 * QT * Tn / w0;
    be = Kt^2 ./ R;
    M.w0_rpm(k) = w0 * 60 / (2 * pi);
    M.tau_lo(k) = J(1) / (be(1) + bq(3));
    M.tau_nom(k) = J(2) / (be(2) + bq(2));
    M.tau_hi(k) = J(3) / (be(3) + bq(1));
    M.electrical_share(k) = be(2) / (be(2) + bq(2));
    R68 = Rw(1) + Resc(3) + Rb(3);                  % the manual's 68 mOhm with the high ESC and source figures
    M.tau_hi68(k) = J(3) / (Kt^2 / R68 + bq(1));
end
% published first-order motor time constants of small aircraft (spec, read from the papers)
M.pub = {'Crazyflie Brushless, 44 g', 50, 'Graefe et al., arXiv 2603.05944, Table II'; ...
    'Crazyflie 2.1 brushed, 27 g, flight data', 72, 'Eschmann et al., arXiv 2404.07837'; ...
    'Crazyflie 2.1 brushed, maker step plot', 73, 'Eschmann et al., arXiv 2404.07837'};
end
