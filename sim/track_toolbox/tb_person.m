function Q = tb_person(P, xy, hdg_deg, h0, c)
%#codegen
%TB_PERSON  A person as three stacked oriented boxes (legs, torso, head); c is the crouch fraction 0 to 1.
H = P.people;
hn = h0 * (1 - (1 - H.crouch_h) * c);
wt = H.w_torso + (H.crouch_w - H.w_torso) * c;
wl = H.w_legs + (H.crouch_w - H.w_legs) * c;
dp = H.depth + (H.crouch_d - H.depth) * c;
Q.xy = xy;  Q.c = cosd(hdg_deg);  Q.s = sind(hdg_deg);
%        z low (height)     z high      half depth   half width
Q.part = [0,               H.f_legs * hn, dp / 2, wl / 2;
          H.f_legs * hn,   H.f_neck * hn, dp / 2, wt / 2;
          H.f_neck * hn,   hn,            0.10,   H.w_head / 2];
Q.h = hn;  Q.hw = max(wt, wl) / 2;  Q.hd = dp / 2;
end
