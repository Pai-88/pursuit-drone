function tb_servers(ids)
%TB_SERVERS  Start one runner process per id, each on its own pair of named pipes. A runner exits after 5 idle min.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
py = fullfile(root, 'vision', '.venv', 'bin', 'python');
d = fullfile(here, 'out', 'ipc');
if ~isfolder(d), mkdir(d); end
for i = ids
    a = fullfile(d, sprintf('m2p_%d', i));  b = fullfile(d, sprintf('p2m_%d', i));
    if ~isfile(a) && ~exist(a, 'file'), system(sprintf('mkfifo "%s"', a)); end
    if ~isfile(b) && ~exist(b, 'file'), system(sprintf('mkfifo "%s"', b)); end
    cmd = sprintf(['PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 ' ...
        'nohup "%s" -B "%s" --fifo-in "%s" --fifo-out "%s" --idle 300 > "%s" 2>&1 &'], py, ...
        fullfile(here, 'runner', 'pursuit_runner.py'), a, b, fullfile(here, 'out', sprintf('runner_%d.log', i)));
    system(cmd);
end
end
