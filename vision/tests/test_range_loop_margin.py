"""The range (pitch) loop must keep its phase margin at real delay.


Linear model of the standoff loop, target standing still:

    pitch command theta_c --[Betaflight angle lag 1/(tau s + 1), tau 0.1 s]-->
    theta --[g*tan(theta) ~ g*theta]--> forward acceleration --[1/(s + c),
    drag c 0.2..0.5 /s]--> speed --[-1/s]--> range r --[pure delay T]-->
    controller theta_c = kp*(r - r_set) + kd*dr/dt

Open loop L(s) = (kp + kd s) g e^{-sT} / ((tau s + 1) s (s + c)).

Two versions are checked: the continuous PD exactly as written above (the
review's model), and the loop as implemented: the controller samples at 30 Hz
(zero-order hold) and takes r and dr/dt from the steady-state target filter
(pursuit.target_kf.TargetKF configured as FollowController configures it),
whose lag eats into the margin. Gains come from ControlConfig, so retuning
them is what these tests judge.

With the old law (34 and 4.5 per unit of box-height error, i.e. 11.3 deg/m
and 1.5 deg/(m/s) at a 3 m standoff) the margin was 4 to 16 deg at 80 ms.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from pursuit.config import ControlConfig
from pursuit.control import FollowController

G = 9.81
TAU = 0.10
DT = 1.0 / 30.0
DRAGS = (0.2, 0.3, 0.4, 0.5)


def _plant(s, c, T):
    return G * np.exp(-s * T) / ((TAU * s + 1.0) * s * (s + c))


def _margin(L, w):
    """Phase margin (deg) at the first unity-gain crossover; also asserts
    there is exactly one crossover (no conditionally stable surprises)."""
    mag = np.abs(L)
    ph = np.unwrap(np.angle(L))
    idx = np.where(np.diff(np.sign(mag - 1.0)))[0]
    assert len(idx) == 1, f"{len(idx)} gain crossovers"
    k = idx[0]
    # Interpolate in log-magnitude for a precise crossover phase.
    a = (0.0 - np.log(mag[k])) / (np.log(mag[k + 1]) - np.log(mag[k]))
    phase = ph[k] + a * (ph[k + 1] - ph[k])
    return 180.0 + math.degrees(phase), w[k]


def _gains(cfg):
    d = math.radians(1.0)
    return cfg.range_kp_deg_per_m * d, cfg.range_kd_deg_per_mps * d


def continuous_margin(kp, kd, c, T):
    w = np.logspace(-2, 2, 40000)
    s = 1j * w
    return _margin((kp + kd * s) * _plant(s, c, T), w)


def implemented_margin(cfg, c, T, standoff=3.0):
    """Discrete PD on the steady-state filter's range and range rate, ZOH."""
    kf = FollowController(cfg)._new_filter()
    h_std = max(cfg.kf_range_rel_std * standoff, 0.02)
    for _ in range(600):                         # converge P at 30 Hz
        kf.predict(DT)
        kf.update(0.0, 0.0, standoff, pos_std=0.5, h_std=h_std)
    K = kf.kalman_gain(DT, pos_std=0.5, h_std=h_std)
    # The range channel: states (r, rdot) = indices 2 and 5.
    Kr = np.array([K[2, 2], K[5, 2]])
    F = np.array([[1.0, DT], [0.0, 1.0]])
    A = (np.eye(2) - np.outer(Kr, [1.0, 0.0])) @ F
    kp, kd = _gains(cfg)
    C = np.array([kp, kd])
    w = np.logspace(-2, math.log10(math.pi / DT * 0.98), 20000)
    s = 1j * w
    z = np.exp(s * DT)
    # x_k = A x_{k-1} + Kr r_k  =>  X(z) = (I - A/z)^-1 Kr R(z)
    m11, m12 = 1.0 - A[0, 0] / z, -A[0, 1] / z
    m21, m22 = -A[1, 0] / z, 1.0 - A[1, 1] / z
    det = m11 * m22 - m12 * m21
    x1 = (m22 * Kr[0] - m12 * Kr[1]) / det       # 2x2 solve, vectorised
    x2 = (-m21 * Kr[0] + m11 * Kr[1]) / det
    Cz = C[0] * x1 + C[1] * x2
    zoh = (1.0 - np.exp(-s * DT)) / (s * DT)
    return _margin(Cz * zoh * _plant(s, c, T), w)


