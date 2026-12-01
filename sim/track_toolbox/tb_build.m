function tb_build(ncopies, what)
%TB_BUILD  Compile the sensor models and the toolbox reference filters to MEX with MATLAB Coder, into out/mex.
%   Each compiled copy of tb_ref_core holds its own filter, so several runs can step side by side in one MATLAB.
here = fileparts(mfilename('fullpath'));
md = fullfile(here, 'out', 'mex');  bd = fullfile(here, 'out', 'codegen');
if ~isfolder(md), mkdir(md); end
cfg = coder.config('mex');
cfg.IntegrityChecks = false;  cfg.ResponsivenessChecks = false;  cfg.ExtrinsicCalls = false;  cfg.EnableJIT = false;
cfg.GenerateReport = false;
cfg.EnableOpenMP = false;                        % one thread: the machine is shared, and thread wake-ups cost more than these loops
P = tb_params();
a = {zeros(1, 7), 0, zeros(1, 2), 0, 0, 0, zeros(1, 2), 0, 0, zeros(2, 4), zeros(1, 2), zeros(1, 2), 0, 0, 0, ...
     zeros(1, 2), 0, 0, false, zeros(1, 4), false, zeros(1, 2), zeros(16, 1), zeros(16, 1), false};
codegen('-config', cfg, 'tb_frame', '-args', a, '-d', fullfile(bd, 'frame'), '-o', fullfile(md, 'tb_frame_mex'));
z = {zeros(1, 3), eye(3), eye(3), zeros(1, 2), 0, 0, 0, zeros(1, 2), 0, 0, zeros(2, 4), zeros(1, 2), zeros(1, 2), false, ...
     zeros(1, 3), zeros(1, 4), false, zeros(1, 2), zeros(16, 1), zeros(16, 1), false, 0, 0};
codegen('-config', cfg, 'tb_sense', '-args', z, '-d', fullfile(bd, 'sense'), '-o', fullfile(md, 'tb_sense_mex'));
m = {zeros(1, 5), 0, 0, 0, zeros(P.N + 1, 1), zeros(P.N + 1, 1), zeros(P.N + 1, 1), 0, 0, 0, 0, zeros(1, 4)};
codegen('-config', cfg, 'tb_move', '-args', m, '-d', fullfile(bd, 'move'), '-o', fullfile(md, 'tb_move_mex'));
if nargin > 1 && strcmp(what, 'sense'), return; end
b = {0, zeros(1, 6), 0, 0, 0, 0, 0, zeros(1, 2), zeros(1, 2)};
codegen('-config', cfg, 'tb_ref_core', '-args', b, '-d', fullfile(bd, 'ref'), '-o', fullfile(md, 'tb_ref_core_mex'));
src = fullfile(md, ['tb_ref_core_mex.' mexext]);
for i = 1:ncopies
    copyfile(src, fullfile(md, sprintf('tb_ref_%d_mex.%s', i, mexext)));
end
fprintf('built %s\n', md);
end
