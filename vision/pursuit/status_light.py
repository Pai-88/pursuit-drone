"""The laptop's half of the status light ("living light").

A strip of 10 LEDs on the canopy ridge shows the person being followed what the
drone thinks. The laptop only makes a CLAIM, carried in every command
(`Command.light`, `Command.light_rgb`). The companion decides what is shown
(firmware/src/companion/status_light.cpp): its own state wins, and LOCKED is
shown only in FOLLOW with a fresh command that also carries FLAG_LOCKED.

The laptop's rules, all here so every command builder uses the same ones:

  lock LOCKED, unambiguous      LIGHT_LOCKED, in the person's gallery colour
  COASTING, or ambiguous        LIGHT_UNSURE
  anything else                 LIGHT_SEARCHING
  operator steering (ASSIST /   LIGHT_PILOT
  MANUAL)
  a HOLD the laptop invents     never LOCKED: SEARCHING stays SEARCHING,
  (pump stall, bad frame)       everything else becomes UNSURE

and the HUD swatch mirrors what the companion reports it is showing
(Telemetry.light), not what the laptop asked for.
"""
from __future__ import annotations

import colorsys
import dataclasses

from .protocol import (FLAG_LOCKED, LIGHT_LOCKED, LIGHT_NONE, LIGHT_PILOT,
                       LIGHT_SEARCHING, LIGHT_UNSURE, SHOW_ALERT,
                       SHOW_BATTERY, SHOW_GROUND, SHOW_HANDBACK, SHOW_LOCKED,
                       SHOW_NAMES, SHOW_OFF, SHOW_PILOT, SHOW_SEARCHING,
                       SHOW_UNSURE, Command)

DEFAULT_RGB = (0, 255, 255)          # cyan

NAMED_COLOURS = {
    "cyan": (0, 255, 255),
    "green": (0, 255, 0),
    "blue": (0, 64, 255),
    "magenta": (255, 0, 255),
    "purple": (140, 0, 255),
    "teal": (0, 255, 140),
    "lime": (140, 255, 0),
    "pink": (255, 0, 140),
}


def _reserved(rgb) -> str | None:
    """Why a colour may not be a person's colour, or None if it may.

    Red means trouble, amber means unsure, white means searching / on the
    ground. A person whose colour looked like one of those would read LOCKED
    as something else, so those hues and pale colours are refused."""
    r, g, b = (c / 255.0 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if v < 0.25:
        return "too dark to read in daylight"
    if s < 0.6:
        return "too close to white (searching / on the ground)"
    deg = h * 360.0
    if deg >= 330.0 or deg < 20.0:
        return "too close to red (trouble)"
    if 20.0 <= deg < 65.0:
        return "too close to amber (unsure)"
    return None


def parse_colour(value) -> tuple[int, int, int]:
    """'cyan', '#00C8FF', '00c8ff' or an (r, g, b) triple -> (r, g, b).

    Raises ValueError for anything unreadable or reserved."""
    if isinstance(value, (tuple, list)):
        if len(value) != 3:
            raise ValueError(f"colour needs 3 components, got {value!r}")
        rgb = tuple(int(c) for c in value)
    else:
        text = str(value).strip().lower()
        if text in NAMED_COLOURS:
            rgb = NAMED_COLOURS[text]
        else:
            hexs = text.lstrip("#")
            if len(hexs) != 6 or any(c not in "0123456789abcdef" for c in hexs):
                raise ValueError(
                    f"colour {value!r}: use a name ({', '.join(NAMED_COLOURS)})"
                    f" or #RRGGBB")
            rgb = tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))
    if any(not 0 <= c <= 255 for c in rgb):
        raise ValueError(f"colour {value!r}: components must be 0..255")
    why = _reserved(rgb)
    if why:
        raise ValueError(f"colour {value!r} is {why}; pick another")
    return rgb  # type: ignore[return-value]


def light_from_lock(lock) -> int:
    """The laptop's claim for one frame's LockResult (or None)."""
    if lock is None:
        return LIGHT_SEARCHING
    from .lock import LockState         # local: lock.py pulls in numpy models
    if bool(getattr(lock, "ambiguous", False)):
        return LIGHT_UNSURE
    if lock.state is LockState.LOCKED:
        return LIGHT_LOCKED
    if lock.state is LockState.COASTING:
        return LIGHT_UNSURE
    return LIGHT_SEARCHING


def with_light(cmd: Command, light: int, rgb=DEFAULT_RGB) -> Command:
    """A copy of `cmd` carrying the claim. LOCKED is only kept when the
    command itself has FLAG_LOCKED: two fields that disagree say UNSURE."""
    if light == LIGHT_LOCKED and not (cmd.flags & FLAG_LOCKED):
        light = LIGHT_UNSURE
    colour = tuple(rgb) if light == LIGHT_LOCKED else (0, 0, 0)
    return dataclasses.replace(cmd, light=int(light), light_rgb=colour)


def held_light(light: int) -> int:
    """The claim on a HOLD the laptop substitutes (vision stalled or a bad
    frame): never LOCKED. SEARCHING stays SEARCHING, the rest is UNSURE."""
    if light in (LIGHT_NONE, LIGHT_SEARCHING):
        return LIGHT_SEARCHING
    return LIGHT_UNSURE


# ----------------------------------------------------------------- HUD ----
_SWATCH_RGB = {
    SHOW_OFF: (40, 40, 40),
    SHOW_GROUND: (90, 90, 90),
    SHOW_SEARCHING: (230, 230, 230),
    SHOW_UNSURE: (255, 110, 0),
    SHOW_PILOT: (230, 230, 230),
    SHOW_ALERT: (255, 0, 0),
    SHOW_BATTERY: (255, 0, 0),
    SHOW_HANDBACK: (255, 0, 0),
}

# How each pattern moves, for the swatch label (the swatch itself animates).
SHOW_MOTION = {
    SHOW_OFF: "dark", SHOW_GROUND: "dim", SHOW_SEARCHING: "breathing",
    SHOW_LOCKED: "steady", SHOW_UNSURE: "steady", SHOW_PILOT: "dashed",
    SHOW_ALERT: "slow pulse", SHOW_BATTERY: "fast blink",
    SHOW_HANDBACK: "solid",
}


def swatch(show: int | None, locked_rgb=DEFAULT_RGB,
           t: float = 0.0) -> tuple[tuple[int, int, int], str]:
    """(BGR colour, label) for the HUD at time t seconds.

    `show` is Telemetry.light, what the companion says it is showing; None
    means no telemetry, drawn as a grey '?' rather than guessed."""
    import math
    if show is None:
        return (60, 60, 60), "UNKNOWN (no telemetry)"
    if show == SHOW_LOCKED:
        rgb = tuple(locked_rgb) if any(locked_rgb) else DEFAULT_RGB
    else:
        rgb = _SWATCH_RGB.get(show, (255, 110, 0))
    k = 1.0
    if show == SHOW_SEARCHING:
        k = 0.25 + 0.75 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0))
    elif show == SHOW_ALERT:
        k = 0.15 + 0.85 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 2.0))
    elif show == SHOW_BATTERY:
        k = 1.0 if (t % 0.5) < 0.25 else 0.1
    r, g, b = (int(c * k) for c in rgb)
    name = SHOW_NAMES.get(show, f"?{show}")
    return (b, g, r), f"{name} {SHOW_MOTION.get(show, '')}".rstrip()
