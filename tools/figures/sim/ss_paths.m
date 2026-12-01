function P = ss_paths()
%SS_PATHS  Folders used by the deployment SIL figures, and the house helpers on the path.
%   P.root  repository root          P.data  sim/deploy_sil/out (the CSVs the scenarios write)
%   P.fig   docs/record/fig (output)
here = fileparts(mfilename('fullpath'));
addpath(fileparts(here));                      % tools/figures: pf_style, pf_axes, pf_endlabels, ...
P.root = fileparts(fileparts(fileparts(here)));
P.data = fullfile(P.root, 'sim', 'deploy_sil', 'out');
P.fig  = fullfile(P.root, 'docs', 'record', 'fig');
if ~exist(P.fig, 'dir'), mkdir(P.fig); end
end
