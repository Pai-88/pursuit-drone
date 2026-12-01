function T = ss_read(name, version)
%SS_READ  One scenario CSV as a table (numeric columns as double).
%   ss_read(name)        sim/deploy_sil/out (the current firmware)
%   ss_read(name, 'v1')  sim/deploy_sil/out_v1_as_designed (the companion before the SIL fixes)
P = ss_paths();
folder = P.data;
if nargin > 1 && strcmp(version, 'v1'), folder = fullfile(P.root, 'sim', 'deploy_sil', 'out_v1_as_designed'); end
f = fullfile(folder, [name '.csv']);
if ~exist(f, 'file')
    error('ss_read:missing', '%s not found: run sim/deploy_sil/run_all.sh first', f);
end
o = detectImportOptions(f, 'Delimiter', ',');
T = readtable(f, o);
end
