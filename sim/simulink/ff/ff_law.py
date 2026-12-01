"""Candidate follow laws (range axis only) for the ff study. Units: m, s, deg.

  cur   kp db(e) + kd rdot                                        the stock law
  vff   kp db(e) + kd (vt - vnow)                                 target velocity fed forward into the velocity error
  ffd   vff + kf * atan(k(vt) vt / (m g))                         plus the drag-compensated lean

vt is the person's speed along the line of sight: from the range channel of the target filter (TargetKF) plus the
aircraft's own flow speed, low-passed (est 0), or from a second TargetKF on range + own travel (est 1: the aircraft's
own motion is removed before the filter, so only the person's motion has to be modelled as noise). vnow is the newest flow
speed the companion sent (telemetry vx, vy at 50 Hz). The flow speed carries a 4 Hz low-pass (estimator.h): its
samples are moved back by that lag.
"""
import json, math
from bisect import bisect_right
from collections import deque
from pursuit.target_kf import TargetKF

G = 9.80665
DEF = dict(law='cur', kp=7.3, kd=6.5, tau=0.3, est=1, qp=3.0, lead=0, kf=1.0, kdrag_lo=0.102, kdrag_hi=0.083, m=0.1284,
           flow_lag=0.040, vt_max=5.0, fade0=2.0, fade1=2.6, clamp=12.0, nocap=0, standoff=3.0, tau_dn=-1.0, bias=0.0, nofeet=0, noblind=1, vt_true=0.0)
P = dict(DEF)


def set_law(js):
    P.clear(); P.update(DEF); P.update(json.loads(js))


def k_of(v):
    """Drag per m/s: 0.102 to 2.6 m/s, 0.083 at 4.5 (CFD, cfd.md 7.4), straight line between, held beyond."""
    if v <= 2.6: return P['kdrag_lo']
    f = min((v - 2.6) / 1.9, 1.0)
    return P['kdrag_lo'] + f * (P['kdrag_hi'] - P['kdrag_lo'])


class FFLaw:
    def __init__(self, ctl):
        self.c = ctl
        self.h = deque(maxlen=150)      # (t, vx, vy, s): flow body speed and travel along the nose
        self.vt = 0.0
        self.t_prev = None
        self.kf = None
        self.vt_raw = float('nan')

    # -- fed by ff_sim from every telemetry frame (a product would add a velocity history beside attitude_history)
    def on_vel(self, t, vx, vy):
        t -= P['flow_lag']
        s = 0.0
        if self.h:
            t0, x0, y0, s0 = self.h[-1]
            if t <= t0: return
            s = s0 + (0.5 * (vx + x0) * (t - t0) if t - t0 < 0.3 else 0.0)
        self.h.append((t, vx, vy, s))

    def at(self, t):
        h = self.h
        if not h: return None
        if t - h[-1][0] > 0.30: return None
        if t >= h[-1][0]:
            q = h[-1]; return q[1], q[2], q[3] + q[1] * (t - q[0])
        ts = [q[0] for q in h]; i = bisect_right(ts, t)
        if i == 0: return None
        a, b = h[i - 1], h[i]; f = (t - a[0]) / max(b[0] - a[0], 1e-9)
        return tuple(a[j] + f * (b[j] - a[j]) for j in (1, 2, 3))

    def stock(self, e, rdot):
        from control_ff import shift_deadband
        c = self.c.cfg
        return c.range_kp_deg_per_m * shift_deadband(e, c.range_deadband_m) + c.range_kd_deg_per_mps * rdot

    def pitch(self, e, rdot, r_est, r_use, r_std, beta, t_meas, now, horizon, measured):
        from control_ff import shift_deadband
        if P['law'] == 'cur':
            return self.stock(e, rdot)
        dt = 0.0 if self.t_prev is None else max(0.0, min(t_meas - self.t_prev, 0.25))
        self.t_prev = t_meas
        own = self.at(t_meas); new = self.at(now)
        if own is None or new is None:              # no flow speed: the stock law, the estimate starts again
            self.vt = 0.0; self.kf = None
            return self.stock(e, rdot)
        b = math.radians(beta); cb, sb = math.cos(b), math.sin(b)
        vm = own[0] * cb + own[1] * sb
        vn = new[0] * cb + new[1] * sb
        if P['est'] == 0:
            raw = rdot + vm
        else:
            z = r_use + own[2]
            if self.kf is None or self.kf.t is None or t_meas - self.kf.t > 1.0:
                self.kf = TargetKF(pos_std=1.0, h_std=0.1, accel_std=1.0, h_accel_std=P['qp'], max_coast_s=1.0)
                self.kf.t = t_meas
            self.kf.predict_to(t_meas)
            if measured:
                if self.kf.initialised and self.kf.updates > 5 and abs(z - self.kf.box_h) > 0.6:
                    self.kf.reset(); self.kf.t = t_meas       # a step (another cue): start again
                self.kf.update(0.0, 0.0, z, pos_std=1.0, h_std=r_std)
            raw = self.kf.h_rate if self.kf.updates > 5 else vm + rdot
        if P['est'] == 9: raw = P['vt_true']   # oracle: the scene's true speed at the frame (diagnosis only)
        tau = P['tau_dn'] if (P['tau_dn'] >= 0 and raw < self.vt) else P['tau']
        a = 1.0 if tau <= 0 else dt / (tau + dt)
        self.vt += a * (raw - self.vt)
        self.vt = max(-2.0, min(P['vt_max'], self.vt))
        if not math.isfinite(self.vt): self.vt = 0.0
        e2 = e + P['lead'] * max(-0.5, min(0.5, (self.vt - vn) * horizon))
        u = P['kp'] * shift_deadband(e2, self.c.cfg.range_deadband_m) + P['kd'] * (self.vt - vn)
        if P['law'] == 'ffd' and self.vt > 0.0:
            fade = max(0.0, min(1.0, (r_est - P['fade0']) / (P['fade1'] - P['fade0'])))
            u += P['kf'] * fade * math.degrees(math.atan(k_of(self.vt) * self.vt / (P['m'] * G)))
        return u
