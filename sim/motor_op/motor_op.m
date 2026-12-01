% Motor, prop and supply operating point in hover, with the CFD, UIUC-error and vendor data (SIM-03). MATLAB R2026a.
% Inputs tagged in RESULTS.md. Reads no file; writes out/motor_op.csv and prints the table.
rng(20261130); N = 200000;
rho = 1.2; g = 9.80665; D = 0.0508;
rpm0 = 36940; Q0 = 2.0e-3*(rpm0/37060)^2;           % hover speed and rotor torque, body r3, medium mesh (CFD, calc)
m  = 0.12842*(1 + 0.012*(2*rand(N,1)-1));            % mass 128.42 g +/-1.2 % (est)
u  = rand(N,1);
e  = 0.03 + 0.28*u + 0.02*(2*rand(N,1)-1);           % CFD thrust low by e, UIUC -3 to -31 % (CFD against measured)
p  = 0.40 - 0.36*u + 0.04*(2*rand(N,1)-1);           % CFD power high by p, +27..+40 (2.5x1) to +4..+9 (3x2); tied to e (est)
p  = max(p, 0.0);
Kv = 18000*(1 + 0.05*(2*rand(N,1)-1));               % KV +/-5 % (est)
Kt = 60./(2*pi*Kv);
Rw = 0.068*ones(N,1); isB = rand(N,1) < 0.2; Rw(isB) = 0.162;   % 68 mOhm manual (spec), 162 in some listings, weight 0.2 (est)
Rx = 0.010 + 0.030*rand(N,1);                        % ESC FETs, leads, joints per motor (est)
I0 = 0.2 + 0.3*rand(N,1);                            % no-load current (est)
lim = 0.70;                                          % motor_output_limit (spec, provisional)
rpm = rpm0*sqrt(1-e).*sqrt(m/0.12842);
P   = (Q0*2*pi*rpm0/60).*(1-e).^1.5./(1+p).*(m/0.12842).^1.5;   % shaft W per rotor
Q   = P./(2*pi*rpm/60);
I   = Q./Kt + I0;  Vreq = rpm./Kv + I.*(Rw+Rx);
% vendor test: duty 1 at 3.70 V at the motor leads, 107 g and 10.8 A (RCinpower table, meas by vendor), solved for speed
kQ = Q./rpm.^2;  kT = (m*g/4)./rpm.^2;               % rotor thrust share of weight (airframe lift in the CFD rpm)
a = kQ./Kt.*(Rw+Rx); b = 1./Kv; c = I0.*(Rw+Rx) - 3.7;
rF = (-b + sqrt(b.^2 - 4*a.*c))./(2*a);
Tf = kT.*rF.^2/g*1000; If = kQ.*rF.^2./Kt + I0;      % g, A
dT = Tf/107 - 1; dI = If/10.8 - 1;
w  = exp(-0.5*(dT/0.15).^2 - 0.5*(dI/0.15).^2);      % 15 % match weights (est)
eff = 0.90 + 0.07*rand(N,1);                         % ESC switching and gate loss (est)
Pe = Vreq.*I./eff; Ptot = 4*Pe + 3.6;                % avionics 3.6 W (est)
mins = 6.87./Ptot*60;                                % 6.87 Wh from sim/cells (calc)
s = @(V) Vreq./V/lim;
q = @(x,w) local_q(x,w);
fid = fopen('out/motor_op.csv','w'); fprintf(fid,'quantity,set,p05,p50,p95\n');
Wset = {ones(N,1), 'all draws'; w, 'weighted to vendor full throttle'; double(~isB), '68 mOhm only'; double(isB), '162 mOhm only'};
names = {'share of limit at 3.70 V', s(3.70); 'share of limit at 3.40 V', s(3.40); 'share of limit at 3.15 V', s(3.15); ...
         'motor current A', I; 'shaft W per rotor', P; 'rpm', rpm; 'electrical W total with avionics', Ptot; 'minutes 4.20 V charge', mins; ...
         'model full-throttle g at 3.7 V', Tf; 'model full-throttle A at 3.7 V', If};
for k = 1:size(Wset,1)
  fprintf('\n== %s (effective draws %.0f)\n', Wset{k,2}, sum(Wset{k,1})^2/sum(Wset{k,1}.^2));
  for j = 1:size(names,1)
    v = q(names{j,2}, Wset{k,1}); fprintf('%-34s %8.3f %8.3f %8.3f\n', names{j,1}, v(1), v(2), v(3));
    fprintf(fid,'%s,%s,%.4f,%.4f,%.4f\n', names{j,1}, Wset{k,2}, v(1), v(2), v(3));
  end
  ww = Wset{k,1}/sum(Wset{k,1});
  fprintf('P(share <= 0.80 at 3.40 V) %.3f  P(share <= 0.85 at 3.15 V) %.3f  both %.3f  P(share <= 1.00 at 3.15 V) %.3f\n', ...
    sum(ww.*(s(3.40)<=0.80)), sum(ww.*(s(3.15)<=0.85)), sum(ww.*(s(3.40)<=0.80 & s(3.15)<=0.85)), sum(ww.*(s(3.15)<=1)));
end
fclose(fid);
fprintf('\nRaising the limit: SUPPLY (pack) current per motor at the limit = limit x winding current / eff\n');
for L = [0.70 0.74 0.76 0.78 0.80 0.85]
  ss = Vreq./3.15/L; s4 = Vreq./3.40/L; ww = w/sum(w); mk = (s4<=0.80 & ss<=0.85);
  fprintf('limit %.2f: marks pass vendor-weighted %.3f, all %.3f;', L, sum(ww.*mk), mean(mk));
  for V = [3.70 4.20 4.35]
    Ib = L*local_full(0,L,V,kQ,Kt,I0,Kv,Rw+Rx)./eff; x = q(Ib, w);
    fprintf(' %.2f V %.2f/%.2f A, over 6 A %.2f;', V, x(2), x(3), sum(ww.*(Ib>6)));
  end
  Ib = L*local_full(0,L,4.20,kQ,Kt,I0,Kv,Rw+Rx)./eff;
  fprintf(' marks AND 6 A at 4.20 V: %.3f\n', sum(ww.*(mk & Ib<=6)));
end
function v = local_q(x,w)
  [x,i] = sort(x); w = w(i)/sum(w); c = cumsum(w);
  v = arrayfun(@(p) x(find(c>=p,1)), [0.05 0.5 0.95]);
end
function I = local_full(~,L,V,kQ,Kt,I0,Kv,R)
  a = kQ./Kt.*R; b = 1./Kv; c = I0.*R - V*L; r = (-b+sqrt(b.^2-4*a.*c))./(2*a); I = kQ.*r.^2./Kt + I0;
end
