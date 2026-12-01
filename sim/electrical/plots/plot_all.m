% PLOT_ALL  Draw the five electrical-margin charts into docs/record/fig/.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/electrical/plots/plot_all.m')"
%
% Reads sim/electrical/out/*.csv (run_all.sh). Design calculation only.
here = fileparts(mfilename('fullpath'));
addpath(here);
names = {'el_led_supply', 'el_led_edge', 'el_xiao_supply', 'el_uart', 'el_battery'};
for k = 1:numel(names)
    run(fullfile(here, [names{k} '.m']));
end
