function [Q, S] = da_eval_cfg(P, c, N)
%DA_EVAL_CFG  Spectrum-model noise of one class A setting, dynamic notches on the peaks they would track.
ch = P.chip.(N.chip);
c0 = c; c0.dyn_notch_count = 0;
S0 = da_stack(c0, ch.fs, ch.hw_fc, P.throttle, N.f1);
hz = da_dyn_place(c, N, S0);
S = da_stack(c, ch.fs, ch.hw_fc, P.throttle, N.f1, hz);
Q = da_score_freq(P, N, S);
Q.dyn_hz = hz;
end
