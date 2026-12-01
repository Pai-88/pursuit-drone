function maixcam_reset(R)
%MAIXCAM_RESET  A fresh power-up of the vision board (the real onboard app, maixcam_sim.py) before each run.
here = fileparts(mfilename('fullpath'));
py_path = py.sys.path;
if count(py_path, here) == 0
    insert(py_path, int32(0), here);
end
m = py.importlib.import_module('maixcam_sim');
m.reset(int32(R.seed), R.T_py, R.box_sigma_px, R.gait, R.lens_h + R.cam_h_above, R.lens_h, R.cam_x, R.cam_y);
end
