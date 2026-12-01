function da_write_cli(c, file, header)
%DA_WRITE_CLI  Class A settings as Betaflight CLI lines; master values first, then the D-term values per profile.
d = da_cfg_default();
fid = fopen(file, 'w'); cl = onCleanup(@() fclose(fid));
for k = 1:numel(header), fprintf(fid, '# %s\n', header{k}); end
same = isequal(c, d);
fprintf(fid, '\n# master filter settings\n');
if ~same, fprintf(fid, 'set simplified_gyro_filter = OFF\n'); end
m = {'gyro_hardware_lpf','gyro_lpf1_type','gyro_lpf1_static_hz','gyro_lpf1_dyn_min_hz','gyro_lpf1_dyn_max_hz','gyro_lpf2_type', ...
    'gyro_lpf2_static_hz','gyro_notch1_hz','gyro_notch1_cutoff','gyro_notch2_hz','gyro_notch2_cutoff', ...
    'rpm_filter_harmonics','rpm_filter_q','rpm_filter_min_hz','rpm_filter_fade_range_hz', ...
    'dyn_notch_count','dyn_notch_q','dyn_notch_min_hz','dyn_notch_max_hz'};
for k = 1:numel(m), line(fid, m{k}, c.(m{k})); end
fprintf(fid, 'set rpm_filter_weights = %d,%d,%d\n', c.rpm_filter_weights);
p = {'dterm_lpf1_type','dterm_lpf1_static_hz','dterm_lpf1_dyn_min_hz','dterm_lpf1_dyn_max_hz','dterm_lpf2_type', ...
    'dterm_lpf2_static_hz','dterm_notch_hz','dterm_notch_cutoff'};
fprintf(fid, '\n# D-term settings are per PID profile; the same lines in each, ending on profile 0\n');
for pr = [3 2 1 0]
    fprintf(fid, 'profile %d\n', pr);
    if ~same, fprintf(fid, 'set simplified_dterm_filter = OFF\n'); end
    for k = 1:numel(p), line(fid, p{k}, c.(p{k})); end
end
fprintf(fid, '\nsave\n');
end

function line(fid, name, v)
if ischar(v), fprintf(fid, 'set %s = %s\n', name, v); else, fprintf(fid, 'set %s = %d\n', name, v); end
end
