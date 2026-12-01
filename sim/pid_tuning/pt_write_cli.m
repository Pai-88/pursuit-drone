function pt_write_cli(S, T, Y)
%PT_WRITE_CLI  out/proposed_pid_cli.txt: the first-hover tune as Betaflight 2026.6.2 CLI lines, and the lag-indexed table.
%   Names and ranges read from src/main/cli/settings.c and fc/parameter_names.h at tag 2026.6.2.
fid = fopen(fullfile(S.out, 'proposed_pid_cli.txt'), 'w');
c = onCleanup(@() fclose(fid));
p = @(varargin) fprintf(fid, varargin{:});
t = T.first;
p('# PURSUIT-1 proposed PID settings, Betaflight 2026.6.2. Prediction only: not flown, not bench tested.\n');
p('# Not part of docs/deploy/betaflight_matrix1s.txt. Default filters are kept. Note: docs/record/notes/pid_tuning.md.\n');
p('#\n# Use: props off, USB only. Paste the block for the chosen row, read back with `get`, then type save.\n');
p('# The block is written to all four PID profiles and ends on profile 0, as the deployed CLI file does.\n#\n');
p('# Why these lines:\n');
p('#  simplified_pids_mode OFF  stops the Configurator sliders rewriting the gains.\n');
p('#  tpa_breakpoint 1800       no D attenuation at hover (hover throttle is 0.33 to 0.78 on the corners).\n');
p('#  d_max = d                 D max cannot act in ANGLE mode with d_max_gain 0 (flight/pid.c), so it is set off plainly.\n');
p('#  f_roll, f_pitch           unchanged: PID feedforward is forced to zero on axes in ANGLE mode (flight/pid.c).\n#\n');
p('# ---- FIRST-HOVER TUNE, only if the motor lag has not been measured. Measure it first and use the table if you can.\n');
p('# Predicted to meet 45 deg and 6 dB (classical) from 15 to 55 ms; 43.3 deg at 60 ms. Keep angle_p_gain at 50 with it.\n');
block(p, t, Y);
p('\n# ---- TABLE BY MEASURED MOTOR LAG (bench procedure in the note). Replace the matching lines in every profile.\n');
p('# Measured lag        p/i/d/d_max roll        p/i/d/d_max pitch\n');
for k = 1:numel(T.table)
    r = T.table{k};
    p('# %2g to %2g ms         %3d %3d %3d %3d         %3d %3d %3d %3d\n', r.lag_ms, r.roll, r.roll(3), r.pitch, r.pitch(3));
end
p('# A measured lag on a band edge uses the lower band. Outside 10 to 60 ms: stop, this study does not cover it.\n');
p('# Each row keeps i_yaw %d, p_yaw %d, tpa_rate %d, tpa_breakpoint %d and angle_p_gain %d from the block above.\n', Y.use(2), Y.use(1), t.tpa_rate, t.tpa_bp, t.level);
end

function block(p, t, Y)
for prof = [3 2 1 0]
    p('profile %d\n', prof);
    p('set simplified_pids_mode = OFF\n');
    p('set p_roll = %d\nset i_roll = %d\nset d_roll = %d\nset d_max_roll = %d\n', t.roll, t.roll(3));
    p('set p_pitch = %d\nset i_pitch = %d\nset d_pitch = %d\nset d_max_pitch = %d\n', t.pitch, t.pitch(3));
    p('set p_yaw = %d\nset i_yaw = %d\n', Y.use(1), Y.use(2));
    p('set tpa_mode = D\nset tpa_rate = %d\nset tpa_breakpoint = %d\n', t.tpa_rate, t.tpa_bp);
    p('set angle_p_gain = %d\n', t.level);
end
end
