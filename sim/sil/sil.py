"""Software-in-the-loop flight simulation for PURSUIT-1.

The firmware's flight objects (state machine, Madgwick estimator, battery filter and limiter, altitude hold, angle
and rate PIDs, mixer) run from libsil.dylib, compiled from firmware/src by build.sh. Python supplies:

  - plant: sim/flight/quadrotor.py rotational dynamics (FLU, motor lag, quadratic thrust, drag torque) plus
    translation (thrust along body z, gravity, linear drag) and a ground contact;
  - sensors: gyro (deg/s) and accelerometer (specific force, in g) in body FLU, with white noise and bias;
    fused height with noise and a 30 Hz update; pack voltage from a profile;
  - commands: real protocol packets from vision/pursuit/protocol.py at 30 Hz, as the laptop sends them.

Loop: 1 kHz, the firmware's LOOP_HZ. Units SI except angles in degrees where the firmware uses degrees.
"""
from __future__ import annotations

import ctypes, os, sys
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "sim", "flight"))
sys.path.insert(0, os.path.join(ROOT, "vision"))
from quadrotor import Airframe, Quadrotor          # noqa: E402
from pursuit.protocol import Command                # noqa: E402
from pursuit import protocol as P                   # noqa: E402

G = 9.80665


class PhysQuadrotor(Quadrotor):
    """quadrotor.py with the roll and yaw moment signs taken from first principles.

    FLU body, M1 front-left (x +a, y +a), M2 front-right (+a, -a), M3 rear-left (-a, +a), M4 rear-right (-a, -a).
    tau = r x F with F = (0, 0, T):  tau_x = y T,  tau_y = -x T.
      roll:  left motors (y = +a) give +tau_x          ->  tau_x = a ((t1 + t3) - (t2 + t4))
      pitch: front motors (x = +a) give -tau_y         ->  tau_y = a ((t3 + t4) - (t1 + t2))   (unchanged)
      yaw:   a CCW prop (M2, M3) loads the body clockwise (-z); CW props (M1, M4) load it +z
                                                       ->  tau_z = k ((t1 + t4) - (t2 + t3))
    quadrotor.py has tau_x and tau_z with the opposite sign; firmware/test/test_attitude.cpp and the mixer tests
    use the signs above (SIL finding S-01, sim/sil/README.md).
    """

    def step(self, duty_cmd, dt):
        f = self.frame
        duty_cmd = np.clip(np.asarray(duty_cmd, dtype=float), 0.0, 1.0)
        self.duty += (1.0 - np.exp(-dt / f.tau_motor_s)) * (duty_cmd - self.duty)
        t1, t2, t3, t4 = f.thrust_max_n * self.duty ** 2
        tau = np.array([f.arm_m * ((t1 + t3) - (t2 + t4)),
                        f.arm_m * ((t3 + t4) - (t1 + t2)),
                        f.k_drag * ((t1 + t4) - (t2 + t3))])
        w = np.array([self.p, self.q, self.r]); I = np.array([f.Ixx, f.Iyy, f.Izz])
        wdot = (tau - np.cross(w, I * w)) / I
        self.p += wdot[0] * dt; self.q += wdot[1] * dt; self.r += wdot[2] * dt
        cr, sr = np.cos(self.roll), np.sin(self.roll)
        cp_, tp = np.cos(self.pitch), np.tan(self.pitch)
        if abs(cp_) < 1e-6:
            self.diverged = True; return
        self.roll += (self.p + self.q * sr * tp + self.r * cr * tp) * dt
        self.pitch += (self.q * cr - self.r * sr) * dt
        self.yaw += (self.q * sr / cp_ + self.r * cr / cp_) * dt
        if abs(self.roll) > np.pi / 2 or abs(self.pitch) > np.pi / 2 or not np.isfinite(self.roll + self.pitch):
            self.diverged = True


STATE = {0: "BOOT", 1: "IDLE", 2: "ARMED", 3: "FLYING", 4: "FAILSAFE", 5: "LANDING"}


def _lib():
    lib = ctypes.CDLL(os.path.join(HERE, "libsil.dylib"))
    f = ctypes.c_float
    lib.sil_new.restype = ctypes.c_void_p
    lib.sil_new.argtypes = [f, f, f, f]
    lib.sil_free.argtypes = [ctypes.c_void_p]
    lib.sil_packet.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32, ctypes.c_uint32]
    lib.sil_step.argtypes = [ctypes.c_void_p, ctypes.c_uint32, f, ctypes.c_int, f, f, f, f, f, f, f,
                             ctypes.c_int, f, ctypes.POINTER(f)]
    return lib


def rot_flu(roll, pitch, yaw):
    """Body-to-world rotation, ZYX (yaw, pitch, roll), FLU body axes, world z up."""
    cr, sr, cp, sp, cy, sy = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw)
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


@dataclass
class Config:
    mass_kg: float = 0.076            # rev E.1 estimate (LOG.md 3.2)
    lin_drag: float = 0.08            # N per m/s, body translation
    gyro_noise_dps: float = 0.3       # 1-sigma per sample at 1 kHz
    gyro_bias_dps: tuple = (0.02, -0.02, 0.01)   # residual after the boot calibration
    accel_noise_g: float = 0.02
    height_noise_m: float = 0.01
    height_hz: float = 30.0
    cmd_hz: float = 30.0
    seed: int = 1


@dataclass
class Event:
    """Scenario controls as functions of time."""
    setpoint: callable                   # t -> (roll_deg, pitch_deg, yaw_rate_dps, alt_sp, flags)
    link_ok: callable = lambda t: True
    imu_ok: callable = lambda t: True
    pack_volts: callable = lambda t: 4.10


