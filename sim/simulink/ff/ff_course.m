function C = ff_course(id)
%FF_COURSE  The frozen courses of COURSES.md: horizon, standoff and the person's path, 50 Hz.
C = struct('id', id, 'T', 72, 't0', 10, 't1', 70, 'stand', 3, 'a_up', 1.5, 'a_dn', 1.5, 'stop_at', NaN, 'v', 0, ...
    'seg', zeros(0, 3), 'wn', NaN, 'wt', 8, 'rear', 0, 'mark', 1, 'turn', zeros(0, 3));
C.wall = -Inf; C.refl = NaN;
j = strfind(id, '_'); if ~isempty(j)                  % RESULTS_rear.md: room behind, E empty, A wall 1.0 m, B wall 1.5 m
    C.wall = -struct('E', Inf, 'A', 1.0, 'B', 1.5).(id(j + 1)); id = id(1:j - 1);
end
if id(1) == 'q', C.T = 40; C.t0 = 10; C.t1 = 40; C.refl = 0.40; C.mark = 0; C.wt = 3; return, end
if id(1) == 'z', C.T = 30; C.t0 = 10; C.t1 = 30; C.refl = 0.17; C.mark = 0; return, end
p = id;
if startsWith(id, 'wa'), C.wn = 0.30; C.wt = 3; C.rear = endsWith(id, 'R'); p = 'a';
elseif startsWith(id, 'w')                             % w15, w30, with R: rear sensor
    C.wn = str2double(id(2:3)) / 100; C.rear = endsWith(id, 'R'); C.T = 48; C.t1 = 48; return
end
switch p
    case 'a',   C.seg = [15 35 1.2; 43 53 1.2]; C.turn = [43 43 90];
    case {'b10', 'b15'}
        v = str2double(p(2:3)) / 10;
        C.seg = [15 39 v; 46 58 v]; C.turn = [27 29 90];
    case 't1',  C.seg = [15 28 1.1; 34 46 1.35; 54 64 0.8]; C.turn = [34 34 -60; 54 54 60];
    case 't2',  C.seg = [15 26 2.0]; C.T = 42; C.t1 = 42; C.a_up = 2; C.a_dn = 2.5; C.mark = 0; C.stop_at = 26;
    case {'c3', 'c5'}, C.seg = [15 27 2.5]; C.T = 45; C.t1 = 45; C.a_up = 2; C.a_dn = 4; C.mark = 0; C.stop_at = 27;
    case {'d3', 'd5'}, C.seg = [15 23 4.0]; C.T = 45; C.t1 = 45; C.a_up = 2; C.a_dn = 4; C.mark = 0; C.stop_at = 23;
    otherwise, error('course %s', id);
end
if any(p(1) == 'cd'), C.stand = str2double(p(2)); C.v = C.seg(1, 3); end
end
