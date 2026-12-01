function ff_worker(w, nw, jobfile)
%FF_WORKER  Worker w of nw over jobs.csv lines "set,course,law,k0,k1,cond"; laws from laws.json. Resumable, flushed per run.
H = fileparts(mfilename('fullpath')); U = fileparts(H);
addpath(U, fullfile(U, 'lib'), fullfile(U, 'blocks'), fullfile(U, 'mc')); addpath(H);
Simulink.fileGenControl('set', 'CacheFolder', pwd, 'CodeGenFolder', pwd, 'createDir', true);
jobs = readlines(fullfile(H, jobfile)); jobs = jobs(strlength(strtrim(jobs)) > 0 & ~startsWith(jobs, '#'));
stem = erase(jobfile, '.csv');
laws = jsondecode(fileread(fullfile(H, ['laws_' stem '.json'])));
fn = fullfile(H, 'runs', sprintf('%s_w%d.csv', stem, w));
done = strings(0);
f = dir(fullfile(H, 'runs', [stem '_w*.csv']));
for i = 1:numel(f)
    x = readlines(fullfile(f(i).folder, f(i).name));
    for j = 1:numel(x), p = split(x(j), ','); if numel(p) > 5, done(end + 1) = join(p(1:5), ','); end, end %#ok<AGROW>
end
done = unique(done); fid = fopen(fn, 'a'); n = 0; t0 = tic;
for j = 1:numel(jobs)
    p = split(strtrim(jobs(j)), ',');
    for k = str2double(p(4)):str2double(p(5))
        n = n + 1; if mod(n, nw) ~= w, continue; end
        key = sprintf('%s,%s,%s,%d,%s', p(1), p(2), p(3), k, p(6));
        if any(done == key), continue; end
        if isfile(fullfile(H, 'STOP')), fclose(fid); bdclose('all'); return; end
        try
            r = ff_run(char(p(2)), k, laws.(char(p(3))), char(p(6)));
            fprintf(fid, '%s,"%s"\n', key, strrep(jsonencode(r), '"', ''''));
        catch e
            fprintf('%s ERROR %s\n', key, getReport(e, 'basic'));
        end
    end
    fprintf('%s w%d job %d of %d %.0f s\n', char(datetime('now', 'Format', 'HH:mm:ss')), w, j, numel(jobs), toc(t0));
end
fclose(fid); bdclose('all');
end
