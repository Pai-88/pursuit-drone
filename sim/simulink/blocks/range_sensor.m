function [mm, q] = range_sensor(h_lens, roll, pitch, surf, fail, stuck, obj, noise, rmin, rmax)
%RANGE_SENSOR  VL53L0X on the MATEK 3901-L0X: one 33 ms frame (sensor geometry and faults only).
%   h_lens   lens above the floor, m     roll, pitch  rad      surf  surface under the aircraft, m
%   fail     1: no reading               stuck 1: repeats its last value
%   obj      > 0: something at this distance under the lens, m (a strap tail, a hand, review V-01)
%   noise    m, one sample               rmin, rmax   rated range, m
% Below rmin the floor gives no reading (the sensor's rating); an object in the beam reports its own distance.
persistent held
if isempty(held), held = -1; end
d = max(h_lens - surf, 0) / max(cos(roll) * cos(pitch), 0.2);
mm = -1; q = 0;
if obj > 0
    mm = max(1, round((obj + noise) * 1000)); q = 255;
elseif d >= rmin && d <= rmax
    mm = max(0, round((d + noise) * 1000)); q = 255;
end
if fail > 0.5
    mm = -1; q = 0;
end
if stuck > 0.5 && held >= 0
    mm = held; q = 255;
elseif mm >= 0
    held = mm;
end
end
