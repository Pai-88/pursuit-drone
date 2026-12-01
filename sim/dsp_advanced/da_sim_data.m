function D = da_sim_data()
%DA_SIM_DATA  Numbers the Simulink model reads from its model workspace.
here = fileparts(mfilename('fullpath'));
P = da_params();
s = load(fullfile(here, 'out', 'stage_3.mat'));
chip = 'ICM42688P'; ch = P.chip.(chip);
fs = ch.fs; Ts = 1 / fs;
X = da_noise_td(P, chip, 'T', 4, 'follow', 0);
N = X.N;
mk = @(c) stack(P, c, N, ch);
[cB, D.compare_name] = da_comparison(s.best, s.best_is_default);
Sd = mk(da_cfg_default()); Sb = mk(cB);
D.T = 4; D.Ts = Ts; D.step_t = 3; D.step_deg = 3;
D.white_var = N.nd^2 * fs / 2;
D.vib = X.line + X.frame;
D.sosD_g = Sd.g; D.sosD_d = Sd.d; D.sosB_g = Sb.g; D.sosB_d = Sb.d;
D.Kp = P.PTERM * P.pid_roll(1);
D.Ki = P.ITERM * P.pid_roll(2);
D.Kd = P.DTERM * P.pid_roll(3) * P.tpa(P.throttle);
D.dnum = [1 -1] / Ts;
D.level_gain = P.level_gain;
w = 2 * pi * P.level_pt3_hz * 1.961459177 * Ts; k = w / (w + 1);
D.pt3n = k^3; D.pt3d = conv(conv([1 k - 1], [1 k - 1]), [1 k - 1]);
D.td_steps = max(1, round((ch.hw_delay + Ts + P.t_esc) * fs));
D.to_motor = P.du_pct / 1000;
sysd = c2d(da_plant_ss(P, 'roll', P.tauT, 'free', 1, 'a') / 1000, Ts, 'zoh');
D.Ad = sysd.A; D.Bd = sysd.B; D.Cd = sysd.C; D.Dd = sysd.D;
end

function S = stack(P, c, N, ch)
c0 = c; c0.dyn_notch_count = 0;
S0 = da_stack(c0, ch.fs, ch.hw_fc, P.throttle, N.f1);
S = da_stack(c, ch.fs, ch.hw_fc, P.throttle, N.f1, da_dyn_place(c, N, S0));
end
