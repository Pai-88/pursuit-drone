function NS = da_cases(P)
%DA_CASES  Spectrum noise models for the search: both chips, modes +/-15 %, loose cell, rotor speed low and high.
NS = {};
for ch = P.chips
    for q = da_case_list()
        NS{end + 1} = da_noise_model(P, ch{1}, q{1}{:}); %#ok<AGROW>
    end
end
end
