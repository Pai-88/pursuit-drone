"""Consent records, device enrolment checks, the people-counted false-accept
bound and the device profile (review items 35, 49, 50 and FRONTIER 6.3)."""
from __future__ import annotations

import datetime as dt
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

TESTS = os.path.dirname(os.path.abspath(__file__))
VISION = os.path.dirname(TESTS)
sys.path[:0] = [VISION, TESTS]

import fake_maix                                                 # noqa: E402

from pursuit import consent, fareval                             # noqa: E402
from pursuit.gallery import Gallery, Identity                    # noqa: E402

TODAY = dt.date(2026, 12, 1)


def unit(seed, d=64):
    v = np.random.default_rng(seed).normal(size=d).astype(np.float32)
    return v / np.linalg.norm(v)


def near(v, cos, seed):
    n = unit(seed, len(v))
    n -= (n @ v) * v
    n /= np.linalg.norm(n)
    out = cos * v + np.sqrt(1 - cos ** 2) * n
    return (out / np.linalg.norm(out)).astype(np.float32)


def test_consent_lines_gate_loading_and_a_removal_withdraws(tmp_path):
    g = Gallery(str(tmp_path))
    g.save("ann", np.stack([unit(1), unit(2)]))
    strict = Gallery(str(tmp_path), require_consent=True)
    assert strict.load_all() == 0 and "no consent" in strict.refused["ann"]
    with pytest.raises(ValueError):
        consent.log_event(str(tmp_path), "ann", "enrol", "", "enrol", True,
                          "2027-01-01")                   # no reference
    with pytest.raises(ValueError):
        consent.log_event(str(tmp_path), "ann", "enrol", "R1", "enrol",
                          False, "2027-01-01")            # not an adult
    consent.log_event(str(tmp_path), "ann", "enrol", "R1", "enrol+follow",
                      True, "2027-01-01", today=TODAY)
    assert consent.current(str(tmp_path), "ann", today=TODAY)[0] is not None
    assert consent.current(str(tmp_path), "ann",
                           today=dt.date(2027, 2, 1))[0] is None
    consent.log_event(str(tmp_path), "ann", "remove", today=TODAY)
    assert consent.current(str(tmp_path), "ann", today=TODAY)[0] is None


def test_matching_uses_only_the_evaluated_domains(tmp_path):
    """IDML-08: an fpv vector cannot lift a score over the threshold."""
    target = unit(5)
    ident = Identity("a", np.stack([near(target, 0.1, 1),
                                    near(target, 0.1, 2), target]),
                     domains=["webcam", "webcam", "fpv"])
    g = Gallery(str(tmp_path))
    g.identities["a"] = ident
    assert g.best_match(target, restrict="a")[1] < 0.36
    g.match_domains = None
    assert g.best_match(target, restrict="a")[1] > 0.36


def test_device_enrolment_vets_samples_and_logs_consent(tmp_path):
    fake_maix.install()
    try:
        from maixcam import enroll
    finally:
        fake_maix.uninstall()
    owner = unit(7)
    g = Gallery(str(tmp_path), match_domains=("maixcam",))
    good = np.stack([near(owner, 0.9, i) for i in range(6)])
    path = enroll.save(g, "owner", good, 0.36, "R9", "enrol+follow",
                       "2027-01-01", height_m=1.75)
    assert os.path.exists(path)
    assert g.identities["owner"].domains == ["maixcam"] * 6
    assert consent.current(str(tmp_path), "owner")[0]["consent_ref"] == "R9"
    mixed = np.concatenate([good[:3], np.stack([unit(99)])])
    with pytest.raises(ValueError):
        enroll.save(g, "owner", mixed, 0.36, "R9", "enrol", "2027-01-01")

    class F:
        def __init__(self, t):
            self.exposure_s = t
    frames = iter([F(i * 0.1) for i in range(40)])
    people = {"n": 1}
    q = SimpleNamespace(ok=True, reason="")
    got = enroll.collect(
        lambda: next(frames),
        lambda f: [SimpleNamespace(xyxy=(0, 0, 1, 1))] * people["n"],
        lambda box, t: object(),
        lambda crop: (SimpleNamespace(embedding=owner, quality=q), ""),
        n=4, gap_s=0.5, say=lambda *_: None)
    assert len(got) == 4


def test_false_accepts_are_counted_over_people():
    owner = unit(3)
    gal = {"owner": np.stack([near(owner, 0.92, 10 + i) for i in range(5)])}
    imp = np.stack([unit(100 + i) for i in range(30)]
                   + [near(owner, 0.95, 77)] * 10)       # one look-alike,
    people = [f"p{i}" for i in range(30)] + ["twin"] * 10  # ten pictures
    groups = {p: ("g1" if i % 2 else "g2")
              for i, p in enumerate(sorted(set(people)))}
    r = fareval.report(gal, imp, people, 0.36, groups)
    o = r["persons"]["owner"]
    assert r["impostor_people"] == 31
    assert o["false_accept_images"] == 10 and o["false_accept_people"] == 1
    assert o["far_people"] == pytest.approx(1 / 31)
    assert o["genuine_kept"] == 1.0
    zero = fareval.report(gal, imp[:30], people[:30], 0.36)
    assert zero["persons"]["owner"]["bound_people"] == pytest.approx(3 / 30)
    assert sum(v["people"] for v in o["groups"].values()) == 31


def test_device_profile_loads_with_placeholders_and_rejects_unknown_keys(
        tmp_path):
    from maixcam.settings import load_settings
    cfg, dev = load_settings(os.path.join(VISION, "configs",
                                          "maixcam_device.yaml"))
    assert dev.faces.thresholds_validated is False
    assert cfg.lock.reacquire_enabled is False
    assert cfg.lock.acquire_on_ground_only and cfg.lock.acquire_needs_accept
    assert not cfg.lock.transfer_while_armed
    assert cfg.control.video_latency_s == 0.0
    assert cfg.face.match_thres == 0.36 and cfg.face.veto_thres == 0.15
    assert dev.uart.device == "/dev/ttyS1"
    assert dev.uart.pins == {"A18": "UART1_RX", "A19": "UART1_TX"}
    bad = tmp_path / "bad.yaml"
    bad.write_text("device:\n  uart:\n    port: /dev/ttyS0\n")
    with pytest.raises(KeyError):
        load_settings(str(bad))
    bad.write_text("pursuit:\n  control:\n    standoff_m: 1.0\n")
    with pytest.raises(ValueError):
        load_settings(str(bad))
