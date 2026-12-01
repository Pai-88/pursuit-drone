function cal = ht_motor_cal(p)
%HT_MOTOR_CAL  Hover operating point of one motor and its drive, from the documented power.
%   cal = ht_motor_cal(p)
%   The electrical power into each motor drive at hover, p.Pe_hover (DEPLOY_CORE.md: 23.2 W for
%   four, lip duct, ESC included), is split with the motor equations at 25 C:
%     P_e = E I + I^2 R_loop + P_sw(I),   E = n / Kv
%   R_loop = winding + leads (R_mot), two socket pins with their joints, two conducting MOSFETs. The torque
%   current I then sets the mechanical power E I = P_shaft + P_nl, held for constant thrust;
%   at another air density the shaft power scales as (rho_ref / rho)^0.5 and the speed as
%   (rho_ref / rho)^0.5 (momentum theory at fixed thrust). c_p is the prop law P = c_p n^3.
n = p.n_hover_rpm; E = n / p.Kv; V = 3.6;
R = p.R_mot + 2 * p.R_conn + 2 * p.R_ds;            % at 20 to 25 C
Psw = @(I) ht_psw(p, V, I);
I = 3;
for it = 1:50
    I = (-E + sqrt(E^2 + 4 * R * (p.Pe_hover - Psw(I)))) / (2 * R);
end
cal.I_h = I; cal.E_h = E; cal.n_h = n;
cal.Pmech_h = E * I;
cal.Pshaft_h = cal.Pmech_h - p.Pnl_hover;
cal.c_p = cal.Pshaft_h / n^3;                         % W per rpm^3
cal.R_loop25 = R;
cal.Psw_h = Psw(I);
T_hover = p.mass_g / 4 * 9.80665e-3;
A = pi * (50.8e-3 / 2)^2;
cal.P_ideal = T_hover^1.5 / sqrt(2 * p.rho_ref * A);  % open-rotor induced power, W
cal.FM = cal.P_ideal / cal.Pshaft_h;                  % implied figure of merit (check)
end
