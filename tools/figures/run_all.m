% RUN_ALL  Redraw every PURSUIT-1 document figure in docs/media/.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/run_all.m')"
%
% Each figure reads the CSV its Python script wrote next to it (see the
% header of each .m file for which script). The block diagram has no data.
here = fileparts(mfilename('fullpath'));
old = cd(here);
c = onCleanup(@() cd(old));
names = {'lag_stability', 'ml_training', 'ml_evaluation', 'ml_decisions', ...
         'training_curves', 'verification_bench', 'verification_roc', ...
         'system_block'};
for k = 1:numel(names)
    if exist(fullfile(here, [names{k} '.m']), 'file')
        run(fullfile(here, [names{k} '.m']));
    end
end
