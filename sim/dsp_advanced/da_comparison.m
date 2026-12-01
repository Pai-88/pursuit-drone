function [c, name] = da_comparison(best, isDefault)
%DA_COMPARISON  The stack shown beside the default. If no setting beat the default, the lowest-delay candidate from the
%   vibration study is shown instead, so the two branches differ. It is a comparison, not a recommendation.
if ~isDefault
    c = best; name = 'Proposed stack'; return
end
c = da_cfg_default();
c.dyn_notch_count = 1; c.dyn_notch_q = 500; c.dyn_notch_min_hz = 200; c.rpm_filter_harmonics = 2;
name = 'One narrow dynamic notch';
end
