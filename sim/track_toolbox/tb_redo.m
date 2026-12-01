function n = tb_redo(tag, nrun)
%TB_REDO  Rerun only the saved runs in which the aircraft reached a wall, with the walls solid. Everything else in the
%   seed file is left as it is. out/mc/<tag>/redone.mat records what was rerun, so a stopped redo carries on.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'out', 'mex'));
d = char(fullfile(here, 'out', 'mc', tag));
q = load(fullfile(d, 'configs.mat'));
P = tb_params();
fl = dir(fullfile(d, 's*.mat'));
mark = fullfile(d, 'redone.mat');
done = strings(0, 1);
if isfile(mark), z = load(mark); done = z.done; end
tb_servers(1:nrun);
for i = nrun:-1:1, links(i) = tb_link(i); end
cleanup = onCleanup(@() closeall(links));
n = 0;
for i = 1:numel(fl)
    if any(done == fl(i).name), continue; end
    x = load(fullfile(d, fl(i).name));
    R = x.R;
    idx = find([R.left_room]);
    if ~isempty(idx)
        s = sscanf(fl(i).name, 's%d.mat');
        S = tb_scenario(P, s);
        D = tb_draws(P, s);
        for a = 1:nrun:numel(idx)
            b = idx(a:min(a + nrun - 1, numel(idx)));
            r = tb_run(P, S, D, q.cfgs(b), links(1:numel(b)));
            R(b) = r;
        end
        f = fullfile(d, fl(i).name);
        save([f '.tmp.mat'], 'R');
        movefile([f '.tmp.mat'], f);
        n = n + numel(idx);
        fprintf('%s redo %s: %d runs\n', tag, fl(i).name, numel(idx));
    end
    done(end + 1, 1) = fl(i).name; %#ok<AGROW>
    save(mark, 'done');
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
