"""maixcam_sim.py (imported, not copied) with the follow controller of control_ff.py and a per-frame log."""
import math, os, sys
H = os.path.dirname(os.path.abspath(__file__))
for d in (os.path.dirname(H), H):
    if d not in sys.path: sys.path.insert(0, d)
import maixcam_sim as ms
import ff_law
from control_ff import FollowController as FC
from pursuit.protocol import ST_FLOW_VALID

_LOG = []


def reset(seed, T_py, box_sigma, gait, cam_above, lens_h, cam_x, cam_y, law):
    ff_law.set_law(str(law))
    P = ff_law.P
    ms.reset(seed, T_py, box_sigma, gait, cam_above, lens_h, cam_x, cam_y)
    s = ms._SIM
    cfg = s.app.cfg.control
    cfg.pitch_max = float(P['clamp'])
    cfg.standoff_m = float(P['standoff']) + float(P['bias'])
    if P['nofeet']: cfg.feet_check_enabled = False     # diagnosis only
    cfg.no_blind_reverse = bool(P['noblind'])          # 0: diagnosis only
    if 'posture' in P: cfg.posture_ratio = float(P['posture'])      # diagnosis only
    if 'db' in P: cfg.range_deadband_m = float(P['db'])     # probe check only
    c = FC(cfg, s.model, subject_height_m=1.75, clock=s.clock)
    c.attach_link(s.link)
    s.app.controller = c
    link = s.link; orig = link._on_telemetry
    def hook(t, now):
        orig(t, now)
        off = link.clock_offset_ms          # companion clock to ours, as uart_link does for the ToF frames
        if t.has(ST_FLOW_VALID) and off is not None:
            c.ff.on_vel((t.clock_ms - off) / 1000.0, t.vx_mps, t.vy_mps)
    link._on_telemetry = hook
    if 'rear_need' in P:                 # the vision rule of 29 Nov: VALID or NO_RETURN at rear_need m or more
        need = float(P['rear_need'])
        def old_clear(_=None):
            t = link.telemetry
            return bool(t is not None and link.telemetry_fresh() and t.rear.state in (0, 1) and t.rear.metres >= need)
        link.rear_clear = old_clear
    _LOG.clear()
    return True


def step(u):
    ff_law.P['vt_true'] = float(u[13])
    out = ms.step(u)
    s = ms._SIM; c = s.app.controller
    if u[14] <= 0.5:
        vt_true = float(u[13])
        _LOG.append((u[0], s.det.box is None, not c.vertical_valid, c.ff.vt - vt_true, c.reverse_inhibited,
                     vt_true > 0.5 and c.crouch_onset, vt_true > 0.5 and not c.posture_upright, vt_true > 0.5, vt_true <= 0.1 and c.reverse_inhibited, not s.link.rear_clear()))
    return out


def stats(t0, t1):
    q = [r for r in _LOG if t0 <= r[0] <= t1]
    n = max(len(q), 1)
    return [sum(r[1] for r in q) / n, sum(r[2] for r in q) / n, math.sqrt(sum(r[3] ** 2 for r in q) / n),
            sum(r[4] for r in q) / n, sum(r[5] for r in q) / max(sum(r[7] for r in q), 1),
            sum(r[6] for r in q) / max(sum(r[7] for r in q), 1), sum(r[9] for r in q) / n]


# maixcam_sim API passthrough
set_ground = ms.set_ground