class Sim:
    def __init__(self, cfg: Config = Config()):
        self.cfg = cfg
        self.lib = _lib()
        self.rng = np.random.default_rng(cfg.seed)
        self.q = PhysQuadrotor(frame=Airframe(mass_kg=cfg.mass_kg))
        self.pos = np.zeros(3)
        self.vel = np.zeros(3)
        self.on_ground = True
        self.h = self.lib.sil_new(4.10, 0.0, 0.0, 1.0)
        self.out = (ctypes.c_float * 12)()
        self.seq = 0

    def close(self):
        self.lib.sil_free(self.h)

    def _send(self, now_ms, sp):
        roll, pitch, yaw, alt, flags = sp
        self.seq += 1
        pkt = Command(seq=self.seq, t_ms=now_ms, roll=roll, pitch=pitch, yaw_rate=yaw, alt_sp=alt, flags=flags).pack()
        return self.lib.sil_packet(self.h, pkt, len(pkt), now_ms)

    def run(self, ev: Event, t_end: float, dt: float = 1e-3):
        cfg, q, f = self.cfg, self.q, self.q.frame
        n = int(t_end / dt)
        log = {k: np.zeros(n) for k in ("t", "z", "vz", "x", "y", "roll", "pitch", "yaw", "roll_est", "pitch_est",
                                         "throttle", "state", "m1", "m2", "m3", "m4", "imu_loss", "batt_scale",
                                         "sp_roll", "sp_alt")}
        next_cmd, next_h, h_meas, h_valid = 0.0, 0.0, 0.0, False
        bias = np.array(cfg.gyro_bias_dps)
        for k in range(n):
            t = k * dt
            now_ms = int(round(t * 1000))
            sp = ev.setpoint(t)
            if t >= next_cmd:
                next_cmd += 1.0 / cfg.cmd_hz
                if ev.link_ok(t):
                    self._send(now_ms, sp)
            # sensors
            R = rot_flu(q.roll, q.pitch, q.yaw)
            thrust = f.thrust_max_n * q.duty ** 2
            T = float(np.sum(thrust))
            drag_w = -cfg.lin_drag * self.vel
            if self.on_ground:
                f_spec_b = R.T @ np.array([0, 0, G])           # resting: the floor pushes up
            else:
                f_spec_b = (np.array([0, 0, T]) + R.T @ drag_w) / cfg.mass_kg
            acc_g = f_spec_b / G + self.rng.normal(0, cfg.accel_noise_g, 3)
            gyro = np.array([q.p_dps, q.q_dps, q.r_dps]) + bias + self.rng.normal(0, cfg.gyro_noise_dps, 3)
            if t >= next_h:
                next_h += 1.0 / cfg.height_hz
                h_meas = max(0.0, self.pos[2] + self.rng.normal(0, cfg.height_noise_m))
                h_valid = self.pos[2] < 2.5
            ok = ev.imu_ok(t)
            self.lib.sil_step(self.h, now_ms, dt, int(ok), *gyro, *acc_g, h_meas, int(h_valid),
                              ev.pack_volts(t), self.out)
            o = self.out
            duty = np.array([o[0], o[1], o[2], o[3]])
            # plant: rotation (quadrotor.py) only off the ground
            if self.on_ground:
                q.duty += (1.0 - np.exp(-dt / f.tau_motor_s)) * (np.clip(duty, 0, 1) - q.duty)
                q.p = q.q = q.r = 0.0
            else:
                q.step(duty, dt)
            # translation
            thrust = f.thrust_max_n * q.duty ** 2
            T = float(np.sum(thrust))
            R = rot_flu(q.roll, q.pitch, q.yaw)
            acc = R @ np.array([0, 0, T]) / cfg.mass_kg - np.array([0, 0, G]) - cfg.lin_drag * self.vel / cfg.mass_kg
            if self.on_ground and acc[2] <= 0:
                acc[:] = 0.0; self.vel[:] = 0.0
            else:
                self.on_ground = False
            self.vel += acc * dt
            self.pos += self.vel * dt
            if self.pos[2] <= 0.0 and not self.on_ground:
                self.pos[2] = 0.0
                self.touchdown_v = float(self.vel[2])
                self.vel[:] = 0.0
                self.on_ground = True
                q.roll = q.pitch = 0.0
            for key, val in (("t", t), ("z", self.pos[2]), ("vz", self.vel[2]), ("x", self.pos[0]), ("y", self.pos[1]),
                             ("roll", q.roll_deg), ("pitch", q.pitch_deg), ("yaw", q.yaw_deg), ("roll_est", o[4]),
                             ("pitch_est", o[5]), ("throttle", o[7]), ("state", o[8]), ("m1", o[0]), ("m2", o[1]),
                             ("m3", o[2]), ("m4", o[3]), ("imu_loss", o[9]), ("batt_scale", o[11]),
                             ("sp_roll", sp[0]), ("sp_alt", sp[3])):
                log[key][k] = val
            if q.diverged:
                for key in log: log[key] = log[key][:k + 1]
                log["diverged_at"] = t
                break
        return log


ARM, LOCK, ALT = P.FLAG_ARMED, P.FLAG_LOCKED, P.FLAG_ALT_HOLD


def hover(alt=1.0, roll=0.0, t_roll=None):
    def sp(t):
        r = roll if (t_roll is not None and t >= t_roll) else 0.0
        return (r, 0.0, 0.0, alt, ARM | ALT)
    return sp
