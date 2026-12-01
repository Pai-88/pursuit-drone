function [J, q] = da_td_J(P, c, seed, ref)
%DA_TD_J  Worst time-domain noise change against the default stack, dB: the worse of the P and D inputs over both
%   chips and all vibration cases. Called with ref empty it returns the rms table for that seed.
q = zeros(numel(P.chips) * numel(da_case_list()), 2);
i = 0;
for ch = P.chips
    for cs = da_case_list()
        i = i + 1;
        X = da_noise_td(P, ch{1}, 'seed', seed, cs{1}{:});
        Y = da_td_run(P, c, X);
        M = da_td_metrics(P, Y.yP, Y.yD, X.fs);
        q(i, :) = [M.rmsP M.rmsD];
    end
end
if isempty(ref), J = NaN; else, J = max(max(20 * log10(q ./ ref))); end
end
