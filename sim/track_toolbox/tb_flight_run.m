function tb_flight_run(nrun)
%TB_FLIGHT_RUN  The results of record for the range rules as they now stand in vision/pursuit (FollowController and
%   rangefuse, config.py's values): the same 200 evaluation seeds at 45, 70 and 100 ms, the 200 follow-up seeds at 70 ms
%   and the 60 design seeds at 70 ms. out/mc/flight, flight4k, flight5k.
[tk, ~, ~] = tb_picked();
P = tb_params();
c = tb_config('x', tk, 'gated', 0.07);
cfgs = c([]);
for l = [0.045 0.070 0.100]
    cfgs(end + 1) = tb_config(sprintf('flight_%d', round(1000 * l)), tk, 'gated', l); %#ok<AGROW>
end
tb_mc('flight', cfgs, P.eval_seeds, nrun);
tb_mc('flight4k', tb_config('flight_70', tk, 'gated', 0.07), 4001:4200, nrun);
tb_mc('flight5k', tb_config('flight_70', tk, 'gated', 0.07), 5001:5060, nrun);
end
