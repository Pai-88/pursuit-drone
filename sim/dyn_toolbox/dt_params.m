function P = dt_params(A)
%DT_PARAMS  Operating point and rate-loop inputs for the filter study, each with its source.
%   A from dt_mass_props. Thrust per motor at hover from the CAD mass; rotor speed scaled from the nominal of the
%   thermal study (docs/record/notes/heat.md section 3: 25,500 rpm, 21,500 to 31,000, at 27.55 g) with speed as the
%   square root of thrust.
P.mass_g = A.mass_g;
P.T_hover_g = A.mass_g / 4;                       % (calc)
P.T_ref_g = 27.55;                                % (spec) heat.md
P.rpm_ref = [21500 25500 31000];                  % (est) heat.md, low, nominal, high
P.rpm_32g = P.rpm_ref(2) * sqrt(32.0 / P.T_ref_g);        % MOTOR_TEST.md hover target (calc)
P.rpm_hover = P.rpm_ref * sqrt(P.T_hover_g / P.T_ref_g);  % at the CAD mass (calc)
P.f1_hz = P.rpm_hover / 60;                       % 1/rev: low, nominal, high
P.f2_hz = 2 * P.f1_hz;                            % 2/rev, blade pass of a two-blade prop
P.f3_hz = 3 * P.f1_hz;
P.dyn_idle_rpm = 6600;                            % (spec) dyn_idle_min_rpm 66, betaflight_matrix1s.txt
P.f_idle_hz = P.dyn_idle_rpm / 60;

% thrust against motor output u, 3.7 V (docs/record/notes/sil.md section 1)
P.curve_a = [107 0 0];                            % g, 107 u^2 (est)
P.curve_b = [14 93 0];                            % g, through the vendor points 50 g and 107 g (spec)
P.u_low = 0.055;                                  % motor_idle 550 (spec)
P.u_high = 0.70;                                  % motor_output_limit 70 (spec)
P.du_dmix = P.u_high - P.u_low;                   % motor output per unit of mixer output (calc)
for c = 'ab'
    k = P.(['curve_' c]);
    r = roots([k(1) k(2) -P.T_hover_g]);
    u = r(r > 0 & r < 1);
    P.(['u_hover_' c]) = u;
    P.(['thr_hover_' c]) = (u - P.u_low) / P.du_dmix;
    P.(['dTdu_N_' c]) = polyval(polyder(k), u) * 9.80665e-3;
end

% Betaflight 2026.6.2 rate-loop gains (flight/pid.h), default profile
P.pid.roll = [45 80 30];
P.pid.pitch = [47 84 34];
P.pid.yaw = [45 80 0];
P.Kp_scale = 0.032029; P.Ki_scale = 0.244381; P.Kd_scale = 0.000529; P.mixer_scale = 1000;
P.tpa = @(T) 1 - max(T - 0.35, 0) * (0.65 / 0.65);   % D only, tpa_rate 65, breakpoint 1350 (spec)

% aircraft
P.I_kg_m2 = A.I_g_mm2 * 1e-9;                     % (calc) dt_mass_props
P.arm_m = 40.305e-3;                              % (spec) motor axes
P.QT_m = 1.5e-3 / 0.270;                          % reaction torque per thrust (est) drop_fatigue.md section 2
P.tau_motor = [0.030 0.040 0.060];                % s, thrust lag (est) sil.md, nominal 40 ms
P.zeta = 0.02;                                    % modal damping (est) drop_fatigue.md, 0.01 to 0.04
P.dshot_s = 16 / 300e3;                           % DShot300 frame (calc)
end
