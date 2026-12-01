function [S, D] = ac_init(which)
%AC_INIT  Paths, the 2-thread limit, the house style and one data file for the architecture figures.
%   [S, D] = ac_init('arch_vision') reads tools/figures/arch_cv/data/arch_vision.json (written by prep_vision.py);
%   'arch_facenet' reads the file written by prep_facenet.py. With no argument D is empty.
maxNumCompThreads(2);
here = fileparts(mfilename('fullpath'));
figs = fileparts(here);
addpath(figs);                               % tools/figures: pf_style, pf_figure, pf_axes, pf_label
addpath(fullfile(figs, 'record'));           % rec_export, rec_hbar, rec_rowlabels
S = pf_style();
D = [];
if nargin > 0
    p = fullfile(here, 'data', [which '.json']);
    if ~isfile(p)
        error('ac_init:missing', '%s is missing: run the Python step named in the script header first.', p);
    end
    D = jsondecode(fileread(p));
end
end
