function y = maixcam_step(u)
%MAIXCAM_STEP  One camera frame of the onboard app (maixcam_sim.py), called by the Interpreted MATLAB Function block.
%   u: t, T_cam, T_py, pose at exposure (6), person (5), script (6), faults (3), ring total, ring (512): 536 doubles
%   y: the fcsil_companion ai_cmd vector: frame id, arrival ms, count, bytes (68)
persistent mod
if isempty(mod)
    mod = py.importlib.import_module('maixcam_sim');
end
r = mod.step(py.array.array('d', u(:)'));
y = cellfun(@double, cell(r))';
end
