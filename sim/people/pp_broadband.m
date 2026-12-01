function [L, info] = pp_broadband(P, rpm, fc, r, beta_deg)
%PP_BROADBAND  Broadband self-noise of ONE Gemfan 2015 rotor, 1/3-octave band levels (dB re 20 uPa).
%   [L, info] = pp_broadband(P, rpm, fc, r, beta_deg)   fc band centres (Hz); r distance (m); beta_deg elevation
%   from the rotor plane (+ above, - below). L is numel(fc) x numel(beta_deg).
%
%   Source (lit): the broadband part of a two-blade 0.24 m UAS rotor (DJI 9443 carbon replica) measured at 5400 rpm,
%   tip Mach 0.198, in the NASA Langley SALT anechoic chamber at 1.905 m and 0, 22.5 and 45 deg below the rotor
%   plane (Zawodny, Boyd and Burley 2016, AHS Forum 72, Fig. 11; read from the figure to about 0.5 dB, file
%   data/zawodny2016_fig11_broadband.csv). Bands under 630 Hz are the chamber and extraction floor and are dropped.
%   Scaling to this rotor (est), trailing-edge self-noise as in Brooks, Pope and Marcolini 1989 (NASA RP-1218):
%   intensity proportional to delta* x span x M^5 and peak frequency to U / delta*, delta* from the BPM untripped
%   boundary-layer correlation at the 0.75 R chord Reynolds number; distance by spherical spreading. Above and
%   below the plane are taken alike (the measured positive angles were similar, op. cit.); beyond 45 deg the level
%   follows a + (1 - a) sin^2(beta), with a fitted to the measured 0 and 45 deg levels.

D = readmatrix(fullfile(pp_root(), 'sim', 'people', 'data', 'zawodny2016_fig11_broadband.csv'));
fs = D(:, 1); Ls = D(:, 2:4);                       % columns: 0, 22.5, 45 deg below the plane
ok = fs >= 630;
fs = fs(ok); Ls = Ls(ok, :);

% boundary-layer displacement thickness, BPM untripped, zero angle of attack
dstar = @(c, Re) c * 10.^(3.0187 - 1.5397 * log10(Re) + 0.1059 * log10(Re).^2);
Rs = P.src_R; cs = P.src_cR75 * Rs; Us = P.src_rpm * 2 * pi / 60 * 0.75 * Rs; Res = Us * cs / P.nu;
Ro = P.prop_d_mm / 2e3; co = P.cR75 * Ro; Uo = rpm * 2 * pi / 60 * 0.75 * Ro; Reo = Uo * co / P.nu;
ds_s = dstar(cs, Res); ds_o = dstar(co, Reo);
Ms = Us / P.c0; Mo = Uo / P.c0;
dL = 10 * log10((ds_o * Ro * Mo^5) / (ds_s * Rs * Ms^5)) + 20 * log10(P.src_r / r);
kf = (Uo / ds_o) / (Us / ds_s);

% scaled spectra at the three measured angles, onto the standard band centres (level per 1/3 octave is preserved);
% one band of extension at each end at the measured slope, nothing below that (the source's floor)
lf = log10(fs * kf);
lfc = log10(fc);
step = log10(2) / 3;
Lb3 = -Inf(numel(fc), 3);
for j = 1:3
    y = Ls(:, j) + dL;
    in = lfc >= lf(1) & lfc <= lf(end);
    Lb3(in, j) = interp1(lf, y, lfc(in), 'linear');
    lo = lfc < lf(1) & lfc >= lf(1) - step * 1.01;
    s = polyfit(lf(1:3), y(1:3), 1);
    Lb3(lo, j) = polyval(s, lfc(lo));
    hi = lfc > lf(end);
    s = polyfit(lf(end - 2:end), y(end - 2:end), 1);
    Lb3(hi, j) = polyval(s, lfc(hi));
end

% directivity, band by band: a + (1 - a) sin^2(beta) through the measured 0 and 45 deg levels (the 22.5 deg level
% is then a check), the same shape above and below the plane
rhoK = 10.^((Lb3(:, 1) - Lb3(:, 3)) / 10);
aK = min(max(0.5 * rhoK ./ (1 - 0.5 * rhoK), 1e-3), 1);
aK(~isfinite(aK)) = 1;
Dn = @(a, b) a + (1 - a) * sind(b).^2;
ab = abs(beta_deg(:)');
L = zeros(numel(fc), numel(ab));
for i = 1:numel(ab)
    L(:, i) = Lb3(:, 3) + 10 * log10(Dn(aK, ab(i)) ./ Dn(aK, 45));
end
L225 = Lb3(:, 3) + 10 * log10(Dn(aK, 22.5) ./ Dn(aK, 45));
ok = isfinite(Lb3(:, 2));
oa = @(Lc) 10 * log10(sum(10.^(Lc / 10)));
info = struct('dL', dL, 'kf', kf, 'Re_src', Res, 'Re_own', Reo, 'M_src', Ms, 'M_own', Mo, ...
              'dstar_src_mm', ds_s * 1e3, 'dstar_own_mm', ds_o * 1e3, 'f_lowest_scaled', fs(1) * kf, ...
              'check_225_model_minus_measured_dB', oa(L225(ok)) - oa(Lb3(ok, 2)), ...
              'a_overall', 10^((oa(Lb3(ok, 1)) - oa(Lb3(ok, 3))) / 10));
end
