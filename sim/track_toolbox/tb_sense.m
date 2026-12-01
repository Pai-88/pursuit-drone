function [box, score, who, boxT, depth, zs, zm, zw] = tb_sense(Cw, Rwb, Rwc, p1, hdg1, h1, c1, p2, hdg2, h2, ...
    nedge, upd, nscore, useTof, Ot, rho, is5k, r90, u, nn, closest, h_sensor, pitch_hat)
%#codegen
%TB_SENSE  All the sensor models for one frame (compiled to MEX by tb_build; rebuild after changing tb_params).
[Ps, G] = coder.const(@feval, 'tb_sense_constants');
Q = [tb_person(Ps, p1, hdg1, h1, c1), tb_person(Ps, p2, hdg2, h2, 0)];
[box, score, who, boxT, depth] = tb_detect(Ps, Cw, Rwc, Q, nedge, upd, nscore);
zs = ones(G.nz, 1);  zm = zeros(G.nz, 1);  zw = zeros(G.nz, 1);
if useTof
    Z = tb_tof_frame(Ps, G, Ot, Rwb, Q, rho, is5k, r90, u, nn, closest);
    [zs, zm] = tb_zone_states(Ps, G, Z, h_sensor, pitch_hat, r90);
    zw = Z.who;
end
end
