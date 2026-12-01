"""The camera's check on the front ToF (rules 1 to 3 of rangefuse) and the
crouch-onset rule. Inputs and the study behind them:
docs/record/notes/track_toolbox.md."""
from __future__ import annotations

import math
import os
from types import SimpleNamespace

import numpy as np
import pytest

from pursuit.config import Config, ControlConfig
from pursuit.control import FollowController
from pursuit.geometry import AttitudeHistory, CameraModel
from pursuit.lock import LockResult, LockState
from pursuit.protocol import (TOF_ZONES, ZONE_INVALID, ZONE_NO_RETURN,
                              ZONE_VALID, TofFrame, Zone)
from pursuit.rangefuse import (FeetCheck, TofGeometry, gate_zones,
                               metric_range)

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = os.path.join(VISION, "configs", "gc4653_portrait.yaml")
W, H = 180, 320
PERSON = 1.75
CAM_H = 0.5
DT = 1 / 30


def cam_model():
    m = CameraModel.from_yaml(PROFILE)
    return CameraModel(K=m.K, D=None, width=m.width, height=m.height,
                       tilt_deg=0.0, calibrated=True, name="test")


def box_at(cam, r, top=PERSON, cam_h=CAM_H):
    """xyxy of a person r metres ahead whose head is at height `top`."""
    c = cam.for_frame(W, H)
    pts = c.pixel_from_angles(
        [0.0, 0.0], [math.degrees(math.atan((top - cam_h) / r)),
                     math.degrees(math.atan(-cam_h / r))])
    half = 0.22 * c.fx / r
    u = float(pts[0][0])
    return np.array([u - half, pts[0][1], u + half, pts[1][1]], np.float32)


def uniform(geom, r_m, state=ZONE_VALID):
    """Every zone reading horizontal range r_m."""
    f = geom.horizontal(0.0, 0.0).reshape(-1)
    return TofFrame(front=tuple(Zone(state, int(round(r_m / v * 1000)))
                                for v in f))


def locked(box, tid=1):
    return LockResult(LockState.LOCKED, track=SimpleNamespace(track_id=tid),
                      xyxy=np.asarray(box, np.float32), confidence=0.9,
                      source="body", commanding=True)


class Rig:
    """A timed controller with telemetry, stepped through the onboard path."""

    def __init__(self, **kw):
        self.t = 100.0
        self.cam = cam_model()
        base = dict(reverify_enabled=False, video_latency_s=0.0)
        base.update(kw)
        self.c = FollowController(ControlConfig(**base), self.cam,
                                  subject_height_m=PERSON,
                                  clock=lambda: self.t + 0.05)
        self.link = SimpleNamespace(
            attitude_history=AttitudeHistory(span_s=3.0, maxlen=400),
            one_way_s=0.002)
        self.c.attach_link(self.link)
        self.geom = TofGeometry()

    def step(self, box, frame=None, tid=1, height=CAM_H):
        self.t += DT
        self.link.attitude_history.add(self.t, 0.0, 0.0, 0.0)
        return self.c.update(locked(box, tid), W, H, DT, armed=True,
                             t_frame=self.t, height_m=height, rear_clear=False,
                             tof_frame=frame, tof_geometry=self.geom,
                             tof_age_s=0.01)


def decide(frame, r_box, r_ground=None, **kw):
    cam = cam_model()
    box = box_at(cam, r_box)
    return metric_range(frame, box, cam.for_frame(W, H), TofGeometry(), r_box,
                        0.09, r_ground, 0.35, 1.3, **kw)


# ----------------------------------------------------------------- config --
def test_the_gate_margin_and_crouch_ratio_are_config_values():
    c = ControlConfig()
    assert c.tof_gate_margin_m == 0.35 and c.posture_ratio == 1.3
    cfg = Config()
    cfg.apply({"control": {"tof_gate_margin_m": 0.25, "posture_ratio": 1.25}})
    assert cfg.control.tof_gate_margin_m == 0.25
    for key, bad in (("tof_gate_margin_m", 0.0), ("tof_gate_margin_m", 2.0),
                     ("posture_ratio", 1.0), ("feet_confirm", 2.0)):
        with pytest.raises(ValueError):
            Config().apply({"control": {key: bad}})


def test_a_configured_margin_reaches_the_follow_law():
    wide = Rig(tof_gate_margin_m=0.70)
    tight = Rig()
    box = box_at(wide.cam, 3.0)
    frame = uniform(wide.geom, 3.5)
    for _ in range(5):
        wide.step(box, frame)
        tight.step(box, frame)
    assert wide.c.range_source == "tof"
    assert tight.c.range_source == "camera"


# ----------------------------------------------- rule 2: the gate on zones --
@pytest.mark.parametrize("offset,kept", [(0.30, True), (-0.30, True),
                                         (0.40, False), (-0.40, False)])
def test_the_gate_is_two_sided(offset, kept):
    g = TofGeometry()
    out = gate_zones(uniform(g, 3.0 + offset), 3.0, g, 0.0, 0.0, 0.35)
    assert all((z.state == ZONE_VALID) == kept for z in out.front)


