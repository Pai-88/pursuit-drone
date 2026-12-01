function y = maixcam_step(u)
%MAIXCAM_STEP  Shadows ../maixcam_step.m for the ff study.
persistent mod
if isempty(mod), mod = py.importlib.import_module('ff_sim'); end
r = mod.step(py.array.array('d', u(:)'));
y = cellfun(@double, cell(r))';
end
