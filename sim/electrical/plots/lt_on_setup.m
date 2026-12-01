function P = lt_on_setup()
%LT_ON_SETUP  Paths for the onboard-build charts (circuits 6 to 9); puts the house figure helpers on the path.
%   P.lt   sim/electrical/raw/lt   LTspice raw files and logs (run_onboard.sh)
%   P.ng   sim/electrical/raw/ng   ngspice raw files
%   P.log  sim/electrical/out      ngspice logs
%   P.fig  docs/record/fig
here   = fileparts(mfilename('fullpath'));
P.el   = fileparts(here);
P.root = fileparts(fileparts(P.el));
P.lt   = fullfile(P.el, 'raw', 'lt');
P.ng   = fullfile(P.el, 'raw', 'ng');
P.log  = fullfile(P.el, 'out');
P.fig  = fullfile(P.root, 'docs', 'record', 'fig');
addpath(fullfile(P.root, 'tools', 'figures'));
addpath(here);
end
