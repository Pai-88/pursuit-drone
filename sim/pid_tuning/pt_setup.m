function S = pt_setup()
%PT_SETUP  Paths and shared inputs of the PID tuning study. Reads sim/dsp_advanced and sim/dyn_toolbox; writes neither.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(here);
addpath(fullfile(root, 'sim', 'dsp_advanced'));        % da_plant, da_loop, da_margin, da_stack, noise model
addpath(fullfile(root, 'sim', 'dyn_toolbox'));         % dt_mass_props
S.here = here;
S.root = root;
S.out = fullfile(here, 'out');
if ~exist(S.out, 'dir'), mkdir(S.out); end
S.fig = fullfile(root, 'docs', 'record', 'fig');
S.P = da_params();
S.cfg = da_cfg_default();                              % default filters are kept
% Betaflight 2026.6.2 facts used by this study, each read from the source at that tag
S.bf.PTERM = 0.032029;  S.bf.ITERM = 0.244381;  S.bf.DTERM = 0.000529;  S.bf.FF = 0.013754;   % flight/pid.h
S.bf.mixer_scale = 1000;  S.bf.pidsum = 500;  S.bf.pidsum_yaw = 400;  S.bf.gain_max = 250;     % flight/pid.h
S.bf.def.roll = [45 80 30];  S.bf.def.pitch = [47 84 34];  S.bf.def.yaw = [45 80 0];          % flight/pid.h
S.bf.def.dmax = [40 46];  S.bf.def.level = 50;  S.bf.def.level_ff = 50;                       % flight/pid.h, pid.c
S.bf.def.tpa_rate = 65;  S.bf.def.tpa_bp = 1350;  S.bf.def.tpa_mode = 'D';                    % flight/pid.c
S.bf.def.ff = [120 125 120];  S.bf.def.ff_boost = 15;  S.bf.def.dmax_gain = 0;  S.bf.def.dmax_adv = 35;
S.bf.iterm_relax_hz = 15;  S.bf.iterm_relax_thr = 40;                                         % flight/pid.h
S.bf.attitude_hz = 50;  S.bf.dmax_lp_hz = 35;  S.bf.dmax_range_hz = 85;  S.bf.dmax_factor = 8e-5;  % flight/pid_init.c
S.bf.idle = 0.055;  S.bf.out_lim = 0.70;                                                      % CLI file
end
