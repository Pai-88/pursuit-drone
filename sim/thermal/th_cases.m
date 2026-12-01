function seg = th_cases(name)
%TH_CASES  Load schedule for a named case, as a struct array of segments.
%   seg(k).dur   duration, s
%   seg(k).I     cell current, A
%   seg(k).fly   true while the rotors run (outside convection, bay exchange,
%                board heat and status light all follow this flag)
%   seg(k).swap  true if a fresh cell at room temperature goes in at the start
%
%   Cases:
%     'hover'      7 A for 22 min
%     'manoeuvre'  8.4 A for 18 min
%     'bursts'     7 A for 22 min with ten 24 A bursts of 2 s, one every 2 min
%     'swap'       7 A for 22 min, 10 min on the ground with the warm cell left
%                  in place, fresh cell fitted, 7 A for 22 min
%   Every case ends with 10 min on the ground, cell unplugged and left in the
%   aircraft, to catch the soak into the PLA after the rotor inflow stops.

SOAK = 600;
mk = @(dur, I, fly, swap) struct('dur', dur, 'I', I, 'fly', fly, 'swap', swap);
switch name
    case 'hover'
        seg = [mk(22 * 60, 7.0, true, false), mk(SOAK, 0, false, false)];
    case 'manoeuvre'
        seg = [mk(18 * 60, 8.4, true, false), mk(SOAK, 0, false, false)];
    case 'bursts'
        seg = mk(0, 0, true, false); seg(1) = [];
        t = 0;
        for k = 1:10
            t_b = k * 120;                          % burst starts at 2, 4, ... 20 min
            seg(end + 1) = mk(t_b - t, 7.0, true, false); %#ok<AGROW>
            seg(end + 1) = mk(2, 24.0, true, false);      %#ok<AGROW>
            t = t_b + 2;
        end
        seg(end + 1) = mk(22 * 60 - t, 7.0, true, false);
        seg(end + 1) = mk(SOAK, 0, false, false);
    case 'swap'
        seg = [mk(22 * 60, 7.0, true, false), mk(600, 0, false, false), ...
               mk(22 * 60, 7.0, true, true),  mk(SOAK, 0, false, false)];
    otherwise
        error('th_cases:name', 'unknown case %s', name);
end
end
