function h = ht_conv(kind, varargin)
%HT_CONV  Convection coefficients, W/(m2 K), air properties at the film temperature.
%   h = ht_conv('plate', u, L, Tf)       forced flow along a flat surface of length L (laminar
%                                        average 0.664 Re^0.5 Pr^(1/3); mixed laminar-turbulent
%                                        form above Re 5e5); Incropera eq. 7.30 and 7.38
%   h = ht_conv('cyl', u, D, Tf)         cylinder in cross flow, Churchill and Bernstein (1977)
%   h = ht_conv('rot', omega, D, Tf)     cylinder rotating in still air, Nu = 0.133 Re_w^(2/3) Pr^(1/3),
%                                        Re_w = omega D^2 / nu < 4.3e5 (Kays and Bjorklund 1958, as in
%                                        Incropera ch. 7); Ozerdem (2000) 0.318 Re^0.571 agrees to 5 %
%   h = ht_conv('nat', dT, L, Tf, geom)  natural convection, geom 1 vertical surface (Churchill and Chu),
%                                        2 horizontal, hot side up (Lloyd and Moran 0.54 Ra^0.25),
%                                        3 horizontal, hot side down (0.27 Ra^0.25), 4 horizontal
%                                        cylinder of diameter L (Churchill and Chu)
%   h = ht_conv('gap', omega, r, delta, Tf)  rotor-stator annular gap: k Nu / delta with Nu = 1
%                                        below Ta 1700, 0.128 Ta^0.367 to 1e4, 0.409 Ta^0.241 above
%                                        (Becker and Kaye 1962); Ta = omega^2 r delta^3 / nu^2
%   All arguments may be arrays of one shape (or scalars). T in K, SI units.
switch kind
    case 'plate'
        [u, L, Tf] = deal(varargin{:});
        a = ht_air(Tf);
        Re = abs(u) .* L ./ a.nu;
        Nu = 0.664 * sqrt(Re) .* a.Pr.^(1/3);
        hi = Re > 5e5;
        Nu(hi) = (0.037 * Re(hi).^0.8 - 871) .* a.Pr(hi).^(1/3);
        h = Nu .* a.k ./ L;
    case 'cyl'
        [u, D, Tf] = deal(varargin{:});
        a = ht_air(Tf);
        Re = abs(u) .* D ./ a.nu;
        Nu = 0.3 + 0.62 * sqrt(Re) .* a.Pr.^(1/3) ./ (1 + (0.4 ./ a.Pr).^(2/3)).^0.25 ...
             .* (1 + (Re / 282000).^(5/8)).^(4/5);
        h = Nu .* a.k ./ D;
    case 'rot'
        [w, D, Tf] = deal(varargin{:});
        a = ht_air(Tf);
        Re = abs(w) .* D.^2 ./ a.nu;
        Nu = 0.133 * Re.^(2/3) .* a.Pr.^(1/3);
        h = Nu .* a.k ./ D;
    case 'nat'
        [dT, L, Tf, geom] = deal(varargin{:});
        a = ht_air(Tf);
        Ra = 9.81 * a.beta .* abs(dT) .* L.^3 ./ (a.nu .* a.alpha);
        Ra = max(Ra, 1e-6);
        Nu = zeros(size(Ra + geom));
        g = geom + 0 * Ra; Rb = Ra + 0 * geom; Pr = a.Pr + 0 * Ra + 0 * geom;
        k1 = g == 1; k2 = g == 2; k3 = g == 3; k4 = g == 4;
        Nu(k1) = (0.825 + 0.387 * Rb(k1).^(1/6) ./ (1 + (0.492 ./ Pr(k1)).^(9/16)).^(8/27)).^2;
        Nu(k2) = max(0.54 * Rb(k2).^0.25, 0.6);
        Nu(k3) = max(0.27 * Rb(k3).^0.25, 0.3);
        Nu(k4) = (0.60 + 0.387 * Rb(k4).^(1/6) ./ (1 + (0.559 ./ Pr(k4)).^(9/16)).^(8/27)).^2;
        h = Nu .* (a.k + 0 * g) ./ (L + 0 * g);
    case 'gap'
        [w, r, d, Tf] = deal(varargin{:});
        a = ht_air(Tf);
        Ta = w.^2 .* r .* d.^3 ./ a.nu.^2;
        Nu = ones(size(Ta));
        m = Ta > 1700 & Ta <= 1e4; Nu(m) = 0.128 * Ta(m).^0.367;
        m = Ta > 1e4;              Nu(m) = 0.409 * Ta(m).^0.241;
        Nu = max(Nu, 1);
        h = Nu .* a.k ./ d;
    otherwise
        error('ht_conv:kind', 'unknown kind %s', kind);
end
end
