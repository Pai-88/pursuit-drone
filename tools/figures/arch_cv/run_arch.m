% RUN_ARCH  Redraw the vision and machine-learning architecture figures of the PURSUIT-1 design record.
%
%   vision/.venv/bin/python tools/figures/arch_cv/stage_timing.py      (stage times, through Pipeline.process)
%   vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py       (config, ONNX files, latency budget)
%   ml/.venv/bin/python tools/figures/arch_cv/prep_facenet.py          (the face network trained here)
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/arch_cv/run_arch.m')"
%
% The Python steps write tools/figures/arch_cv/data/*.json; each script here reads them and writes
% docs/record/fig/<name>.pdf (vector) and .png (300 dpi). arch_cv_pipeline is a Simulink drawing printed by
% sim/simulink/lib/export_diagram.m; the others are MATLAB figures exported by tools/figures/record/rec_export.m.
% Notes, numbers and sources: docs/record/notes/vision_arch.md.
here = fileparts(mfilename('fullpath'));
addpath(here);
maxNumCompThreads(2);
names = {'arch_cv_pipeline', 'arch_cv_latency', 'arch_cv_lock', 'arch_ml_facenet', 'arch_ml_flight_models', ...
         'arch_ml_decision'};
for k = 1:numel(names)
    draw(fullfile(here, [names{k} '.m']));
end

function draw(script)
% One figure in its own workspace.
run(script);
end
