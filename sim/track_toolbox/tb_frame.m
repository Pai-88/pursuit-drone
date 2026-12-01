function [msg, lg, vah, zw] = tb_frame(x, t, p1, hdg1, h1, c1, p2, hdg2, h2, nedge, upd, nscore, dhdg, datt, dhgt, ...
    dflow, fscale, age, useTof, rho, is5k, r90, u, nn, closest)
%#codegen
%TB_FRAME  One frame of the simulated world for one run: truth, telemetry and the sensor message to the runner.
%   x = [px py psi v theta pxh pyh]. msg is the runner's STEP message. lg = [range bearing range-to-second-person].
[Ps, ~] = coder.const(@feval, 'tb_sense_constants');
C = Ps.cam;  T = Ps.tof;
px = x(1);  py = x(2);  psi = x(3);  v = x(4);  th = x(5);
[Rwb, ~] = tb_rot_wb(psi, th);
Rwc = Rwb * tb_rot_bc(C.tilt_deg);
lg = [hypot(p1(1) - px, p1(2) - py), atan2d(p1(2) - py, p1(1) - px), hypot(p2(1) - px, p2(2) - py)];

% telemetry at the exposure
psih = psi + dhdg;
thh = th + datt;
hh = C.height + dhgt;
fv = v * (1 + fscale);
vah = [fv * cosd(psih) + dflow(1), fv * sind(psih) + dflow(2)];

[box, score, who, boxT, depth, zs, zm, zw] = tb_sense([px, py, -C.height], Rwb, Rwc, p1, hdg1, h1, c1, p2, hdg2, h2, ...
    nedge, upd, nscore, useTof, [px, py, -(C.height - T.below_cam)], rho, is5k, r90, u, nn, closest, ...
    hh - T.below_cam, thh);
for i = 1:2
    if ~isfinite(depth(i)), depth(i) = 1e3; end
end

% can a face be read: the person turned within the quality gate's 65 deg of the camera
a1 = atan2d(py - p1(2), px - p1(1));
a2 = atan2d(py - p2(2), px - p2(1));
face = [double(abs(mod(hdg1 - a1 + 180, 360) - 180) <= 65), double(abs(mod(hdg2 - a2 + 180, 360) - 180) <= 65)];
dm = [box, score, who]';
msg = [2, t, psih, thh, hh, age, x(6), x(7), vah, size(box, 1), dm(:)', reshape(boxT', 1, 8), depth(:)', face, zs(:)', zm(:)'];
end
