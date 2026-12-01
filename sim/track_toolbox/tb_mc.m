function tb_mc(tag, cfgs, seeds, nrun)
%TB_MC  Every configuration on every seed (common random numbers), serial in one MATLAB, nrun real-code runners side by
%   side. No parallel pool. A file per finished seed, so a stopped run resumes where it was. Waits while the machine is
%   short of memory. Results: out/mc/<tag>/s<seed>.mat.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'out', 'mex'));
outd = fullfile(here, 'out', 'mc', tag);
if ~isfolder(outd), mkdir(outd); end
cf = fullfile(outd, 'configs.mat');
if ~isfile(cf), save(cf, 'cfgs', 'seeds'); end
todo = seeds(arrayfun(@(s) ~isfile(fullfile(outd, sprintf('s%04d.mat', s))), seeds));
if isempty(todo), return; end
P = tb_params();
tb_servers(1:nrun);
for i = nrun:-1:1, links(i) = tb_link(i); end
cleanup = onCleanup(@() closeall(links));
t0 = tic;
for i = 1:numel(todo)
    wait_for_memory();
    s = todo(i);
    S = tb_scenario(P, s);
    D = tb_draws(P, s);
    n = numel(cfgs);
    for a = 1:nrun:n
        idx = a:min(a + nrun - 1, n);
        r = tb_run(P, S, D, cfgs(idx), links(1:numel(idx)));
        if a == 1, R = repmat(r(1), n, 1); end
        R(idx) = r;
    end
    f = fullfile(outd, sprintf('s%04d.mat', s));
    save([f '.tmp.mat'], 'R');
    movefile([f '.tmp.mat'], f);
    fprintf('%s seed %d done (%d of %d, %.0f s)\n', tag, s, i, numel(todo), toc(t0));
end
end

function closeall(links)
for i = 1:numel(links)
    try
        fwrite(links(i).out, [1, 9], 'double');
        fclose(links(i).out);  fclose(links(i).in);
    catch
    end
end
end

function wait_for_memory()
%WAIT_FOR_MEMORY  Hold while under 15 % of RAM is free (macOS memory_pressure).
for n = 1:120
    [st, txt] = system('memory_pressure | tail -1');
    v = sscanf(regexprep(txt, '[^0-9]', ' '), '%f');
    if st ~= 0 || isempty(v) || v(end) >= 15, return; end
    pause(30);
end
end
