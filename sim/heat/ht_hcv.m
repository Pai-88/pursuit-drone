function h = ht_hcv(M, S, Tx)
%HT_HCV  Convection coefficient of every convective link, W/(m2 K), at the film temperature.
%   Forced part by link kind (ht_build): 1 flat plate, 2 cylinder in cross flow, 3 rotating bell
%   with an axial flow, 4 fixed value, 5 rotor-stator gap, 6 still-air gap to the floor (ground
%   only). Natural part by geometry (ht_conv 'nat'). Combined as (hf^3 + hn^3)^(1/3) and scaled
%   by the link's multiplier. Same correlations as ht_conv, written out here for speed.
Ti = Tx(M.cvi); Tj = Tx(M.cvj);
Tf = 0.5 * (Ti + Tj);
a = ht_air(Tf);
U = S.cvU; ff = M.cvff; L = M.cvLf;
hf = zeros(size(Tf));
Pr3 = a.Pr.^(1/3);
k = ff == 1 & U > 0;
Re = U(k) .* L(k) ./ a.nu(k);
hf(k) = 0.664 * sqrt(Re) .* Pr3(k) .* a.k(k) ./ L(k);
k = ff == 2 & U > 0;
Re = U(k) .* L(k) ./ a.nu(k);
hf(k) = (0.3 + 0.62 * sqrt(Re) .* Pr3(k) ./ (1 + (0.4 ./ a.Pr(k)).^(2/3)).^0.25 ...
        .* (1 + (Re / 282000).^(5/8)).^(4/5)) .* a.k(k) ./ L(k);
k = ff == 3;
if any(k)
    Re = U(k) .* L(k).^2 ./ a.nu(k);
    h1 = 0.133 * Re.^(2/3) .* Pr3(k) .* a.k(k) ./ L(k);
    U2 = S.cvU2(k); L2 = M.cvL2(k);
    h2 = 0.664 * sqrt(U2 .* L2 ./ a.nu(k)) .* Pr3(k) .* a.k(k) ./ L2;
    hf(k) = (h1.^3 + h2.^3).^(1/3);
end
k = ff == 4;
hf(k) = U(k);
k = ff == 5;
if any(k)
    r = M.cvL2(k); d = L(k);
    Ta = U(k).^2 .* r .* d.^3 ./ a.nu(k).^2;
    Nu = ones(size(Ta));
    m = Ta > 1700 & Ta <= 1e4; Nu(m) = 0.128 * Ta(m).^0.367;
    m = Ta > 1e4;              Nu(m) = 0.409 * Ta(m).^0.241;
    hf(k) = max(Nu, 1) .* a.k(k) ./ d;
end
k = ff == 6;
hf(k) = S.ground * a.k(k) ./ L(k);
% natural convection
hn = zeros(size(Tf));
nk = M.cvnk;
k = nk > 0;
if any(k)
    Ln = M.cvLn(k);
    Ra = 9.81 * a.beta(k) .* abs(Ti(k) - Tj(k)) .* Ln.^3 ./ (a.nu(k) .* a.alpha(k));
    Ra = max(Ra, 1e-6);
    g = nk(k); Pr = a.Pr(k);
    Nu = zeros(size(Ra));
    m = g == 1; Nu(m) = (0.825 + 0.387 * Ra(m).^(1/6) ./ (1 + (0.492 ./ Pr(m)).^(9/16)).^(8/27)).^2;
    m = g == 2; Nu(m) = max(0.54 * Ra(m).^0.25, 0.6);
    m = g == 3; Nu(m) = max(0.27 * Ra(m).^0.25, 0.3);
    m = g == 4; Nu(m) = (0.60 + 0.387 * Ra(m).^(1/6) ./ (1 + (0.559 ./ Pr(m)).^(9/16)).^(8/27)).^2;
    hn(k) = Nu .* a.k(k) ./ Ln;
end
h = M.cvmf .* (hf.^3 + hn.^3).^(1/3);
end
