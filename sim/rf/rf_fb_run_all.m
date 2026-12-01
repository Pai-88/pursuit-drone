% RF_FB_RUN_ALL  Final-build ELRS antenna study, in one MATLAB session, two compute threads.
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/rf/rf_fb_run_all.m')"
%   rf_fb_clearance  clearances from the r3 layout numbers (calc)
%   rf_fb_solve      checks, then the Antenna Toolbox solves (sim)
%   rf_fb_budget     the uplink budget on the solved gains (calc on sim gains)
%   rf_fb_figs       show / pattern / patternAzimuth / patternElevation figures
maxNumCompThreads(2);
addpath(fileparts(mfilename('fullpath')));
rf_fb_clearance();
rf_fb_solve();
rf_fb_budget();
rf_fb_figs();
