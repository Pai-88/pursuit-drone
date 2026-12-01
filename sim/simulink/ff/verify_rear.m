% Nominal (k = 0) cases of mc/mc_ids (the clr pair included), current vision on disk, against mc/runs: every numeric metric.
% FF_VLIB empty: the stock library of sim/deploy_sil. Otherwise that library. Parent harness only (ff is not on the path).
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc'));
cd(getenv('FF_CACHE')); Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
load_system('pursuit_sil'); lib = getenv('FF_VLIB'); if ~isempty(lib), set_param('pursuit_sil', 'SimUserLibraries', lib); end
X = strings(0); for i = 0:3, X = [X; readlines(fullfile(U, 'mc', 'runs', sprintf('runs_w%d.csv', i)))]; end %#ok<AGROW>
ids = mc_ids(); fid = fopen(fullfile(H, getenv('FF_VOUT')), 'w'); fprintf(fid, 'case,metrics,differ,largest_rel,which\n');
for i = 1:numel(ids)
    q = X(startsWith(X, "0," + ids{i} + ",")); if isempty(q), continue; end
    k = strfind(q(end), '"'); js = extractBetween(q(end), k(1) + 1, k(end) - 1); A = jsondecode(strrep(char(js), '''', '"'));
    d = mc_draw(0); id = erase(ids{i}, '@clr'); [d.t_wind, ~] = mc_times(id); d.clr = contains(ids{i}, '@clr');
    r = sil_cases_mc(id, d); f = fieldnames(A); n = 0; nd = 0; mx = 0; wh = '';
    for j = 1:numel(f)
        a = A.(f{j}); if ~isfield(r, f{j}) || startsWith(f{j}, 'lv_') || ~isnumeric(a) || isempty(a), continue; end
        b = double(r.(f{j})); n = n + 1; a = double(a);
        if numel(a) ~= numel(b), nd = nd + 1; wh = [wh ' ' f{j}]; continue; end %#ok<AGROW>
        e = max(abs(a(:) - b(:)) ./ max(abs(a(:)), 1e-9)); if isnan(e), e = 0; end
        if e > 1e-9, nd = nd + 1; wh = [wh ' ' f{j}]; mx = max(mx, e); end %#ok<AGROW>
    end
    fprintf(fid, '%s,%d,%d,%.3g,%s\n', ids{i}, n, nd, mx, wh);
end
fclose(fid); bdclose('all'); type(fullfile(H, getenv('FF_VOUT')));
