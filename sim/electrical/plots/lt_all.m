% LT_ALL  Draw the five LTspice charts into docs/record/fig/ (lt_q1 to lt_q5).
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/electrical/plots/lt_all.m')"
%
% Reads sim/electrical/ltspice/out/*.csv (run_lt.py) and sim/electrical/out/*.csv (run_all.sh).
maxNumCompThreads(2);
lt_here = fileparts(mfilename('fullpath'));
addpath(lt_here);
lt_names = {'lt_q1', 'lt_q2', 'lt_q3', 'lt_q4', 'lt_q5'};
for lt_k = 1:numel(lt_names)
    run(fullfile(lt_here, [lt_names{lt_k} '.m']));
end
