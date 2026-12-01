% RUN_SIM_SIL  Redraw every deployment SIL figure into docs/record/fig/ (sim_sil_*.pdf and .png).
%
%   sim/deploy_sil/run_all.sh                                  (scenarios and sweeps: writes the CSVs)
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/sim/run_sim_sil.m')"
here = fileparts(mfilename('fullpath'));
addpath(here);
names = {'sim_sil_takeoff_hover', 'sim_sil_height_steps', 'sim_sil_seed_sweep', 'sim_sil_link_loss', ...
         'sim_sil_battery_landing', 'sim_sil_range_loss', 'sim_sil_range_loss_seed', 'sim_sil_handback', ...
         'sim_sil_surface_step', 'sim_sil_follow_standoff', 'sim_sil_follow_latency', 'sim_sil_position_hold'};
for k = 1:numel(names)
    run(fullfile(here, [names{k} '.m']));
end
