% LT_ONBOARD_ALL  Draw the four onboard-build charts into docs/record/fig/ (lt_q6 to lt_q9) from the raw files of
% both simulators, and rebuild sim/electrical/out/onboard_compare.csv (every number compared between them).
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/electrical/plots/lt_onboard_all.m')"
%
% Reads sim/electrical/raw/lt/*.raw and *.log (LTspice) and sim/electrical/raw/ng/*.raw (ngspice), written by
% sim/electrical/run_onboard.sh. Design calculation only: nothing here is a measurement.
maxNumCompThreads(2);
lt_on_here = fileparts(mfilename('fullpath'));
addpath(lt_on_here);
lt_on_P = lt_on_setup();
lt_on_csv = fullfile(lt_on_P.log, 'onboard_compare.csv');
if exist(lt_on_csv, 'file'), delete(lt_on_csv); end
lt_on_names = {'lt_q6', 'lt_q7', 'lt_q8', 'lt_q9'};
for lt_on_k = 1:numel(lt_on_names)
    % each chart script runs in this workspace: clear what the previous one left, so no variable of it can shadow
    % a function the next one calls
    clearvars('-except', 'lt_on_here', 'lt_on_P', 'lt_on_csv', 'lt_on_names', 'lt_on_k');
    run(fullfile(lt_on_here, [lt_on_names{lt_on_k} '.m']));
end