def test_the_gate_leaves_other_zone_states_and_other_fields_alone():
    g = TofGeometry()
    f = uniform(g, 5.0, ZONE_NO_RETURN)
    f = TofFrame(clock_ms=1234, front=f.front)
    out = gate_zones(f, 3.0, g, 0.0, 0.0, 0.35)
    assert all(z.state == ZONE_NO_RETURN for z in out.front)
    assert out.clock_ms == 1234


def test_the_gate_compares_horizontal_range_at_the_attitude():
    g = TofGeometry()
    f = g.horizontal(0.0, 12.0).reshape(-1)
    frame = TofFrame(front=tuple(Zone(ZONE_VALID, int(round(3000 / v)))
                                 for v in f))
    assert all(z.state == ZONE_VALID
               for z in gate_zones(frame, 3.0, g, 0.0, 12.0, 0.05).front)


def test_a_zone_on_the_person_is_used():
    g = TofGeometry()
    obs, crouched, _ = decide(uniform(g, 3.1), 3.0)
    assert not crouched and obs.source == "tof"
    assert obs.range_m == pytest.approx(3.1, abs=0.01)


@pytest.mark.parametrize("seen", [3.5, 2.2])
def test_a_wall_behind_or_a_neighbour_in_front_is_not_the_person(seen):
    obs, crouched, _ = decide(uniform(TofGeometry(), seen), 3.0)
    assert not crouched and obs.source == "camera"
    assert obs.range_m == pytest.approx(3.0)


# --------------------------------------- rule 3: camera as the metric range --
@pytest.mark.parametrize("frame", [None, "stale", "blind"])
def test_with_no_usable_zone_the_camera_range_is_used(frame):
    g = TofGeometry()
    age = 0.0
    f = None
    if frame == "stale":
        f, age = uniform(g, 3.0), 0.5
    elif frame == "blind":
        f = uniform(g, 3.0, ZONE_INVALID)
    obs, crouched, note = decide(f, 3.0, age_s=age)
    assert not crouched and obs.source == "camera" and obs.sigma_m == 0.09
    assert note


def test_the_camera_standing_in_for_the_tof_is_not_a_range_source_change():
    rig = Rig()
    box = box_at(rig.cam, 3.0)
    for _ in range(40):
        rig.step(box, uniform(rig.geom, 3.0))
    assert rig.c.range_source == "tof"
    p = float(rig.c.kf.P[2, 2])
    rig.step(box, uniform(rig.geom, 3.6))           # gated out
    assert rig.c.range_source == "camera"
    assert float(rig.c.kf.P[2, 2]) < p + 0.05       # not inflated


# ------------------------------------------------------- rule 1: a crouch --
def test_a_crouch_offers_no_metric_range():
    obs, crouched, _ = decide(uniform(TofGeometry(), 3.0), 4.0, r_ground=3.0)
    assert obs is None and crouched


def test_just_under_the_crouch_ratio_is_still_upright():
    obs, crouched, _ = decide(uniform(TofGeometry(), 3.8), 3.8, r_ground=3.0)
    assert not crouched and obs is not None


def test_the_follow_law_takes_the_ground_plane_in_a_crouch():
    rig = Rig()
    stand, crouch = box_at(rig.cam, 3.0), box_at(rig.cam, 3.0, top=1.05)
    for _ in range(40):
        rig.step(stand, uniform(rig.geom, 3.0))
    for _ in range(30):
        cmd = rig.step(crouch, uniform(rig.geom, 3.0))
    assert rig.c.range_source == "ground" and not rig.c.posture_upright
    assert rig.c.range_est_m == pytest.approx(3.0, rel=0.05)
    assert cmd.pitch <= 0.0


# ----------------------------------------------------------- crouch onset --
def feed(d, r_box, r_ground, n, t0=0.0):
    """Feeds n frames of constant or callable ranges; returns the next time."""
    for i in range(n):
        t = t0 + i * DT
        b = r_box(t) if callable(r_box) else r_box
        g = r_ground(t) if callable(r_ground) else r_ground
        d.update(t, b, g)
    return t0 + n * DT


def test_feet_baseline_absorbs_a_wrong_height():
    d = FeetCheck()
    feed(d, 3.6, 3.0, 90)                               # box reads 20 % long
    assert d.baseline == pytest.approx(1.20, rel=0.01)
    assert not d.holding


@pytest.mark.parametrize("speed", [0.8, 1.2, 1.5])
def test_a_walk_away_never_starts_a_hold(speed):
    d = FeetCheck()
    t = feed(d, 3.0, 3.0, 30)
    walk = lambda u: 3.0 + speed * (u - t)              # noqa: E731
    for i in range(45):
        u = t + i * DT
        assert not d.update(u, walk(u), walk(u))


def test_a_box_rise_with_still_feet_starts_a_hold():
    d = FeetCheck()
    t = feed(d, 3.0, 3.0, 30)
    held = [d.update(t + i * DT, 3.0 + 2.5 * i * DT, 3.0) for i in range(12)]
    assert any(held)
    assert held.index(True) <= 8                        # within 0.3 s


