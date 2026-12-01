function R = tb_rot_bc(tilt_deg)
%TB_ROT_BC  Columns are the camera axes in the body frame (geometry.py _R_body_cam): camera tilted up by tilt_deg.
c = cosd(tilt_deg);  s = sind(tilt_deg);
R = [0 s c; 1 0 0; 0 c -s];
end
