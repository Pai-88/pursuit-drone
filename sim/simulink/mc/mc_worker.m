function mc_worker(w, nw, k0, k1, resdir, cache)
%MC_WORKER  Worker w of nw: draws k0..k1 with mod(k, nw) == w, one CSV row per run, flushed, so it resumes after a stop.
here = fileparts(mfilename('fullpath')); sl = fileparts(here);
addpath(sl, fullfile(sl, 'lib'), fullfile(sl, 'blocks'), here);
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache, 'createDir', true);
ids = mc_ids();
if ~isempty(getenv('MC_IDS')), ids = strsplit(getenv('MC_IDS'), ','); end
fn = fullfile(resdir, sprintf('runs_w%d.csv', w));
done = {};
f = dir(fullfile(resdir, 'runs_w*.csv'));
for i = 1:numel(f)
    x = readlines(fullfile(f(i).folder, f(i).name));
    for j = 1:numel(x)
        p = split(x(j), ',');
        if numel(p) > 2, done{end + 1} = char(p(1) + "," + p(2)); end %#ok<AGROW>
    end
end
done = unique(done);
fid = fopen(fn, 'a');
for k = k0:k1
    if mod(k, nw) ~= w, continue; end
    d = mc_draw(k);
    for i = 1:numel(ids)
        key = sprintf('%d,%s', k, ids{i});
        if any(strcmp(done, key)), continue; end
        t0 = tic;
        try
            id = erase(ids{i}, '@clr');
            [d.t_wind, ts] = mc_times(id); d.clr = contains(ids{i}, '@clr');
            [r, o] = sil_cases_mc(id, d);
            [mg, rq] = mc_margin(id, r);
            j = find(o.t >= ts, 1);                    % airborne in FOLLOW at the stimulus, or the case tests nothing
            tof = o.mode(j) == 1 && o.h(j) > 0.3;
            q = find(o.t > 5 & o.mode ~= 1 & o.mode ~= 6 & o.mode ~= 5 & [0; o.mode(1:end-1)] == 1, 1);
            if isempty(q), q = 1; end                  % first time FOLLOW is left: when, to what, shield bits, reason
            r.lv_t = o.t(q); r.lv_mode = o.mode(q); r.lv_shield = o.shield(q); r.lv_reason = round(o.c(q, 16));
            r.lv_x = o.x(q); r.lv_y = o.y(q);
            js = jsonencode(r);
            fprintf(fid, '%s,%d,%g,%g,%d,%.2f,"%s"\n', key, r.pass, rq, mg, tof, toc(t0), strrep(js, '"', ''''));
        catch e
            fprintf('%s ERROR %s\n', key, getReport(e, 'basic'));
            if contains(e.message, 'license', 'IgnoreCase', true), rethrow(e); end
        end
    end
    fprintf('%s w%d k=%d done\n', char(datetime('now', 'Format', 'HH:mm:ss')), w, k);
end
fclose(fid);
end
