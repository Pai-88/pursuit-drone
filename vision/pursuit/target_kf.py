"""A constant-velocity Kalman filter on the target's state in the image.

What this replaces
------------------
Lead compensation previously used the tracker's own velocity, differenced
per frame and scaled by dt. That works, and it has three problems that only
show up on an aircraft:

1. **It is noisy.** A per-frame difference of two detector outputs is
   dominated by box jitter. Multiplying it by a lead time and adding it to the
   aim point injects that jitter straight into an attitude setpoint.
2. **It vanishes when the detection does.** The tracker's velocity is only
   available while there is a track. A missed frame leaves the controller
   aiming at a stale point with no notion of how stale.
3. **It does not distinguish "not moving" from "not measured".** Both come
   back as zero, and those want opposite responses.

A constant-velocity Kalman filter fixes all three from one model: it fuses the
noisy measurements into a smoothed estimate, it keeps predicting through gaps
and reports how long it has been coasting, and its covariance grows while it
coasts so the controller can tell a confident estimate from a guess.

State and model
---------------
Six states: the box centre and height, and their rates.

    x = [cx, cy, h, vx, vy, vh]

Constant velocity between frames, so

    cx' = cx + vx*dt      vx' = vx

Height is carried in the same filter rather than a separate one because it is
the range cue: distance comes from box HEIGHT, never width, since a person
gets much wider when they gesture and no taller. Smoothing it matters for
the same reason smoothing the centre does.

The process noise is a proper piecewise-white-acceleration model rather than
an ad-hoc diagonal: an unknown acceleration acting over dt perturbs position by
0.5*a*dt^2 and velocity by a*dt, and those two are strongly correlated. Using a
diagonal Q pretends they are independent, which makes the filter trust its
position estimate more than it should exactly when the subject changes speed.

Units and time (2026-11-18, review M4/M5)
--------------------------------------------------------------
The filter is unit-agnostic: the controller runs it on (bearing deg,
elevation deg, range m) in the world frame, the original pixel use is
unchanged. Every constant is per SECOND, never per frame. And it keeps its own
timestamp: `predict_to(t)` advances by the REAL time since the state was last
valid, so a measurement that arrives after a run of frames on which nothing
was measured is predicted across the whole gap. Before this the controller
skipped predict() on non-commanding frames and then predicted by one frame's
dt, so the gap's motion was read as one frame's worth and velocity inflated.

Deliberately NOT a tracker
--------------------------
This does not do association, birth or death: `bytetrack.py` owns all of
that. This filter sees one target, the one the lock machine has already
decided to follow, and its only job is to hand the controller a smooth state
and an honest confidence.
"""
from __future__ import annotations

import numpy as np


