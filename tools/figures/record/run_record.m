% RUN_RECORD  Redraw every chart of the PURSUIT-1 design record in docs/record/fig/.
%
%   /Applications/MATLAB_R2026a.app/bin/matlab -batch "run('tools/figures/record/run_record.m')"
%
% Two steps, both run from here:
%   1. python3 prep_record.py reads the repository's result files and documents and writes, per chart, one CSV to
%      docs/record/fig/data/ and one JSON to docs/record/fig/ that names the source file and key of every number
%      drawn. It is run again on every redraw, so an edited document cannot leave a stale chart behind. A chart
%      whose sources no longer agree loses its CSV and is not drawn.
%   2. Each chart_*.m reads its CSV and writes docs/record/fig/<name>.pdf (vector) and <name>.png (300 dpi).
% The numbers come from the Python side; MATLAB only draws them. Shared plotting helpers are the pf_*.m files one
% folder up and the rec_*.m files here.
%
% PURSUIT-1 is a design. Nothing is built or measured, so every chart is an estimate or a simulation result and
% says so on an axis or in a note.
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));                                % tools/figures: the pf_ helpers
old = cd(here);
c = onCleanup(@() cd(old));

[status, out] = system(sprintf('python3 "%s" 2>&1', fullfile(here, 'prep_record.py')));
fprintf('%s', out);
if status == 1
    fprintf(2, 'prep_record.py could not write every chart: the ones it names above are not drawn.\n');
elseif status ~= 0
    fprintf(2, ['prep_record.py did not run (status %d). Drawing from the CSVs already in docs/record/fig/data, ' ...
                'which may be older than their sources.\n'], status);
end

names = {'chart_endurance_mass', 'chart_power_budget', 'chart_guard_study', 'chart_motor_points', ...
         'chart_tip_clearance', 'chart_modes', 'chart_cfd_validation'};
data = fullfile(pf_root(), 'docs', 'record', 'fig', 'data');
for k = 1:numel(names)
    if isfile(fullfile(data, [names{k} '.csv']))
        draw(fullfile(here, [names{k} '.m']));
    else
        fprintf(2, 'not drawn: %s has no data file. Any %s.pdf or .png in docs/record/fig is from an earlier run.\n', ...
                names{k}, names{k});
    end
end

function draw(script)
% One chart in its own workspace, so a chart script cannot disturb the loop above.
run(script);
end
