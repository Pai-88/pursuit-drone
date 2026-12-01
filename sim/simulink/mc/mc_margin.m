function [mg, req] = mc_margin(id, r)
%MC_MARGIN  Signed normalised margin of the case's binding criterion (0 = limit, 1 = full limit to spare, NaN = event
%   never happened, so there is nothing to measure), and the result against the corrected criterion (RESULTS_mc.md
%   section 1; NaN where the original stands). The original pass flag is r.pass and is never altered.
req = NaN; mg = NaN;
p = regexprep(id, '_(go|b)$', '');
switch p
    case 's01_gate3', mg = min((0.1 - r.hold_max_err) / 0.1, (1.0 - r.peak_z) / 1.0);
    case {'s04_link_050cm', 's04_link_100cm'}
        land = r.hold_after + r.hold_s;                % landing starts this long after the last command
        req = ~isnan(r.hold_after) && r.hold_after <= 0.23 && abs(land - 2.4) <= 0.06 && r.end_mode == 4 && r.touchdown_speed < 1.0;
        mg = min([(0.23 - r.hold_after) / 0.23, (0.06 - abs(land - 2.4)) / 0.06, 1 - r.touchdown_speed]);
    case 's05_dropout', mg = (0.15 - r.max_dev) / 0.15; req = r.pass && r.max_dev <= 0.1;
    case {'s06_failsafe_flow', 's06_failsafe_noflow'}
        want = 10; if contains(p, 'noflow'), want = 3; end
        mg = min((0.1 - abs(r.hold_s - want)) / 0.1, 1 - r.touchdown_speed);
    case {'s08_range_050cm', 's08_range_100cm'}
        mg = min((4.43 - r.touchdown_speed) / 4.43, (r.z_before + 0.15 - r.peak_after) / 0.15);
    case 's10_surface', mg = min(0.95 - r.peak_on, 0.95 - r.peak_off) / 0.15;
    case 's11_follow', mg = min((r.frac_inside - 0.9) / 0.9, (r.range_min - 2.0) / 2.0);
    case {'s12_draft', 's12_fast', 's12_fastclr', 's12_entry'}
        mg = min([(0.1 - abs(r.hold_s - 10)) / 0.1, (8.05 - r.lean_max_deg) / 8.05, (0.1 - r.speed_last3) / 0.1]);
    case 's13_walkat_norear', mg = min((0.5 - r.forward_inside_15) / 0.5, (r.wall_clear_min - 0.35) / 0.35);
    case 's14_charge', mg = (r.wall_clear_min - 0.35) / 0.35;
    case 's15_frozen_pipe', mg = (0.23 - r.hold_after) / 0.23;
    case {'s17_range_frozen', 's17_range_12cm'}, mg = min((0.3 - r.rise) / 0.3, (1.5 - r.left_follow_after) / 1.5);
    case 's18_front_dead', mg = (0.42 - r.v_forward_max) / 0.42;
    case 's19_trim_draft', mg = min(0.1 - r.ve_trim_end, 0.1 - r.ve_draft) / 0.1;
    case 's20_crouch', mg = (r.range_min - 2.0) / 2.0;
end
if any(structfun(@(x) isnumeric(x) && isscalar(x) && isnan(x), r)) && isnan(mg), mg = NaN; end
end
