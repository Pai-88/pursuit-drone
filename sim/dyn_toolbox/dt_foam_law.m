function L = dt_foam_law(sole, k_frame_n_mm, stress_scale)
%DT_FOAM_LAW  Force against foot travel for one foam sole in series with the frame's foot stiffness.
%   L = dt_foam_law(sole, k_frame) with sole 'tape4', 'tape5', 'tape6', 'eva5' or 'eva5soft'.
%   tape: layers of the owned 1.0 mm tape, E 0.83 MPa (est, params foot_pad.foam_e_mpa), linear to the usable strain
%         0.6 (est, params foot_pad.usable_strain), then a bottomed foam 30 times stiffer (est).
%   eva5: 5 mm closed-cell EVA of 106 kg/m3: E 5.37 MPa up to the fitted curve 3.349 e^6.493 + 0.354 e^0.323 MPa,
%         densification strain 0.844 (Chen et al., Polymers 16(1):34, 2023, tables 1 and 3).
%   eva5soft: the same curve at 0.625 of the stress, the ratio of the K/EV100 data sheet's limit of 200 kPa at 50 % (100 kg/m3)
%         to that curve's 320 kPa: the softer end of commercial sheet.
%   stress_scale (default 1) multiplies the foam's stress, for the sensitivity to the estimated modulus.
%   Sole diameter 7.0 mm (spec, params foot_pad.d). Series: travel = foam compression + F / k_frame.
if nargin < 3, stress_scale = 1; end
A = pi * 3.5^2;                      % mm2
Fmax = 400;                          % N, table end
switch sole
    case {'tape4', 'tape5', 'tape6'}
        t = str2double(sole(end));
        k = stress_scale * 0.83 * A / t;   % N/mm
        eb = 0.6;
        Fb = k * eb * t;
        F = [linspace(0, Fb, 60), linspace(Fb, Fmax, 121)]; F(61) = [];
        df = min(F, Fb) / k + max(F - Fb, 0) / (30 * k);
        L.label = sprintf('%d mm tape', t);
        L.k_foam_n_mm = k;
    case {'eva5', 'eva5soft'}
        t = 5; eb = 0.8438;
        s = stress_scale; if strcmp(sole, 'eva5soft'), s = 0.625 * stress_scale; end
        e = [linspace(0, 0.05, 41), linspace(0.05, 0.92, 240)]; e(42) = [];
        sig = s * min(5.3702 * e, 3.349 * e.^6.493 + 0.354 * e.^0.323);
        F = sig * A;
        df = e * t;
        Ftop = F(end); kt = (F(end) - F(end - 1)) / (df(end) - df(end - 1));
        Fx = linspace(Ftop, Fmax, 41);
        F = [F, Fx(2:end)]; df = [df, df(end) + (Fx(2:end) - Ftop) / kt];
        L.label = '5 mm EVA'; if strcmp(sole, 'eva5soft'), L.label = '5 mm EVA, soft grade'; end
        L.k_foam_n_mm = s * 5.3702 * A / t;
end
L.sole = sole;
L.t_mm = t;
L.limit_strain = eb;
L.limit_mm = eb * t;
L.k_frame_n_mm = k_frame_n_mm;
L.F_N = F(:);
L.foam_mm = df(:);
L.travel_mm = df(:) + F(:) / k_frame_n_mm;
L.F_at_limit_N = interp1(L.foam_mm, L.F_N, L.limit_mm);
end
