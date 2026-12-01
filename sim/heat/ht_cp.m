function [cp, H] = ht_cp(kind, T)
%HT_CP  Temperature-dependent specific heat, J/(kg K), and its integral H = int cp dT from
%   298.15 K, J/kg (used for the energy balance). T in K.
%   kind 1 PLA: 1250 J/(kg K) at 25 C rising 5 J/(kg K) per K, plus a step of 500 J/(kg K)
%          through the glass transition at 60 C (tanh, 4 K wide): about 1.4 just below and
%          2.0 just above Tg (calc from Pyda 2004 via the research summary; data sheet 1800 at
%          an unstated temperature) [PL2]
%   kind 2 copper 385 (1 + 2.6e-4 dT); kind 3 aluminium 900 (1 + 7e-4 dT);
%   kind 4 steel 470 (1 + 1.2e-3 dT); kind 0 constant 1 (capacity given directly)
d = T - 298.15;
switch kind
    case 1
        w = 4; Tg = 333.15; s = 500;
        cp = 1250 + 5 * d + s * 0.5 * (1 + tanh((T - Tg) / w));
        H = 1250 * d + 2.5 * d.^2 + s * 0.5 * (d + w * (log(cosh((T - Tg) / w)) - log(cosh((298.15 - Tg) / w))));
    case 2
        cp = 385 * (1 + 2.6e-4 * d); H = 385 * (d + 1.3e-4 * d.^2);
    case 3
        cp = 900 * (1 + 7e-4 * d);   H = 900 * (d + 3.5e-4 * d.^2);
    case 4
        cp = 470 * (1 + 1.2e-3 * d); H = 470 * (d + 6e-4 * d.^2);
    otherwise
        cp = ones(size(T)); H = d;
end
end
