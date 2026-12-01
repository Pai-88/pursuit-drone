function [tw, ts] = mc_times(id)
%MC_TIMES  When the random draft starts (tw) and when the case's own stimulus starts (ts; airborne check), s.
%   Scripted cases hold no horizontal position in FOLLOW (the script asks zero tilt), so a draft from take-off would move
%   the aircraft off the stated geometry before the test: it starts at the stimulus instead, as s12_draft's own does.
switch id(1:3)
    case 's01', tw = 3; ts = 8;
    case {'s04', 's05', 's08', 's17', 's18'}, tw = 20; ts = 19.9;
    case 's14', tw = 18; ts = 17.9;
    case 's12', tw = 18; ts = 17.9;
        if contains(id, 'draft'), tw = 1e9; end         % its own 0.3 m/s draft is the stimulus
    case 's13', tw = 3; ts = 21.9;
    case 's06', tw = 3; ts = 21.9;
    case 's11', tw = 3; ts = 14.9;
    otherwise, tw = 3; ts = 8;
end
end
