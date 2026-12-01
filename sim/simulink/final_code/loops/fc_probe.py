"""Probe configuration of the vision app in the SIL: yaw deadband off, slew open (as sim/track_toolbox/yaw_margin.py), and a log of the
one-way delay and telemetry age the Smith predictor uses. Wraps FollowController.update; no file of vision/ is changed."""
import pursuit.control as C
import pursuit.config as G
LOG = []
_upd = C.FollowController.update
def _update(self, *a, **k):
    r = _upd(self, *a, **k)
    n = self._now()
    h = getattr(self._telemetry(), "attitude_history", None)
    if h is not None and h.newest is not None:
        LOG.append((self._one_way(), n - h.newest[0]))
    return r
def install(linear):
    C.FollowController.update = _update
    LOG.clear()
    import maixcam_sim as S
    c = S._SIM.app.controller
    if linear:
        c.yaw.deadband = 0.0
        c.yaw.slew = 2000.0
    return [c.yaw.deadband, c.yaw.slew, c.yaw.kp, c.yaw.kd, c.cfg.kf_angle_accel_dps2, c.cfg.fc_response_s]
def stats():
    import statistics as s
    L = LOG[len(LOG) // 2:]
    return [s.mean(x[0] for x in L), s.mean(x[1] for x in L), min(x[1] for x in L), max(x[1] for x in L)]