@pytest.mark.parametrize("c", DRAGS)
def test_continuous_pd_margin_at_80ms(c):
    pm, wc = continuous_margin(*_gains(ControlConfig()), c, 0.080)
    assert pm >= 35.0, f"PM {pm:.1f} deg at 80 ms, drag {c}"


@pytest.mark.parametrize("c", DRAGS)
def test_continuous_pd_margin_at_150ms(c):
    pm, wc = continuous_margin(*_gains(ControlConfig()), c, 0.150)
    assert pm >= 25.0, f"PM {pm:.1f} deg at 150 ms, drag {c}"


@pytest.mark.parametrize("c", DRAGS)
def test_implemented_loop_margin_with_filter_and_sampling(c):
    cfg = ControlConfig()
    pm80, _ = implemented_margin(cfg, c, 0.080)
    pm150, _ = implemented_margin(cfg, c, 0.150)
    assert pm80 >= 35.0, f"PM {pm80:.1f} deg at 80 ms, drag {c}"
    assert pm150 >= 25.0, f"PM {pm150:.1f} deg at 150 ms, drag {c}"


def test_the_old_gains_fail_the_same_check():
    """The check has teeth: the pre-review law fails it."""
    d = math.radians(1.0)
    old_kp, old_kd = 34.0 / 3.0 * d, 4.5 / 3.0 * d
    pm, _ = continuous_margin(old_kp, old_kd, 0.2, 0.080)
    assert pm < 10.0


def test_margins_report(capsys):
    """Not an assertion: prints the table the review asked for (pytest -s)."""
    cfg = ControlConfig()
    rows = []
    for c in DRAGS:
        for T in (0.080, 0.150):
            pc, wc = continuous_margin(*_gains(cfg), c, T)
            pi_, _ = implemented_margin(cfg, c, T)
            rows.append(f"drag {c:.1f} delay {T*1000:.0f} ms: "
                        f"PD {pc:5.1f} deg (wc {wc:.2f} rad/s), "
                        f"with filter+ZOH {pi_:5.1f} deg")
    print("\n".join(rows))


# --------------------------------------------- gain scheduling, D source --
def _box_for_range(r, h_m=1.75, W=1280, H=720):
    cam = FollowController(ControlConfig()).camera_model.for_frame(W, H)
    px = h_m * cam.fy / r
    return np.array([W / 2 - 50, H / 2 - px / 2, W / 2 + 50, H / 2 + px / 2],
                    dtype=np.float32)


def _settle_pitch(r_true, standoff, frames=90):
    from pursuit.lock import LockResult, LockState
    cfg = ControlConfig(standoff_m=standoff, reverify_enabled=False)
    ctl = FollowController(cfg, subject_height_m=1.75)
    lock = LockResult(LockState.LOCKED, xyxy=_box_for_range(r_true),
                      source="face", commanding=True)
    cmd = None
    for _ in range(frames):
        cmd = ctl.update(lock, 1280, 720, DT)
    return cmd.pitch


def test_command_per_metre_is_the_same_near_and_far():
    """The old law's gain fell with range squared; now it is per metre."""
    near = _settle_pitch(2.6, 2.0)
    far = _settle_pitch(6.6, 6.0)
    assert near > 1.0
    assert far == pytest.approx(near, rel=0.05)


def test_derivative_acts_inside_the_range_deadband():
    """D comes from the filtered range RATE. A subject walking away while
    still inside the deadband must already produce a forward command (the old
    D differenced the deadbanded error and saw nothing)."""
    from pursuit.lock import LockResult, LockState
    cfg = ControlConfig(standoff_m=3.0, reverify_enabled=False)
    ctl = FollowController(cfg, subject_height_m=1.75)
    cmd = None
    v = 1.0                                       # m/s away
    n = 30
    for i in range(n):
        # reach exactly the standoff on the last frame: P term is ~0
        r = 3.0 - v * DT * (n - 1 - i)
        lock = LockResult(LockState.LOCKED, xyxy=_box_for_range(r),
                          source="face", commanding=True)
        cmd = ctl.update(lock, 1280, 720, DT)
    assert ctl.range_rate_mps == pytest.approx(v, rel=0.3)
    assert cmd.pitch > 2.0, "no derivative action on a receding subject"
