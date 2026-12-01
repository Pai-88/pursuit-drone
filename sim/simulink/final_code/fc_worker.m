function fc_worker(tag, k, n)
%FC_WORKER  Part k of n of lib/sil_cases.m (every case, ids '' ) on lib/libfcsil_<tag>.dylib; stock model and cases, not saved.
%   Results: $FC_OUT/<tag>/<case>.json, one file a case, resumable (a case with a file is skipped).
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks')); maxNumCompThreads(1);
cd(getenv('FC_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
setenv('PURSUIT_SIL_OUT', fullfile(getenv('FC_OUT'), tag));
load_system('pursuit_sil'); set_param('pursuit_sil', 'SimUserLibraries', fullfile(H, 'lib', ['libfcsil_' tag '.dylib']));
if ~isempty(getenv('FC_OLDREAR')), py.sys.path().append(U); py.sys.path().append(H); py.importlib.import_module('old_rear'); end
d = dir(fullfile(U, 'out', 'sil', '*.json')); ids = erase(sort({d.name}), '.json'); if ~isempty(getenv('FC_IDS')), ids = strsplit(getenv('FC_IDS'), ','); end
ids = ids(k:n:end);
for i = 1:numel(ids)
    if isfile(fullfile(getenv('PURSUIT_SIL_OUT'), [ids{i} '.json'])), continue; end
    sil_cases(ids(i));
end
assert(endsWith(get_param('pursuit_sil', 'SimUserLibraries'), ['libfcsil_' tag '.dylib']));
bdclose('all'); fprintf('done %s %d/%d\n', tag, k, n);
end
