function [R, eta, Vocv] = p30b_polarisation(Q_mAh, I)
%P30B_POLARISATION  Cell polarisation from the digitised P30B datasheet curves.
%   [R, eta, Vocv] = p30b_polarisation(Q_mAh, I)
%
%   Q_mAh  charge drawn since full, mAh (clamped to the table, 50 to 2700)
%   I      discharge current, A (optional, 3 to 30; used for eta only)
%
%   R      effective resistance at the 7 A reference, ohm. The flight model uses
%          this one table at every current: heat = I^2 * kR * R.
%   eta    polarisation voltage at current I, V, by linear interpolation in I
%          between the datasheet curves either side of I. Used by the free-air
%          cross-check only (th_crosscheck.m).
%   Vocv   open-circuit voltage estimate, V.
%
%   Source: Molicel INR-18650-P30B product data sheet, "Discharge Rate
%   Characteristics" chart (23 C ambient, CC to 2.5 V), read by pixel
%   digitisation: 1 px = 6.3 mV and 7.3 mAh. p30b_curves.csv holds the readings.
%   The 30 A column ends at 2400 mAh (the curve stops at 2422 mAh, 3.00 V).
%
%   Open-circuit voltage: the 0.6 A curve plus DV0. Up to 2500 mAh the 0.6 A and
%   3 A curves sit 23 to 28 mOhm apart (mean 24.7 mOhm), so the 0.6 A curve is
%   0.6 A x 24.7 mOhm = 15 mV under the zero-current line.
%
%   The curves were measured on a cell that warms itself (about 3 K at 3 A and
%   about 20 K at 10 A in free air, estimate), so R already contains part of
%   the fall of resistance with temperature. No further credit is taken.

persistent T
if isempty(T)
    f = fullfile(fileparts(mfilename('fullpath')), 'p30b_curves.csv');
    T = readtable(f, 'TreatAsMissing', 'NaN');
    last = find(~isnan(T.V_30A), 1, 'last');          % hold the 20 A to 30 A gap
    T.V_30A(last+1:end) = T.V_20A(last+1:end) - (T.V_20A(last) - T.V_30A(last));
end
DV0 = 0.015;                                           % V, see above
I_REF = 7.0;                                           % A

q = min(max(Q_mAh, T.Q_mAh(1)), T.Q_mAh(end));
v06 = interp1(T.Q_mAh, T.V_0p6A, q);
v3  = interp1(T.Q_mAh, T.V_3A,  q);
v10 = interp1(T.Q_mAh, T.V_10A, q);
Vocv = v06 + DV0;
v7 = v3 + (I_REF - 3) / 7 * (v10 - v3);
R = (Vocv - v7) / I_REF;

if nargout > 1
    if nargin < 2, I = I_REF; end
    v20 = interp1(T.Q_mAh, T.V_20A, q);
    v30 = interp1(T.Q_mAh, T.V_30A, q);
    Ic = min(max(I, 3), 30);
    if Ic <= 10
        vI = v3 + (Ic - 3) / 7 * (v10 - v3);
    elseif Ic <= 20
        vI = v10 + (Ic - 10) / 10 * (v20 - v10);
    else
        vI = v20 + (Ic - 20) / 10 * (v30 - v20);
    end
    eta = Vocv - vI;
end
end
