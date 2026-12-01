function S = sil_idx()
%SIL_IDX  Column numbers of the scenario input (scn) and of the logged signals of pursuit_sil.slx.
%   scn: time-varying pilot, scene and fault inputs, one column each (the From Workspace matrix has time first).
S.n_scn = 37;
S.arm = 1; S.ovr = 2; S.stick = 3:6;                 % pilot: AUX1, AUX2, AETR microseconds
S.px = 7; S.py = 8; S.hidden = 9; S.ph = 10;          % person: position (m), hidden, apparent height (m)
S.wind = 11:12;                                       % air velocity, north and east (m/s)
S.surf = 13;                                          % height of the surface under the aircraft (m)
S.r_fail = 14; S.r_stuck = 15; S.r_obj = 16;          % 3901-L0X range faults (review V-01)
S.flow_fail = 17;
S.reply_dead = 18; S.port_dead = 19; S.acc_uncal = 20;
S.ai_dead = 21; S.ai_frozen = 22; S.ai_cam = 23;      % MaixCAM: power cut, hung pipeline, frozen camera
S.front_dead = 24; S.rear_dead = 25;
S.script = 26:31;                                     % scripted source: on, roll, pitch, yaw rate, alt, flags
S.ambient = 32;                                       % ToF ambient, kcps/SPAD
S.probe = 33:36;                                      % probes added to the sticks Betaflight uses: AETR, microseconds
S.pspeed = 37;                                        % person's speed (m/s)

% the state vector the airframe block puts out
A.x = 1; A.y = 2; A.h = 3; A.vn = 4; A.ve = 5; A.vup = 6;
A.roll = 7; A.pitch = 8; A.yaw = 9;                   % rad; pitch + nose down (the link's sign), yaw + clockwise
A.p = 10; A.q = 11; A.r = 12;                         % rad/s; q + nose down
A.fx = 13; A.fy = 14; A.fz = 15;                      % specific force, body, m/s^2: x forward, y right, z up
A.contact = 16; A.vbx = 17; A.vby = 18; A.vbz = 19; A.Nf = 20;
S.A = A;

% logp: the 50 Hz plant log
L = struct();
L.t = 1; L.x = 2; L.y = 3; L.h = 4; L.vn = 5; L.ve = 6; L.vup = 7; L.roll = 8; L.pitch = 9; L.yaw = 10;
L.p = 11; L.q = 12; L.r = 13; L.fz = 14; L.contact = 15; L.vbx = 16; L.vby = 17; L.Nf = 18;
L.T = 19; L.u = 20; L.V = 21; L.I = 22; L.Q = 23; L.Vrep = 24;
L.px = 25; L.py = 26; L.hidden = 27; L.ph = 28; L.pspeed = 29;
L.thr_probe = 30; L.ch1 = 31; L.ch2 = 32; L.ch3 = 33; L.ch4 = 34;
L.n = 34;
S.L = L;
end