def test_a_fast_move_the_feet_confirm_ends_the_hold():
    d = FeetCheck()
    t = feed(d, 3.0, 3.0, 30)
    fast = lambda u: 3.0 + 2.2 * (u - t)                # noqa: E731
    held = [d.update(t + i * DT, fast(t + i * DT), fast(t + i * DT))
            for i in range(25)]
    assert any(held) and not held[-1]


def test_the_hold_ends_when_the_box_stops_rising():
    d = FeetCheck()
    t = feed(d, 3.0, 3.0, 30)
    for i in range(10):
        d.update(t + i * DT, 3.0 + 2.5 * i * DT, 3.0)
    assert d.holding
    u = t + 10 * DT
    for i in range(10):
        d.update(u + i * DT, 3.0 + 2.5 * 9 * DT, 3.0)
    assert not d.holding


def test_the_hold_has_a_time_limit():
    d = FeetCheck(max_hold_s=0.3)
    t = feed(d, 3.0, 3.0, 30)
    held = [d.update(t + i * DT, 3.0 + 2.5 * i * DT, 3.0) for i in range(40)]
    first = held.index(True)
    assert not held[first + 11]


def test_the_baseline_is_frozen_during_a_crouch():
    d = FeetCheck()
    t = feed(d, 3.0, 3.0, 30)
    base = d.baseline
    feed(d, 5.0, 3.0, 150, t0=t)
    assert d.baseline == pytest.approx(base, rel=0.02)


def test_feet_out_of_view_end_the_hold():
    d = FeetCheck()
    t = feed(d, 3.0, 3.0, 30)
    for i in range(10):
        d.update(t + i * DT, 3.0 + 2.5 * i * DT, 3.0)
    assert d.holding
    assert not d.update(t + 10 * DT, 3.5, None)


def scripted_crouch(rig, tof=True, frames=24):
    """Stands, then the head drops to 60 % of its height over 0.8 s with the
    feet still; returns (commands, holding flags) from the crouch's start."""
    frame = uniform(rig.geom, 3.0) if tof else None
    for _ in range(60):
        rig.step(box_at(rig.cam, 3.0), frame)
    cmds, held = [], []
    for k in range(1, frames + 1):
        top = PERSON * (1.0 - 0.4 * k / frames)
        cmds.append(rig.step(box_at(rig.cam, 3.0, top=top), frame))
        held.append(rig.c.crouch_onset or not rig.c.posture_upright)
    for _ in range(30):
        cmds.append(rig.step(box_at(rig.cam, 3.0, top=PERSON * 0.6), frame))
        held.append(rig.c.crouch_onset or not rig.c.posture_upright)
    return cmds, held


@pytest.mark.parametrize("tof", [True, False])
def test_no_forward_command_once_the_crouch_is_seen(tof):
    rig = Rig()
    cmds, held = scripted_crouch(rig, tof=tof)
    first = held.index(True)
    assert first <= 12                                  # within 0.4 s
    assert not rig.c.posture_upright
    assert all(c.pitch <= 0.0 for c in cmds[first:])


def test_the_hold_takes_forward_pitch_off_a_crouch():
    on, off = Rig(), Rig(feet_check_enabled=False)
    with_rule = scripted_crouch(on, tof=False)[0]
    without = scripted_crouch(off, tof=False)[0]
    area = lambda cs: sum(max(c.pitch, 0.0) for c in cs)    # noqa: E731
    assert area(with_rule) < 0.7 * area(without)


def test_onset_does_not_stop_the_aircraft_following_a_walk():
    rig = Rig()
    rs = np.linspace(3.0, 4.5, 45)
    for _ in range(45):
        rig.step(box_at(rig.cam, 3.0))
    cmds = [rig.step(box_at(rig.cam, float(r))) for r in rs]
    assert rig.c.posture_upright and not rig.c.crouch_onset
    assert max(c.pitch for c in cmds) > 3.0


def test_following_resumes_after_standing_up():
    rig = Rig()
    scripted_crouch(rig, tof=False)
    for _ in range(30):
        rig.step(box_at(rig.cam, 3.0))
    assert rig.c.posture_upright
    rs = np.linspace(3.0, 4.5, 45)
    assert max(rig.step(box_at(rig.cam, float(r))).pitch for r in rs) > 3.0


def test_a_new_track_starts_a_new_baseline():
    rig = Rig()
    for _ in range(30):
        rig.step(box_at(rig.cam, 3.0))
    assert rig.c._feet.baseline is not None
    rig.step(box_at(rig.cam, 3.0, top=1.5), tid=2)      # someone shorter
    assert rig.c._feet.baseline is None


def test_reset_clears_the_feet_check():
    rig = Rig()
    scripted_crouch(rig, tof=False)
    rig.c.reset()
    assert rig.c._feet.baseline is None and not rig.c.crouch_onset


# ------------------------------------------------- one implementation only --
def test_the_onboard_app_has_no_range_rule_of_its_own():
    src = open(os.path.join(VISION, "maixcam", "main.py")).read()
    assert "tof_range" not in src and "metric_range" not in src
    assert "tof_geometry=self.tof_geometry" in src
