function P = lt_setup()
%LT_SETUP  Paths for the LTspice charts; puts the house figure helpers on the path.
%   P.out  sim/electrical/ltspice/out (CSV written by run_lt.py)
%   P.ng   sim/electrical/out (ngspice CSV written by run_all.sh)
%   P.fig  docs/record/fig
here   = fileparts(mfilename('fullpath'));
P.root = fileparts(fileparts(fileparts(here)));
P.out  = fullfile(fileparts(here), 'ltspice', 'out');
P.ng   = fullfile(fileparts(here), 'out');
P.fig  = fullfile(P.root, 'docs', 'record', 'fig');
addpath(fullfile(P.root, 'tools', 'figures'));
addpath(here);
if ~exist(P.fig, 'dir'), mkdir(P.fig); end
end