class TargetKF:
    """Constant-velocity filter over (cx, cy, h) in pixels.

    Units are pixels and seconds throughout: never pixels-per-frame, which is
    what the previous lead computation used and which silently changes meaning
    whenever the frame rate does.
    """

    NDIM = 6

    def __init__(self,
                 pos_std: float = 6.0,
                 h_std: float = 10.0,
                 accel_std: float = 260.0,
                 h_accel_std: float = 90.0,
                 max_coast_s: float = 1.0):
        """
        pos_std      measurement noise on the centre, px. Detector box jitter
                     on a stationary subject is a few px; 6 is deliberately
                     slightly pessimistic, which costs a little lag and buys a
                     lot of smoothness.
        h_std        measurement noise on box height, px. Larger than the
                     centre because the box top and bottom are both noisy and
                     legs get clipped by the frame edge.
        accel_std    process noise, px/s^2. How hard the subject can change
                     velocity between frames. A person accelerating at ~2 m/s^2
                     at 3 m through a 640 px frame is a few hundred px/s^2.
        h_accel_std  process noise on height. Smaller: range changes slowly
                     compared to lateral position.
        max_coast_s  after this long with no measurement the estimate is no
                     longer offered. Coasting is for occlusion, not for
                     inventing a target that has gone.
        """
        self.pos_std = pos_std
        self.h_std = h_std
        self.accel_std = accel_std
        self.h_accel_std = h_accel_std
        self.max_coast_s = max_coast_s

        self.x = np.zeros(self.NDIM)
        self.P = np.eye(self.NDIM) * 1e4
        self.initialised = False
        self.coast_s = 0.0
        self.updates = 0
        # Time (any monotonic seconds) the state refers to, when driven by
        # predict_to(). None until the first timestamped call.
        self.t: float | None = None

    # ------------------------------------------------------------------ core
    def reset(self) -> None:
        self.x = np.zeros(self.NDIM)
        self.P = np.eye(self.NDIM) * 1e4
        self.initialised = False
        self.coast_s = 0.0
        self.updates = 0
        self.t = None

    def _F(self, dt: float) -> np.ndarray:
        F = np.eye(self.NDIM)
        F[0, 3] = F[1, 4] = F[2, 5] = dt
        return F

    def _Q(self, dt: float) -> np.ndarray:
        """Piecewise white acceleration.

        For each axis the noise enters as G a with G = [dt^2/2, dt]^T, giving
        the 2x2 block sigma^2 * [[dt^4/4, dt^3/2], [dt^3/2, dt^2]]. The
        off-diagonal terms are the point: position and velocity error from an
        unknown acceleration are correlated, and a diagonal Q denies it.
        """
        Q = np.zeros((self.NDIM, self.NDIM))
        d4, d3, d2 = dt ** 4 / 4.0, dt ** 3 / 2.0, dt ** 2
        for i, s in ((0, self.accel_std), (1, self.accel_std),
                     (2, self.h_accel_std)):
            v = i + 3
            s2 = s * s
            Q[i, i] = d4 * s2
            Q[i, v] = Q[v, i] = d3 * s2
            Q[v, v] = d2 * s2
        return Q

    def predict(self, dt: float) -> None:
        if dt <= 0.0:
            return
        if not self.initialised:
            return
        F = self._F(dt)
        self.x = F @ self.x
        self.P = F @ self.P @ F.T + self._Q(dt)
        self.coast_s += dt
        if self.t is not None:
            self.t += dt

    def predict_to(self, t: float) -> float:
        """Advance the state to absolute time `t` by the real elapsed time.

        Returns the dt applied. Time going backwards (a late frame) applies
        nothing. Before the first measurement it only records the clock.
        """
        if self.t is None or not self.initialised:
            self.t = float(t)
            return 0.0
        dt = float(t) - self.t
        if dt <= 0.0:
            return 0.0
        self.predict(dt)
        self.t = float(t)
        return dt

    def _R(self, pos_std: float | None, h_std: float | None) -> np.ndarray:
        ps = self.pos_std if pos_std is None else float(pos_std)
        hs = self.h_std if h_std is None else float(h_std)
        return np.diag([ps ** 2, ps ** 2, hs ** 2])

    def kalman_gain(self, dt: float, pos_std: float | None = None,
                    h_std: float | None = None) -> np.ndarray:
        """The gain the next update would use after predict(dt), without
        changing the filter. For loop analysis: once P has converged the
        filter is the linear system x+ = (I-KH)F x + K z."""
        F = self._F(dt)
        P = F @ self.P @ F.T + self._Q(dt)
        H = np.zeros((3, self.NDIM))
        H[0, 0] = H[1, 1] = H[2, 2] = 1.0
        S = H @ P @ H.T + self._R(pos_std, h_std)
        return P @ H.T @ np.linalg.inv(S)

    def update(self, cx: float, cy: float, h: float,
               pos_std: float | None = None,
               h_std: float | None = None) -> None:
        """Fuse one measurement. `pos_std`/`h_std` override the configured
        measurement noise for this update only (range noise grows with
        range, so the controller passes it per frame)."""
        z = np.array([float(cx), float(cy), float(h)])
        if not np.all(np.isfinite(z)):
            return

        if not self.initialised:
            # Seed position from the measurement and velocity from nothing:
            # with a large velocity covariance, so the first few updates move
            # it freely rather than fighting a fabricated zero.
            self.x[:3] = z
            self.x[3:] = 0.0
            ps = self.pos_std if pos_std is None else float(pos_std)
            hs = self.h_std if h_std is None else float(h_std)
            self.P = np.diag([ps ** 2, ps ** 2, hs ** 2,
                              (self.accel_std * 0.5) ** 2,
                              (self.accel_std * 0.5) ** 2,
                              (self.h_accel_std * 0.5) ** 2])
            self.initialised = True
            self.coast_s = 0.0
            self.updates = 1
            return

        H = np.zeros((3, self.NDIM))
        H[0, 0] = H[1, 1] = H[2, 2] = 1.0
        R = self._R(pos_std, h_std)

        y = z - H @ self.x
        S = H @ self.P @ H.T + R
        K = self.P @ H.T @ np.linalg.inv(S)

        self.x = self.x + K @ y
        # Joseph form: stays symmetric positive-definite under floating point
        # in a way the textbook (I - KH)P does not, and this filter runs for
        # the whole of a flight.
        I_KH = np.eye(self.NDIM) - K @ H
        self.P = I_KH @ self.P @ I_KH.T + K @ R @ K.T

        self.coast_s = 0.0
        self.updates += 1

    def update_partial(self, channels, values, stds) -> None:
        """Fuse a measurement of some of the three channels only.

        `channels` indexes (0, 1, 2) = (cx, cy, h); `values` and `stds` are
        the matching measurements and 1-sigma noises. Used to fuse the
        bearing and elevation from the camera and the range from another
        sensor (the front time-of-flight) each with its own noise. Needs an
        initialised filter (seed it with update() first); a non-finite value
        skips the whole update."""
        if not self.initialised:
            return
        idx = [int(c) for c in channels]
        z = np.array([float(v) for v in values])
        sd = np.array([float(v) for v in stds])
        if not (np.all(np.isfinite(z)) and np.all(np.isfinite(sd))) \
                or not idx:
            return
        H = np.zeros((len(idx), self.NDIM))
        for row, c in enumerate(idx):
            H[row, c] = 1.0
        R = np.diag(np.maximum(sd, 1e-6) ** 2)
        y = z - H @ self.x
        S = H @ self.P @ H.T + R
        K = self.P @ H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        I_KH = np.eye(self.NDIM) - K @ H
        self.P = I_KH @ self.P @ I_KH.T + K @ R @ K.T
        self.coast_s = 0.0
        self.updates += 1

    def innovation_sigmas(self, values, stds, channels=(0, 1, 2)) -> list:
        """|z - Hx| / sqrt(S) per channel: how many sigma each measurement
        sits from the prediction (inf before the filter is seeded)."""
        if not self.initialised:
            return [float("inf")] * len(channels)
        out = []
        for c, v, s in zip(channels, values, stds):
            var = float(self.P[c, c]) + float(s) ** 2
            out.append(abs(float(v) - float(self.x[c]))
                       / max(var, 1e-12) ** 0.5)
        return out

    def inflate(self, channel: int, var: float) -> None:
        """Add `var` to one channel's position variance, so a known step in
        that channel (a change of range sensor) is taken up as position, not
        as velocity."""
        if self.initialised and var > 0.0 and np.isfinite(var):
            c = int(channel)
            self.P[c, c] += float(var)

    # ------------------------------------------------------------- accessors
    @property
    def valid(self) -> bool:
        """Usable estimate: seeded, and not coasting past its shelf life."""
        return self.initialised and self.coast_s <= self.max_coast_s

    @property
    def centre(self) -> tuple[float, float]:
        return float(self.x[0]), float(self.x[1])

    @property
    def box_h(self) -> float:
        return float(self.x[2])

    @property
    def h_rate(self) -> float:
        """Rate of the third channel (box height px/s, or range m/s)."""
        return float(self.x[5])

    @property
    def velocity(self) -> tuple[float, float]:
        """Centre velocity in PIXELS PER SECOND.

        The unit matters. The previous lead computation worked in px/frame and
        converted by dividing by dt at the point of use, which meant a dropped
        frame changed the meaning of the number rather than its value.
        """
        return float(self.x[3]), float(self.x[4])

    @property
    def pos_std_est(self) -> float:
        """Current 1-sigma positional uncertainty, px. Grows while coasting,
        which is what lets a caller distinguish a confident estimate from an
        extrapolation."""
        return float(np.sqrt(max(self.P[0, 0], 0.0) + max(self.P[1, 1], 0.0)))

    def predict_ahead(self, t_s: float) -> tuple[float, float]:
        """Where the centre will be in t_s seconds, on the current estimate.

        This is what lead compensation wants: not a differenced measurement
        scaled by a guess, but the filter's own forward projection.
        """
        cx, cy = self.centre
        vx, vy = self.velocity
        return cx + vx * t_s, cy + vy * t_s
