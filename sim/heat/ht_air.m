function a = ht_air(T)
%HT_AIR  Dry air at 101.325 kPa, temperature-dependent properties.
%   a = ht_air(T)   T in K (any array shape). Fields have the shape of T.
%     k    thermal conductivity, W/(m K)    Sutherland form, 0.0241 W/(m K) at 273.15 K, S = 194 K
%     mu   dynamic viscosity, Pa s          Sutherland, 1.716e-5 Pa s at 273.15 K, S = 110.4 K
%     rho  density, kg/m3                   ideal gas, R = 287.05 J/(kg K)
%     cp   specific heat, J/(kg K)          1003.7 + 0.0242 (T - 250) - small, 250 to 400 K
%     nu, alpha, Pr, beta (= 1/T)
%   Standard property fits (White, Viscous Fluid Flow; Incropera table A.4 agrees to about 1 %
%   between 250 and 400 K).
T = max(T, 150);
a.k   = 0.0241 * (T / 273.15).^1.5 * (273.15 + 194) ./ (T + 194);
a.mu  = 1.716e-5 * (T / 273.15).^1.5 * (273.15 + 110.4) ./ (T + 110.4);
a.rho = 101325 ./ (287.05 * T);
a.cp  = 1003.7 + 0.0242 * (T - 250) + 1.6e-4 * (T - 300).^2;
a.nu  = a.mu ./ a.rho;
a.alpha = a.k ./ (a.rho .* a.cp);
a.Pr  = a.nu ./ a.alpha;
a.beta = 1 ./ T;
end
