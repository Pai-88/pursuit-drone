function U = fx_util()
%FX_UTIL  Paths and helpers shared by the drop and fatigue figures of sim/fe_extra.
%   U = fx_util() adds tools/figures and tools/figures/record to the path (house style: pf_style, pf_figure,
%   pf_axes, pf_label, pf_endlabels, rec_export) and returns the work folder and a JSON reader.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
addpath(fullfile(root, 'tools', 'figures'));
addpath(fullfile(root, 'tools', 'figures', 'record'));
U.here = here;
U.work = fullfile(here, 'work');
U.root = root;
U.json = @(name) jsondecode(fileread(fullfile(U.work, name)));
maxNumCompThreads(2);
set(groot, 'DefaultFigureVisible', 'off');
end
