function t = pt_default_tune(S)
%PT_DEFAULT_TUNE  Betaflight 2026.6.2 default gains as a tune struct (the CLI file sets none).
d = S.bf.def;
t = struct('name', 'Default', 'roll', d.roll, 'pitch', d.pitch, 'dmax', d.dmax, 'tpa_rate', d.tpa_rate, ...
    'tpa_bp', d.tpa_bp, 'level', d.level);
end
