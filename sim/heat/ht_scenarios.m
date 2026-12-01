function SC = ht_scenarios(names)
%HT_SCENARIOS  Load schedules of the heat study, as segments of constant conditions.
%   SC = ht_scenarios()            all scenarios
%   SC = ht_scenarios({'bench'})   the named ones
%   Each scenario: name, label (plain words for charts), mult (motor groups), Q0 (mAh drawn at
%   the start), seg (segments: dur s, until '' or 'landing', air 'fly' | 'idle' | 'still',
%   ground, Tamb_C, vtx, motor(g).mode / d / f_on, maxstep s, dt_out s).
%   Flights end at the companion's landing threshold, 3.15 V at the board (DEPLOY_CORE.md 4).
%   Locked rotor (DEPLOY_CORE.md 8, betaflight_matrix1s.txt): after the crash the companion
%   sinks 1.5 s and ramps to zero in 0.8 s (range lost when tipped past 30 deg), then GROUNDED
%   at zero throttle; Betaflight stays armed (switch arming, no auto disarm, AIRMODE off, PID
%   active at minimum throttle) until the pilot disarms; Bluejay 0.19.2 restarts the stalled
%   motor every 100 ms and drives it at the startup limit (25/255 of full) or, with the
%   limit ignored as its 0.21.0 notes say of earlier builds, at the demand (up to the 70 % cap).
if nargin < 1, names = {}; end
SC = struct('name', {}, 'label', {}, 'mult', {}, 'Q0', {}, 'seg', {});
off = mot('off'); hov = mot('hover'); idl = mot('idle');

SC(end + 1) = sc('bench', 'bench, props off, still air', 4, ...
    seg(3600, '', 'still', true, 25, true, {off}, 30, 10));
SC(end + 1) = sc('idle', 'armed idle on the floor', 4, ...
    [seg(120, '', 'still', true, 25, true, {off}, 10, 2), seg(600, '', 'idle', true, 25, true, {idl}, 10, 2)]);
for Ta = [0 20 35]
    SC(end + 1) = sc(sprintf('hover%d', Ta), sprintf('hover at %d C', Ta), 4, flight_soak(Ta, 1800)); %#ok<AGROW>
end
SC(end + 1) = sc('soak25', 'flight and 30 min powered soak, 25 C', 4, flight_soak(25, 1800));
% repeated 24 A bursts: 2 s at the output limit every 10 s from minute 8 to minute 13 (30)
b = seg(480, '', 'fly', false, 25, true, {hov}, 2, 2);
for k = 1:30
    b = [b, seg(2, '', 'fly', false, 25, true, {mot('burst')}, 0.05, 0.05), ...
            seg(8, '', 'fly', false, 25, true, {hov}, 0.5, 0.25)]; %#ok<AGROW>
end
b = [b, seg(1800, 'landing', 'fly', false, 25, true, {hov}, 2, 2), ...
        seg(600, '', 'still', true, 25, true, {off}, 10, 5)];
SC(end + 1) = sc('bursts', 'repeated 24 A bursts', 4, b);
% ten 2 s bursts, one every 2 min (the schedule of sim/thermal)
b = seg(0, '', 'fly', false, 25, true, {hov}, 2, 2); b(1) = []; t = 0;
for k = 1:10
    b = [b, seg(120 * k - t, '', 'fly', false, 25, true, {hov}, 2, 2), ...
            seg(2, '', 'fly', false, 25, true, {mot('burst')}, 0.05, 0.05)]; %#ok<AGROW>
    t = 120 * k + 2;
end
b = [b, seg(1800, 'landing', 'fly', false, 25, true, {hov}, 2, 2), ...
        seg(600, '', 'still', true, 25, true, {off}, 10, 5)];
SC(end + 1) = sc('bursts10', 'ten 24 A bursts, one every 2 min', 4, b);
% locked rotor: motor 1 jammed at minute 10 of a hover; groups [1 3]. Recovery 2.3 s, then
% GROUNDED on the floor at zero throttle with the PID still acting, 120 s with no disarm.
lk = {'locked_cap', 'locked rotor, start limit working', 0.10, 0.10, 900;
      'locked30',   'locked rotor, limit ignored, 30 % on the floor', 0.70, 0.30, 120;
      'locked70',   'locked rotor, limit ignored, 70 % on the floor', 0.70, 0.70, 120};
for k = 1:size(lk, 1)
    s = [seg(600, '', 'fly', false, 25, true, {hov, hov}, 2, 2), ...
         seg(2.3, '', 'fly', false, 25, true, {mot('locked', lk{k, 3}), hov}, 0.01, 0.02), ...
         seg(lk{k, 5}, '', 'idle', true, 25, true, {mot('locked', lk{k, 4}), idl}, 0.05, 0.1)];
    SC(end + 1) = sc(lk{k, 1}, lk{k, 2}, [1 3], s); %#ok<AGROW>
end
% the worst of those with the pilot's disarm 5 s after the crash, then 10 min on the floor powered
s = [seg(600, '', 'fly', false, 25, true, {hov, hov}, 2, 2), ...
     seg(2.3, '', 'fly', false, 25, true, {mot('locked', 0.70), hov}, 0.01, 0.02), ...
     seg(2.7, '', 'idle', true, 25, true, {mot('locked', 0.70), idl}, 0.02, 0.05), ...
     seg(600, '', 'still', true, 25, true, {off, off}, 2, 1)];
SC(end + 1) = sc('locked70d5', 'locked rotor, disarmed after 5 s', [1 3], s);
% vendor check: one motor at the GF2015 full-throttle point (10.8 A, 3.7 V) for 3 s [M1]
SC(end + 1) = sc('vendor', 'vendor full-throttle point, 3 s', 4, ...
    seg(3, '', 'fly', false, 25, true, {struct('mode', 'fixed', 'd', 0, 'f_on', 0, 'I', 10.8, 'n', 44300)}, 0.01, 0.01));
if ~isempty(names)
    SC = SC(ismember({SC.name}, names));
end
end

function s = flight_soak(Ta, tsoak)
s = [seg(1800, 'landing', 'fly', false, Ta, true, {mot('hover')}, 2, 2), ...
     seg(tsoak, '', 'still', true, Ta, true, {mot('off')}, 10, 5)];
end

function m = mot(mode, d)
if nargin < 2, d = 0; end
m = struct('mode', mode, 'd', d, 'f_on', 0.9, 'I', 0, 'n', 0);
end

function s = seg(dur, until, air, ground, Ta, vtx, motors, maxstep, dt_out)
s = struct('dur', dur, 'until', until, 'air', air, 'ground', ground, 'Tamb_C', Ta, 'vtx', vtx, ...
           'motor', [motors{:}], 'maxstep', maxstep, 'dt_out', dt_out, 'Tjump', false);
end

function c = sc(name, label, mult, seg)
c = struct('name', name, 'label', label, 'mult', mult, 'Q0', 0, 'seg', seg);
end
