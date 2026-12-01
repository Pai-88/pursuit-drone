function P = el_setup()
%EL_SETUP  Paths for the electrical-margin charts; puts the house figure helpers on the path.
%   P.out  sim/electrical/out (CSV written by run_all.sh)
%   P.fig  docs/record/fig
here   = fileparts(mfilename('fullpath'));
P.root = fileparts(fileparts(fileparts(here)));
P.out  = fullfile(fileparts(here), 'out');
P.fig  = fullfile(P.root, 'docs', 'record', 'fig');
addpath(fullfile(P.root, 'tools', 'figures'));
if ~exist(P.fig, 'dir'), mkdir(P.fig); end
end
