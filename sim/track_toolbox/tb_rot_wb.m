function [Rwb, Rlb] = tb_rot_wb(psi_deg, pitch_nd_deg)
%TB_ROT_WB  World (north, east, down) from body (forward, right, down); pitch + nose down, no roll (geometry.py).
c = cosd(psi_deg);  s = sind(psi_deg);
cp = cosd(pitch_nd_deg);  sp = sind(pitch_nd_deg);
Rlb = [cp 0 -sp; 0 1 0; sp 0 cp];
Rwb = [c * cp, -s, -c * sp; s * cp, c, -s * sp; sp, 0, cp];
end
