% Level top speed against lean angle: current body, 3-inch ducted, 3-inch open. Momentum theory with CFD-calibrated drag. MATLAB R2026a.
% (calc) on (CFD), (est). One CFD speed (2.6 m/s, 0.264 N) sets the ducted drag; the open case is (est) throughout.
rng(20261130); N = 4000; rho = 1.2; g = 9.80665;
lean = [12 20 25 35];
cfg = {'A current, 2-inch ducted', 0.12842, 0.0254, 1; 'B 3-inch ducted', 0.142, 0.0381, 1; 'C 3-inch open', 0.130, 0.0381, 0};
Tmul = {[1.15 1.55], [1.7 2.2], [1.8 2.4]};     % thrust limit / weight at the current limit, sagged cell (est; A from sim/motor_op)
Pmax = {[60 95], [85 130], [85 130]};           % electrical W at the pads at the current limit, all motors (est: 24 A, 17 to 24 A class)
out = fopen('out/topspeed.csv','w'); fprintf(out,'config,lean,p05,p50,p95,limit_share\n');
% ducted: ram drag coefficient c on rho*A*Vx*V, body area from the CFD point
A1 = 4*pi*0.0254^2; vh = sqrt(1.2594/(2*rho*A1));
Wcfd = 1.2594;
for k = 1:3
  m = cfg{k,2}*(1+0.02*(2*rand(N,1)-1)); R = cfg{k,3}; duct = cfg{k,4}; A = 4*pi*R^2; W = m*g;
  c = 0.90 + 0.35*rand(N,1);
  Tc = 1.2594; v0 = sqrt(Tc/(2*rho*A1)); mdot = rho*A1*v0;
  CdA0 = max((0.264 - c.*mdot*2.6)./(0.5*rho*2.6^2), 0.0015);     % with the same c, matched to the CFD drag at 2.6 m/s
  if duct
    if k == 1, CdA = CdA0; else, CdA = CdA0*(1.2 + 0.4*rand); CdA = CdA.*(0.9+0.2*rand(N,1)); end
  else
    CdA = 0.003 + 0.005*rand(N,1);                              % open frame with battery and camera (est)
  end
  kh = 0.0060 + 0.0060*rand(N,1);                               % rotor in-plane drag, N per m/s (CFD rotors 0.0077 on A)
  if duct, kh = kh*0.5; end
  kap = 1.15 + 0.10*rand(N,1); eta = 0.60 + 0.15*rand(N,1);     % induced factor, motor+ESC (est)
  for th = lean
    t = deg2rad(th); V = zeros(N,1);
    T = W/cos(t);
    lo = zeros(N,1); hi = 60*ones(N,1);
    for it = 1:60
      V = 0.5*(lo+hi); vi = sqrt(T./(2*rho*A));
      for j = 1:30, vi = 0.5*vi + 0.5*T./(2*rho*A*sqrt((V*cos(t)).^2+(V*sin(t)+vi).^2)); end
      md = rho*A*sqrt((V*cos(t)).^2+(V*sin(t)+vi).^2);
      D = 0.5*rho*CdA.*V.^2 + kh.*V + duct*c.*md.*V*cos(t);
      low = D < W*tan(t); lo(low) = V(low); hi(~low) = V(~low);
    end
    % T needed is W/cos (lift bonus of the body neglected); power and thrust limits
    P = kap.*T.*(vi + V*sin(t)) + 0.35*(T./W).^1.5.*(W*1.0);      % induced + climb-like term + profile about a third of hover (est)
    % shaft profile in hover W: 0.35 W per N^1.5 scale is (est)
    Pel = P./eta;
    TL = Tmul{k}(1) + diff(Tmul{k})*rand(N,1); PL = Pmax{k}(1)+diff(Pmax{k})*rand(N,1);
    okT = (T./W) <= TL*0.90; okP = Pel <= PL;                    % 10 % of thrust kept for control
    ok = okT & okP;
    vv = V(ok); q = quantile(vv,[.05 .5 .95]);
    fprintf('%-26s lean %2d deg: top speed %.1f / %.1f / %.1f m/s (5/50/95), feasible %.0f %% of draws (thrust ok %.0f, power ok %.0f), drag %.2f N, power el %.0f W\n', ...
      cfg{k,1}, th, q(1), q(2), q(3), 100*mean(ok), 100*mean(okT), 100*mean(okP), median(W*tan(t)), median(Pel));
    fprintf(out,'%s,%d,%.3f,%.3f,%.3f,%.3f\n', cfg{k,1}, th, q, mean(ok));
  end
end
fclose(out);
% check: case A at 2.6 m/s
c = 1; md = rho*A1*sqrt(1.2594/(2*rho*A1)); fprintf('check: ram 2.6 m/s = %.3f N with c=1 against 0.264 N (CFD total)\n', md*2.6);
