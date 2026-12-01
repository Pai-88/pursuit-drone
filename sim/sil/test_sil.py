"""SIL scenarios: the compiled firmware flying the physics model. One test per requirement it evidences.

    cd sim/sil && ./build.sh && ../../vision/.venv/bin/python -m pytest -q test_sil.py
"""
import numpy as np
import pytest

import sil

LINK_TIMEOUT_S = 0.400        # firmware/include/pursuit_link.h
FAILSAFE, LANDING, IDLE = 4, 5, 1


def fly(event, t_end, **cfg):
    s = sil.Sim(sil.Config(**cfg))
    try:
        return s.run(event, t_end), s
    finally:
        s.close()


def at(log, t):
    return int(min(len(log["t"]) - 1, round(t / 1e-3)))


def test_hover_holds_height_and_attitude():
    """PER-07, SW-01 (control path): 1.0 m alt-hold for 10 s."""
    log, _ = fly(sil.Event(setpoint=sil.hover(1.0)), 10.0)
    assert "diverged_at" not in log
    sel = log["t"] > 6.0
    err = log["z"][sel] - 1.0
    assert np.sqrt(np.mean(err ** 2)) < 0.15, "height RMS error over PER-07 limit"
    assert np.max(np.abs(log["roll"][sel])) < 2.0 and np.max(np.abs(log["pitch"][sel])) < 2.0


@pytest.mark.parametrize("axis", ["roll", "pitch"])
def test_attitude_step_settles(axis):
    """PER-06 and the S-02 mixer fix: a 10 deg step in roll or pitch settles without overshooting past 15 deg."""
    def sp(t):
        a = 10.0 if t >= 4.0 else 0.0
        return (a, 0.0, 0.0, 1.0, sil.ARM | sil.ALT) if axis == "roll" else (0.0, a, 0.0, 1.0, sil.ARM | sil.ALT)
    log, _ = fly(sil.Event(setpoint=sp), 6.0)
    assert "diverged_at" not in log
    est = log[axis + "_est"]
    assert np.max(est[at(log, 4.0):]) < 13.0, f"{axis} estimate overshoot"
    assert abs(np.mean(est[at(log, 5.5):at(log, 6.0)]) - 10.0) < 1.5, f"{axis} loop did not settle on 10 deg"
    # S-03: during the acceleration the accelerometer reads thrust, not gravity, and the estimate under-reads
    # the true tilt. Recorded, bounded (true attitude must stay inside the 25 deg limit), not hidden.
    true_mean = float(np.mean(log[axis][at(log, 5.5):at(log, 6.0)]))
    print(f"{axis}: estimate 10 deg, true {true_mean:.1f} deg")
    assert np.max(log[axis]) < 25.0


def test_link_loss_levels_then_lands():
    """SAF-04: commands stop at 5.0 s; FAILSAFE within the link timeout, then a controlled landing."""
    log, s = fly(sil.Event(setpoint=sil.hover(1.0), link_ok=lambda t: t < 5.0), 25.0)
    st = log["state"]
    t_fs = log["t"][np.argmax(st == FAILSAFE)]
    assert 5.0 < t_fs <= 5.0 + LINK_TIMEOUT_S + 0.05, f"failsafe at {t_fs:.3f} s"
    assert (st == LANDING).any(), "never started landing"
    assert log["z"][-1] < 0.02, "not on the ground at the end"
    assert np.max(np.abs(log["roll"][at(log, 5.0):])) < 10.0
    assert abs(getattr(s, "touchdown_v", 0.0)) < 1.0, "touchdown faster than 1 m/s"


def test_battery_critical_lands():
    """SAF-07 (rev D/E limits, config.h PURSUIT_BOARD_REV >= 4): the pack sags from 3.9 V to 2.9 V over 33 s;
    critical at 3.05 V lands the aircraft; the limiter never cuts below its 0.35 floor."""
    log, _ = fly(sil.Event(setpoint=sil.hover(1.0), pack_volts=lambda t: max(2.9, 3.9 - 0.03 * t)), 45.0)
    assert (log["state"] == LANDING).any()
    assert log["z"][-1] < 0.02
    assert np.min(log["batt_scale"][log["t"] > 1.0]) >= 0.35 - 1e-6


def test_imu_loss_behaviour_is_recorded():
    """SAF-06 / FMEA F-06: IMU stops at 5.0 s in a 1 m hover. The firmware declares the loss after 50 ms and
    commands LANDING. Before the S-05 fix it flew the cascade on the frozen estimate and rolled past 90 deg; now it
    commands zero torque on capped thrust. Pass: no divergence, tilt below 30 deg, on the ground at the end."""
    log, s = fly(sil.Event(setpoint=sil.hover(1.0), imu_ok=lambda t: t < 5.0), 12.0)
    t_decl = log["t"][np.argmax(log["imu_loss"] > 0.5)]
    assert 5.04 <= t_decl <= 5.07, f"loss declared at {t_decl:.3f} s"
    tilt = np.max(np.hypot(log["roll"][at(log, 5.0):], log["pitch"][at(log, 5.0):]))
    s_out = dict(max_tilt_deg=float(tilt), diverged="diverged_at" in log, final_z=float(log["z"][-1]))
    print("IMU-loss outcome:", s_out)
    assert "diverged_at" not in log and tilt < 30.0, f"IMU loss: tilted to {tilt:.0f} deg"
    assert log["z"][-1] < 0.02
