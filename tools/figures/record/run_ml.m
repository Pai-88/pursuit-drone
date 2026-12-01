% RUN_ML  Redraw the vision and machine-learning charts of the PURSUIT-1 design record in docs/record/fig/.
%
%   ml/.venv/bin/python tools/figures/record/prep_ml.py                 (training run, pairs, gallery, VIS-001)
%   vision/.venv/bin/python tools/figures/record/prep_degradation.py    (reruns vision/tools/degradation_sweep.py)
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/record/run_ml.m')"
%
% The two Python steps write docs/record/fig/data/<name>.csv and docs/record/fig/<name>.json (the source of every
% number drawn); each ml_*.m here reads its CSV and writes docs/record/fig/<name>.pdf (vector) and .png (300 dpi).
% The display frames cv_hud_*.png are not charts: tools/figures/record/cv_frames.py renders them with the ground
% station's own drawing code.
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));                                % tools/figures: the pf_ helpers
old = cd(here);
c = onCleanup(@() cd(old));

names = {'ml_training_curves', 'ml_confusion', 'ml_roc_det', 'ml_split', 'ml_threshold', 'ml_far', ...
         'ml_ablations', 'ml_degradation'};
data = fullfile(pf_root(), 'docs', 'record', 'fig', 'data');
for k = 1:numel(names)
    if isfile(fullfile(data, [names{k} '.csv']))
        draw(fullfile(here, [names{k} '.m']));
    else
        fprintf(2, 'not drawn: %s has no data file; run the Python step named above.\n', names{k});
    end
end

function draw(script)
% One chart in its own workspace.
run(script);
end
