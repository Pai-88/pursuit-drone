%RF_TB_RUN_ALL  The whole study, in order, in one MATLAB session with no parallel pool.
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "addpath('sim/rf_toolbox'); rf_tb_run_all"
rf_tb_validate;      % mesh and solver checks
rf_tb_antenna;       % Antenna Toolbox method of moments: impedance, patterns, gain toward the pilot
rf_tb_cell_effect;   % what the cell does over 360 deg of heading
rf_tb_link(true);    % Communications Toolbox path-loss models, then ray tracing in the room and the hall
rf_tb_worst;         % the worst heading over 360 deg, with its ray tracing
rf_tb_sens;          % one input changed at a time
rf_tb_figs;          % docs/record/fig/rf_tb_*.pdf and .png
