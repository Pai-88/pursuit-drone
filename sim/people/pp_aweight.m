function A = pp_aweight(f)
%PP_AWEIGHT  A-weighting in dB at frequency f (Hz), IEC 61672-1:2013 equations E.1, E.6 (A1000 = -2.000 dB).
f2 = f.^2;
Ra = (12194^2 * f2.^2) ./ ((f2 + 20.598997^2) .* sqrt((f2 + 107.65265^2) .* (f2 + 737.86223^2)) .* (f2 + 12194^2));
A = 20 * log10(Ra) + 2.000;
end
