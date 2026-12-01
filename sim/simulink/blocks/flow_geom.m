function [fx, fy, ok] = flow_geom(vb, p, q_proj, h_lens, surf, roll, pitch, rmin, rmax, r, arm)
%FLOW_GEOM  PMW3901 on the 3901-L0X: image motion in rad/s from the body velocity and rates (sensor geometry).
%   vb      body velocity of the CG [forward; right; down], m/s
%   p       roll rate, rad/s (+ right wing down)     q_proj  pitch rate, rad/s (+ nose down)
%   r       yaw rate, rad/s (+ nose right)           arm     lens from the CG [forward; right; down], m
%   The lens moves at vb + w x arm (rigid body about its CG): a yaw rate r moves a lens ahead of the CG sideways at
%   r x arm(1). Image rate = translation of the lens across the optical axis / distance along it + body rate (the
%   firmware removes the roll and pitch rates again in FlowVelocity::update; nothing removes the lever-arm term).
w = [p; -q_proj; r];                                   % body rates, aerospace sign (q + nose up)
vl = vb(:) + cross(w, arm(:));
d = max(h_lens - surf, 1e-3);
inv_d = cos(roll) * cos(pitch) / d;
fx = vl(1) * inv_d + q_proj;
fy = vl(2) * inv_d - p;
ok = double(d >= rmin && d <= rmax);
end
