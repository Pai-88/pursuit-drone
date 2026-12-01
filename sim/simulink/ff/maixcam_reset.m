function maixcam_reset(R)
%MAIXCAM_RESET  Shadows ../maixcam_reset.m for the ff study: the same onboard app with a law of control_ff.py.
here = fileparts(mfilename('fullpath')); up = fileparts(here);
for d = {up, here}
    if count(py.sys.path, d{1}) == 0, insert(py.sys.path, int32(0), d{1}); end
end
m = py.importlib.import_module('ff_sim');
m.reset(int32(R.seed), R.T_py, R.box_sigma_px, R.gait, R.lens_h + R.cam_h_above, R.lens_h, R.cam_x, R.cam_y, R.ff_law);
end
