#!/usr/bin/env python3
"""Emit the firmware's copy of the wire formats from `pursuit/protocol.py`.

Two implementations of one packet layout is how you get a drone that flies
sideways: someone adds a field on the Python side, the C struct still parses,
and every value after the insertion point is silently shifted. So the C header
is generated, never hand-edited.

Laptop link (protocol version 2). The field table below is a second
description of the layout, so `check_layout()` compares it with the Python
struct format field by field: the same number of fields, the same type at
each position, and the same byte offset for each one (not only the same total
size, which two swapped fields of equal width would still pass). Change one
side without the other and the generator fails here rather than in the air.

Onboard link (protocol version 3, MaixCAM <-> companion over the UART). Its
field tables live in protocol.py with each field's unit and scale, the format
strings there are derived from them, and the C structs here are written from
the same tables, so there is one description and nothing to drift. What is
checked here instead: every table starts with magic and version and ends with
the CRC, names are unique, every payload length is distinct and fits the
frame's length byte, and the line load at 460800 baud is 15 % or less.

    python gen_protocol_header.py            # write firmware/include/pursuit_link.h
    python gen_protocol_header.py --check    # verify only, non-zero if stale
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pursuit import protocol as P  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.normpath(
    os.path.join(ROOT, "..", "firmware", "include", "pursuit_link.h"))

# (C type, name, bytes, comment), in wire order.
CMD_FIELDS = [
    ("uint16_t", "magic",    2, "PURSUIT_CMD_MAGIC"),
    ("uint8_t",  "version",  1, "PURSUIT_PROTOCOL_VERSION"),
    ("uint8_t",  "flags",    1, "PURSUIT_FLAG_*"),
    ("uint32_t", "seq",      4, "monotonic, wraps"),
    ("uint32_t", "t_ms",     4, "sender clock, for latency"),
    ("float",    "roll",     4, "deg, + = right wing down"),
    ("float",    "pitch",    4, "deg, + = nose down / forward"),
    ("float",    "yaw_rate", 4, "deg/s, + = clockwise from above"),
    ("float",    "alt_sp",   4, "m AGL if ALT_HOLD, else throttle 0..1"),
    ("uint8_t",  "light",    1, "PURSUIT_LIGHT_*: the laptop's lock claim"),
    ("uint8_t",  "light_r",  1, "target colour for LOCKED, 0,0,0 = default"),
    ("uint8_t",  "light_g",  1, ""),
    ("uint8_t",  "light_b",  1, ""),
    ("uint16_t", "crc",      2, "CRC-16/CCITT-FALSE over bytes [0, size-2)"),
]

TELEM_FIELDS = [
    ("uint16_t", "magic",    2, "PURSUIT_TELEM_MAGIC"),
    ("uint8_t",  "version",  1, "PURSUIT_PROTOCOL_VERSION"),
    ("uint8_t",  "state",    1, "PURSUIT_STATE_*"),
    ("uint32_t", "seq",      4, ""),
    ("uint32_t", "t_ms",     4, ""),
    ("float",    "vbat",     4, "V, loaded pack (companion: MSP_ANALOG)"),
    ("float",    "alt",      4, "m AGL, range-derived height"),
    ("float",    "roll",     4, "deg"),
    ("float",    "pitch",    4, "deg"),
    ("float",    "yaw",      4, "deg"),
    ("uint16_t", "loop_hz",  2, "measured: loop Hz; companion: FC replies/s"),
    ("uint8_t",  "light",    1, "PURSUIT_SHOW_*: pattern the strip shows"),
    ("int8_t",   "temp_c",   1, "chip deg C, PURSUIT_TEMP_UNKNOWN if none"),
    ("uint16_t", "crc",      2, ""),
]


# C type -> struct format code, for check_layout().
_CODES = {"uint8_t": "B", "int8_t": "b", "uint16_t": "H", "int16_t": "h",
          "uint32_t": "I", "int32_t": "i", "float": "f"}


def layout_errors(fields, fmt: str) -> list[str]:
    """Every way the field table disagrees with a struct format string.

    `fmt` is a protocol.py format such as "<HBBIIffffBBBBH": one code per
    field, little-endian, no padding."""
    import struct
    order, codes = fmt[0], fmt[1:]
    errors = []
    if order not in "<=":
        errors.append(f"format {fmt!r} is not little-endian/unpadded")
    if len(codes) != len(fields):
        errors.append(f"{len(fields)} fields in the table, {len(codes)} in "
                      f"{fmt!r}")
    offset = 0
    for i, (ctype, fname, nbytes, _) in enumerate(fields):
        want = _CODES.get(ctype)
        if want is None:
            errors.append(f"{fname}: unknown C type {ctype}")
            continue
        if struct.calcsize("<" + want) != nbytes:
            errors.append(f"{fname}: {ctype} is not {nbytes} bytes")
        if i < len(codes):
            if codes[i] != want:
                errors.append(f"{fname} (field {i}): table says {ctype} "
                              f"({want}), format has {codes[i]!r}")
            py_off = struct.calcsize("<" + codes[:i])
            if py_off != offset:
                errors.append(f"{fname}: offset {offset} in the table, "
                              f"{py_off} in the format")
        offset += nbytes
    if offset != struct.calcsize(fmt):
        errors.append(f"table is {offset} B, format is "
                      f"{struct.calcsize(fmt)} B")
    return errors


def onboard_errors(fields, fmt: str) -> list[str]:
    """Every way an onboard field table breaks the rules of the payloads."""
    import struct
    errors = []
    names = [f.name for f in fields]
    if len(set(names)) != len(names):
        errors.append(f"duplicate field names in {names}")
    for f in fields:
        if f.code not in P.C_TYPES:
            errors.append(f"{f.name}: unknown struct code {f.code!r}")
        if f.count < 1:
            errors.append(f"{f.name}: count {f.count}")
        if "*/" in f.doc or "*/" in f.unit:
            errors.append(f"{f.name}: '*/' would end the C comment")
    if fields[0][:2] != ("magic", "H") or fields[1][:2] != ("version", "B"):
        errors.append("a payload starts with uint16 magic, uint8 version")
    if fields[-1][:2] != ("crc", "H") or fields[-1].count != 1:
        errors.append("a payload ends with its uint16 CRC")
    if fmt != P.format_of(fields):
        errors.append(f"format {fmt!r} is not the table's "
                      f"{P.format_of(fields)!r}")
    if struct.calcsize(fmt) > 255:
        errors.append(f"{struct.calcsize(fmt)} B does not fit the frame's "
                      f"length byte")
    return errors


def check_layout() -> None:
    errors = ([f"command: {e}" for e in layout_errors(CMD_FIELDS, P.CMD_FORMAT)]
              + [f"telemetry: {e}"
                 for e in layout_errors(TELEM_FIELDS, P.TELEM_FORMAT)])
    for kind, fields, fmt in (
            ("onboard command", P.ONBOARD_CMD_FIELDS, P.ONBOARD_CMD_FORMAT),
            ("onboard telemetry", P.ONBOARD_TELEM_FIELDS,
             P.ONBOARD_TELEM_FORMAT),
            ("ToF frame", P.TOF_FIELDS, P.TOF_FORMAT)):
        errors += [f"{kind}: {e}" for e in onboard_errors(fields, fmt)]
    lengths = (P.CMD_SIZE, P.TELEM_SIZE) + P.FRAME_LENGTHS
    if len(set(lengths)) != len(lengths):
        errors.append(f"payload lengths are not distinct: {lengths}")
    if errors:
        raise AssertionError("field table does not match protocol.py:\n  "
                             + "\n  ".join(errors))
    P.check_line_load()


def _struct(name: str, fields) -> str:
    width = max(len(t) for t, _, _, _ in fields)
    lines = [f"typedef struct __attribute__((packed)) {{"]
    for ctype, fname, _, comment in fields:
        pad = " " * (width - len(ctype))
        tail = f"  /* {comment} */" if comment else ""
        lines.append(f"    {ctype}{pad} {fname};{tail}")
    lines.append(f"}} {name};")
    return "\n".join(lines)


def _onboard_struct(name: str, fields) -> str:
    """A packed C struct from a protocol.py Field table."""
    width = max(len(P.C_TYPES[f.code]) for f in fields)
    lines = [f"typedef struct __attribute__((packed)) {{"]
    for f in fields:
        ctype = P.C_TYPES[f.code]
        member = f"{f.name}[{f.count}]" if f.count > 1 else f.name
        note = "; ".join(part for part in (f.unit, f.doc) if part)
        tail = f"  /* {note} */" if note else ""
        lines.append(f"    {ctype}{' ' * (width - len(ctype))} {member};{tail}")
    lines.append(f"}} {name};")
    return "\n".join(lines)


def _doc_tail(docs, key) -> str:
    if docs is None:
        return ""
    if key not in docs:
        raise AssertionError(f"no doc for code {key}")
    return f"  /* {docs[key]} */"


def _defines(prefix: str, names: dict, width: int = 26, docs=None) -> str:
    """#defines from a protocol.py code -> name table, in code order."""
    out = []
    for code in sorted(names):
        macro = f"{prefix}{names[code]}"
        value = f"{code}u"
        line = f"#define {macro:<{width}}{value}"
        if docs is not None:
            line = f"{line:<{width + 13}}{_doc_tail(docs, code).lstrip()}"
        out.append(line)
    return "\n".join(out)


def _bits(prefix: str, names: dict, width: int = 30, docs=None) -> str:
    """#defines of single-bit masks from a protocol.py bit -> name table."""
    out = []
    for bit in sorted(names):
        if bit <= 0 or bit & (bit - 1):
            raise AssertionError(f"{prefix}{names[bit]}: {bit} is not one bit")
        macro = f"{prefix}{names[bit]}"
        line = f"#define {macro:<{width}}(1u << {bit.bit_length() - 1})"
        if docs is not None:
            line = f"{line:<{width + 20}}{_doc_tail(docs, bit).lstrip()}"
        out.append(line)
    return "\n".join(out)


def _load_table() -> str:
    load = P.line_load()
    rows = [
        ("MaixCAM -> companion", "commands",
         P.ONBOARD_CMD_HZ, P.frame_bytes(P.ONBOARD_CMD_SIZE)),
        ("companion -> MaixCAM", "telemetry",
         P.ONBOARD_TELEM_HZ, P.frame_bytes(P.ONBOARD_TELEM_SIZE)),
        ("companion -> MaixCAM", "ToF frames",
         P.TOF_HZ, P.frame_bytes(P.TOF_SIZE)),
    ]
    lines = [f" *   {d:<21} {what:<10} {hz:>2} Hz x {n:>3} B framed = "
             f"{hz * n:>4} B/s" for d, what, hz, n in rows]
    lines.append(f" *   load against 46080 B/s each way (calc): to the "
                 f"companion {load.to_companion * 100:.1f} %, to the MaixCAM "
                 f"{load.to_vision * 100:.1f} %,")
    lines.append(f" *   both directions added {load.both * 100:.2f} %; each "
                 f"reading must stay at or under "
                 f"{P.LINE_LOAD_LIMIT * 100:.0f} %.")
    return "\n".join(lines)


def render() -> str:
    check_layout()
    load_table = _load_table()

    return f"""/* pursuit_link.h: PURSUIT-1 wire formats into the companion (XIAO ESP32-S3).
 *
 * GENERATED by vision/gen_protocol_header.py from vision/pursuit/protocol.py.
 * Do not edit by hand: regenerate, or the two ends of the link will disagree
 * about where the fields are and every value past the change will be garbage.
 *
 * Two links:
 *   laptop link   UDP 14550 / 14551, protocol version 2: pursuit_cmd_t and
 *                 pursuit_telem_t (the bench source and the fallback path).
 *   onboard link  MaixCAM Lite <-> companion over the UART at 460800 8N1,
 *                 protocol version 3: pursuit_onboard_cmd_t,
 *                 pursuit_onboard_telem_t and pursuit_tof_t, each in the
 *                 A5 5A frame (second half of this file).
 *
 * Little-endian, packed. The ESP32 is little-endian, so the receive path can
 * memcpy straight into the struct with no byte swapping.
 *
 * Receiver contract, in order:
 *   1. length == sizeof(struct)      3. version == PURSUIT_PROTOCOL_VERSION
 *   2. magic  == expected magic      4. crc matches
 *   5. seq is newer than the last accepted one   (drop stale/reordered)
 *   6. every float is finite                     (isfinite(), not a range test)
 * A packet failing any check is DISCARDED, not clamped. A command you cannot
 * trust is worse than no command: the watchdog below handles absence safely.
 *
 * WATCHDOG: if no valid command arrives for PURSUIT_LINK_TIMEOUT_MS, the
 * firmware must level the aircraft and stop following (brushed: descend;
 * companion: hold briefly, then land, see link_policy.cpp). Do not hold the
 * last command: a stale yaw rate flies it into a wall at constant speed.
 */
#ifndef PURSUIT_LINK_H
#define PURSUIT_LINK_H

#include <stdint.h>

/* This header is included from both C and C++ translation units: the ESP32
 * firmware is C++, and clang accepts C11's _Static_assert in C++ as an
 * extension while GCC does not. Getting this wrong compiles cleanly on a Mac
 * and fails only on the toolchain that actually builds the flight firmware. */
#ifdef __cplusplus
#  define PURSUIT_STATIC_ASSERT(cond, msg) static_assert(cond, msg)
#else
#  define PURSUIT_STATIC_ASSERT(cond, msg) _Static_assert(cond, msg)
#endif

#define PURSUIT_PROTOCOL_VERSION  {P.PROTOCOL_VERSION}u
#define PURSUIT_CMD_MAGIC         0x{P.CMD_MAGIC:04X}u
#define PURSUIT_TELEM_MAGIC       0x{P.TELEM_MAGIC:04X}u
#define PURSUIT_CMD_PORT          {14550}u
#define PURSUIT_TELEM_PORT        {14551}u
#define PURSUIT_LINK_TIMEOUT_MS   {400}u

/* command flags */
#define PURSUIT_FLAG_ARMED     (1u << 0)  /* operator is holding arm      */
#define PURSUIT_FLAG_LOCKED    (1u << 1)  /* vision has a confirmed target*/
#define PURSUIT_FLAG_ALT_HOLD  (1u << 2)  /* alt_sp is metres, not throttle*/
#define PURSUIT_FLAG_FAILSAFE  (1u << 3)  /* vision gave up: hold level   */

/* vehicle state, reported in telemetry */
#define PURSUIT_STATE_BOOT      {P.STATE_BOOT}u
#define PURSUIT_STATE_IDLE      {P.STATE_IDLE}u
#define PURSUIT_STATE_ARMED     {P.STATE_ARMED}u
#define PURSUIT_STATE_FLYING    {P.STATE_FLYING}u
#define PURSUIT_STATE_FAILSAFE  {P.STATE_FAILSAFE}u
#define PURSUIT_STATE_LANDING   {P.STATE_LANDING}u
#define PURSUIT_STATE_HANDBACK  {P.STATE_HANDBACK}u  /* companion silent: the pilot has the sticks */

/* status light, laptop -> companion (cmd.light): what the laptop claims.
 * The companion decides what is shown (src/companion/status_light.cpp). */
{_defines("PURSUIT_LIGHT_", P.LIGHT_NAMES)}

/* status light, companion -> laptop (telem.light): the pattern actually shown */
{_defines("PURSUIT_SHOW_", P.SHOW_NAMES)}

#define PURSUIT_TEMP_UNKNOWN      ({P.TEMP_UNKNOWN})

{_struct("pursuit_cmd_t", CMD_FIELDS)}

{_struct("pursuit_telem_t", TELEM_FIELDS)}

PURSUIT_STATIC_ASSERT(sizeof(pursuit_cmd_t)   == {P.CMD_SIZE},
                      "pursuit_cmd_t must be {P.CMD_SIZE} bytes");
PURSUIT_STATIC_ASSERT(sizeof(pursuit_telem_t) == {P.TELEM_SIZE},
                      "pursuit_telem_t must be {P.TELEM_SIZE} bytes");

/* CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, no xorout. */
static inline uint16_t pursuit_crc16(const uint8_t *data, uint32_t len)
{{
    uint16_t crc = 0xFFFFu;
    for (uint32_t i = 0; i < len; ++i) {{
        crc ^= (uint16_t)data[i] << 8;
        for (uint8_t b = 0; b < 8; ++b)
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u)
                                  : (uint16_t)(crc << 1);
    }}
    return crc;
}}

/* Returns 1 if the buffer is a well-formed command. Does NOT check seq:
 * the caller owns that, because only it knows the last accepted value. */
static inline int pursuit_cmd_valid(const uint8_t *buf, uint32_t len)
{{
    if (len != sizeof(pursuit_cmd_t)) return 0;
    pursuit_cmd_t c;
    __builtin_memcpy(&c, buf, sizeof(c));
    if (c.magic != PURSUIT_CMD_MAGIC) return 0;
    if (c.version != PURSUIT_PROTOCOL_VERSION) return 0;
    if (c.crc != pursuit_crc16(buf, (uint32_t)sizeof(c) - 2u)) return 0;
    if (!__builtin_isfinite(c.roll)  || !__builtin_isfinite(c.pitch)) return 0;
    if (!__builtin_isfinite(c.yaw_rate) || !__builtin_isfinite(c.alt_sp)) return 0;
    return 1;
}}

/* Unsigned-wrap-safe "is a STRICTLY newer than b".
 *
 * Strict is the point. A duplicated or replayed packet (a Wi-Fi retransmit, or
 * a stale frame from a restarted sender) carries a sequence number already seen;
 * a non-strict comparison would apply that setpoint again. */
static inline int pursuit_seq_newer(uint32_t a, uint32_t b)
{{
    uint32_t delta = (uint32_t)(a - b);
    return delta != 0u && delta < 0x80000000u;
}}

/* ======================================================================== *
 * The onboard link: MaixCAM Lite <-> companion over the UART, version 3.
 * ======================================================================== *
 *
 * The frame is uart_frame.h's, unchanged:
 *
 *   A5 5A | LEN | INFO | PAYLOAD (LEN bytes) | FCRC lo, hi
 *
 * LEN names the payload: PURSUIT_ONBOARD_CMD_LEN, PURSUIT_ONBOARD_TELEM_LEN or
 * PURSUIT_TOF_LEN (pursuit_frame_len_ok()), all distinct from each other and
 * from the laptop packets. INFO: companion -> MaixCAM the PURSUIT_INFO_* bits,
 * MaixCAM -> companion 0. FCRC: pursuit_crc16() over LEN, INFO and PAYLOAD.
 *
 * Rates (maxima; one command per processed camera frame, one telemetry
 * packet per companion pass, one ToF frame per front sensor frame):
 *
{load_table}
 *
 * Receiver contract for an onboard payload, in order: length, magic,
 * version == PURSUIT_ONBOARD_VERSION, crc, then every code and range check
 * in pursuit_onboard_cmd_valid() / pursuit_onboard_telem_valid() /
 * pursuit_tof_valid(); then seq strictly newer, per payload type. A payload
 * failing any check is DISCARDED, as on the laptop link.
 *
 * Clocks. The MaixCAM stamps commands on its own monotonic clock (t_ms,
 * exposure_ms, uint32 ms); the companion stamps telemetry and ToF frames on
 * millis() (clock_ms). Neither converts. The age of a command's camera frame
 * is pursuit_onboard_frame_age_ms() (t_ms - exposure_ms, the MaixCAM's own
 * processing time) plus the time since the companion received it; over
 * PURSUIT_FRAME_AGE_MAX_MS the command is a frozen pipeline and the companion
 * holds (FRONTIER section 2.5, item 4). A frame counter that stops advancing
 * gives the same answer on the companion's clock alone. Telemetry echoes the
 * last accepted command's t_ms (echo_t_ms, 0 before the first; no sender
 * stamps 0) and the companion ms since it received that command
 * (echo_age_ms), which is the round trip and the clock offset without the
 * wait for the next pass.
 *
 * Telemetry and ToF frames carry scaled integers, not floats: nothing NaN can
 * cross. The sender converts with the pursuit_q_* and unit helpers below
 * (nearest, halves away from zero, saturating, NaN to 0) and clears the
 * PURSUIT_ST_* bit of anything it does not have, sending 0 there.
 *
 * Range zones: one uint16 per zone, state in bits 15 to 13 (PURSUIT_ZONE_*),
 * mm in bits 12 to 0 (pursuit_zone_word()). The mm are the target for VALID,
 * FLOOR, MASKED and INVALID; for NO_RETURN the guaranteed range the shield
 * counts the zone at; 0 for BLIND and ABSENT. The front sensor runs {P.TOF_ROWS}x{P.TOF_COLS}
 * at {P.TOF_HZ} Hz: pursuit_tof_t.front[r * {P.TOF_COLS} + c], row 0 the top of the view,
 * column 0 the aircraft's left. The ULD numbers its zones from the bottom left
 * of the SPAD array and the lens flips the image both ways (UM2884 section
 * 2.2): reorder, and check with a hand in a corner.
 */

#define PURSUIT_ONBOARD_VERSION   {P.ONBOARD_VERSION}u
#define PURSUIT_TOF_MAGIC         0x{P.TOF_MAGIC:04X}u   /* 'PR'; commands and telemetry keep 'P1' and 'PT' */

#define PURSUIT_FRAME_SYNC0       0x{P.FRAME_SYNC0:02X}u
#define PURSUIT_FRAME_SYNC1       0x{P.FRAME_SYNC1:02X}u
#define PURSUIT_FRAME_HEADER      {P.FRAME_HEADER}u      /* sync, sync, LEN, INFO */
#define PURSUIT_FRAME_TRAILER     {P.FRAME_TRAILER}u      /* FCRC lo, hi */
#define PURSUIT_FRAME_MAX_PAYLOAD {P.FRAME_MAX_PAYLOAD}u
#define PURSUIT_FRAME_MAX         {P.FRAME_MAX}u
#define PURSUIT_INFO_SRC_MASK     0x{P.INFO_SRC_MASK:02X}u   /* PURSUIT_SRC_* in control */
#define PURSUIT_INFO_WIFI_ALIVE   0x{P.INFO_WIFI_ALIVE:02X}u   /* a Wi-Fi command within the link timeout */
#define PURSUIT_INFO_UART_ALIVE   0x{P.INFO_UART_ALIVE:02X}u   /* a UART command within the link timeout */

#define PURSUIT_UART_BAUD         {P.UART_BAUD}u
#define PURSUIT_UART_BITS_PER_BYTE {P.UART_BITS_PER_BYTE}u    /* 8N1 */
#define PURSUIT_ONBOARD_CMD_HZ    {P.ONBOARD_CMD_HZ}u
#define PURSUIT_ONBOARD_TELEM_HZ  {P.ONBOARD_TELEM_HZ}u
#define PURSUIT_TOF_HZ            {P.TOF_HZ}u
#define PURSUIT_REAR_CLEAR_MM     {P.REAR_CLEAR_MM}u    /* rear clear to back away at or past this (protocol.py); not a wire field */
#define PURSUIT_LINE_LOAD_MAX_PERMILLE {round(P.LINE_LOAD_LIMIT * 1000)}u
#define PURSUIT_FRAME_AGE_MAX_MS  {P.FRAME_AGE_MAX_MS}u

/* onboard command flags: bits 0 to 3 are PURSUIT_FLAG_* above, same meanings
 * (ARMED from the MaixCAM: its pipeline is live and it asks to fly) */
#define PURSUIT_FLAG_REQ_HOLD  (1u << 4)  /* a gesture asked for HOLD          */
#define PURSUIT_FLAG_REQ_LAND  (1u << 5)  /* a gesture asked for LAND; wins    */
#define PURSUIT_ONBOARD_FLAGS  0x{P.ONBOARD_FLAGS_MASK:02X}u      /* bits 6 and 7 must be zero */

/* companion mode (onboard telemetry.mode): the numbers of CompanionMode */
{_defines("PURSUIT_MODE_", P.MODE_NAMES, docs=P.MODE_DOCS)}
#define PURSUIT_MODE_COUNT        {len(P.MODE_NAMES)}u

/* reason (onboard telemetry.reason); protocol.py REASON_TEXT has the sentences */
{_defines("PURSUIT_REASON_", P.REASON_NAMES, 32)}
#define PURSUIT_REASON_COUNT            {P.REASON_COUNT}u

/* status bits (onboard telemetry.status) */
{_bits("PURSUIT_ST_", P.STATUS_NAMES, docs=P.STATUS_DOCS)}

/* shield bits (onboard telemetry.shield): what the shield did this pass */
{_bits("PURSUIT_SHIELD_", P.SHIELD_NAMES, docs=P.SHIELD_DOCS)}

/* command source in control (onboard telemetry.source, INFO bits 0-1) */
{_defines("PURSUIT_SRC_", P.SRC_NAMES, docs=P.SRC_DOCS)}

/* range zone states (bits 15 to 13 of a zone word); 7 is never sent */
{_defines("PURSUIT_ZONE_", P.ZONE_NAMES, docs=P.ZONE_DOCS)}
#define PURSUIT_ZONE_RESERVED     {P.ZONE_RESERVED}u
#define PURSUIT_ZONE_MM_MAX       {P.ZONE_MM_MAX}u
#define PURSUIT_TOF_ROWS          {P.TOF_ROWS}u
#define PURSUIT_TOF_COLS          {P.TOF_COLS}u
#define PURSUIT_TOF_ZONES         {P.TOF_ZONES}u

/* ToF frame flags */
{_bits("PURSUIT_TOF_", P.TOF_FLAG_NAMES, docs=P.TOF_FLAG_DOCS)}
#define PURSUIT_TOF_FLAGS         0x{P.TOF_FLAGS_MASK:02X}u

#define PURSUIT_LQ_UNKNOWN        {P.LQ_UNKNOWN}u
#define PURSUIT_LAND_IN_NONE      {P.LAND_IN_NONE}u

{_onboard_struct("pursuit_onboard_cmd_t", P.ONBOARD_CMD_FIELDS)}

{_onboard_struct("pursuit_onboard_telem_t", P.ONBOARD_TELEM_FIELDS)}

{_onboard_struct("pursuit_tof_t", P.TOF_FIELDS)}

#define PURSUIT_ONBOARD_CMD_LEN   {P.ONBOARD_CMD_SIZE}u
#define PURSUIT_ONBOARD_TELEM_LEN {P.ONBOARD_TELEM_SIZE}u
#define PURSUIT_TOF_LEN           {P.TOF_SIZE}u
#define PURSUIT_FRAME_BYTES(len)  (PURSUIT_FRAME_HEADER + (len) + PURSUIT_FRAME_TRAILER)

PURSUIT_STATIC_ASSERT(sizeof(pursuit_onboard_cmd_t)   == {P.ONBOARD_CMD_SIZE},
                      "pursuit_onboard_cmd_t must be {P.ONBOARD_CMD_SIZE} bytes");
PURSUIT_STATIC_ASSERT(sizeof(pursuit_onboard_telem_t) == {P.ONBOARD_TELEM_SIZE},
                      "pursuit_onboard_telem_t must be {P.ONBOARD_TELEM_SIZE} bytes");
PURSUIT_STATIC_ASSERT(sizeof(pursuit_tof_t)           == {P.TOF_SIZE},
                      "pursuit_tof_t must be {P.TOF_SIZE} bytes");
PURSUIT_STATIC_ASSERT(PURSUIT_FRAME_MAX_PAYLOAD == sizeof(pursuit_tof_t),
                      "the ToF frame is the longest payload");

/* 15 % of 460800 baud, each way and both ways added (the stricter reading). */
#define PURSUIT_LOAD_TO_COMPANION (PURSUIT_ONBOARD_CMD_HZ * PURSUIT_FRAME_BYTES(PURSUIT_ONBOARD_CMD_LEN))
#define PURSUIT_LOAD_TO_VISION    (PURSUIT_ONBOARD_TELEM_HZ * PURSUIT_FRAME_BYTES(PURSUIT_ONBOARD_TELEM_LEN) \\
                                   + PURSUIT_TOF_HZ * PURSUIT_FRAME_BYTES(PURSUIT_TOF_LEN))
PURSUIT_STATIC_ASSERT((PURSUIT_LOAD_TO_COMPANION + PURSUIT_LOAD_TO_VISION) * PURSUIT_UART_BITS_PER_BYTE * 1000u
                          <= PURSUIT_LINE_LOAD_MAX_PERMILLE * PURSUIT_UART_BAUD,
                      "onboard link over 15 % of the line");

/* 1 if len is a payload length the onboard link's frame carries. */
static inline int pursuit_frame_len_ok(uint32_t len)
{{
    return len == PURSUIT_ONBOARD_CMD_LEN || len == PURSUIT_ONBOARD_TELEM_LEN || len == PURSUIT_TOF_LEN;
}}

/* Zone words. */
static inline uint16_t pursuit_zone_word(uint32_t state, uint32_t mm)
{{
    if (mm > PURSUIT_ZONE_MM_MAX) mm = PURSUIT_ZONE_MM_MAX;
    return (uint16_t)(((state & 7u) << 13) | mm);
}}
static inline uint32_t pursuit_zone_state(uint16_t word) {{ return (uint32_t)(word >> 13); }}
static inline uint32_t pursuit_zone_mm(uint16_t word) {{ return (uint32_t)(word & PURSUIT_ZONE_MM_MAX); }}

/* Quantisers: nearest integer, halves away from zero, saturating; NaN gives 0. */
static inline int16_t pursuit_q_i16(float x)
{{
    if (!(x == x)) return 0;
    if (x >= 32767.0f) return 32767;
    if (x <= -32768.0f) return -32768;
    return (int16_t)__builtin_lroundf(x);
}}
static inline uint16_t pursuit_q_u16(float x)
{{
    if (!(x == x)) return 0;
    if (x >= 65535.0f) return 65535u;
    if (x <= 0.0f) return 0u;
    return (uint16_t)__builtin_lroundf(x);
}}
static inline uint8_t pursuit_q_u8(float x)
{{
    if (!(x == x)) return 0;
    if (x >= 255.0f) return 255u;
    if (x <= 0.0f) return 0u;
    return (uint8_t)__builtin_lroundf(x);
}}

/* SI value in, wire units out. */
static inline int16_t  pursuit_milli_i16(float si) {{ return pursuit_q_i16(si * 1000.0f); }}  /* m to mm, m/s to mm/s */
static inline uint16_t pursuit_milli_u16(float si) {{ return pursuit_q_u16(si * 1000.0f); }}  /* V to mV, m to mm */
static inline int16_t  pursuit_centi_i16(float si) {{ return pursuit_q_i16(si * 100.0f); }}   /* deg to 0.01 deg, A to 0.01 A */
static inline uint16_t pursuit_permille(float frac)                  /* fraction 0 to 1 to 0.001 units, 0 to 1000 */
{{
    const uint16_t q = pursuit_q_u16(frac * 1000.0f);
    return q > 1000u ? (uint16_t)1000u : q;
}}
static inline uint16_t pursuit_heading_cdeg(float deg)               /* deg to 0.01 deg, wrapped to 0 to 35999 */
{{
    float d = __builtin_fmodf(deg, 360.0f);
    if (d < 0.0f) d += 360.0f;
    const uint16_t q = pursuit_q_u16(d * 100.0f);
    return q >= 36000u ? (uint16_t)0u : q;
}}
static inline uint8_t pursuit_land_in_ds(float s)                    /* s to 0.1 s, 0 to 254; NaN or < 0: none */
{{
    if (!(s >= 0.0f)) return (uint8_t)PURSUIT_LAND_IN_NONE;
    const uint8_t q = pursuit_q_u8(s * 10.0f);
    return q > 254u ? (uint8_t)254u : q;
}}

/* Fill magic, version and crc after every other field: the last step of a send. */
static inline void pursuit_onboard_cmd_seal(pursuit_onboard_cmd_t *c)
{{
    c->magic = PURSUIT_CMD_MAGIC;
    c->version = (uint8_t)PURSUIT_ONBOARD_VERSION;
    c->crc = pursuit_crc16((const uint8_t *)c, (uint32_t)sizeof(*c) - 2u);
}}
static inline void pursuit_onboard_telem_seal(pursuit_onboard_telem_t *t)
{{
    t->magic = PURSUIT_TELEM_MAGIC;
    t->version = (uint8_t)PURSUIT_ONBOARD_VERSION;
    t->crc = pursuit_crc16((const uint8_t *)t, (uint32_t)sizeof(*t) - 2u);
}}
static inline void pursuit_tof_seal(pursuit_tof_t *f)
{{
    f->magic = PURSUIT_TOF_MAGIC;
    f->version = (uint8_t)PURSUIT_ONBOARD_VERSION;
    f->crc = pursuit_crc16((const uint8_t *)f, (uint32_t)sizeof(*f) - 2u);
}}

/* Age of a command's camera frame when it was sent, ms (wrap-safe). */
static inline uint32_t pursuit_onboard_frame_age_ms(const pursuit_onboard_cmd_t *c)
{{
    return (uint32_t)(c->t_ms - c->exposure_ms);
}}

/* 1 if the buffer is a well-formed onboard command. Does NOT check seq, and
 * a stale frame is still well formed: the companion decides what it does. */
static inline int pursuit_onboard_cmd_valid(const uint8_t *buf, uint32_t len)
{{
    if (len != sizeof(pursuit_onboard_cmd_t)) return 0;
    pursuit_onboard_cmd_t c;
    __builtin_memcpy(&c, buf, sizeof(c));
    if (c.magic != PURSUIT_CMD_MAGIC) return 0;
    if (c.version != PURSUIT_ONBOARD_VERSION) return 0;
    if (c.crc != pursuit_crc16(buf, (uint32_t)sizeof(c) - 2u)) return 0;
    if ((unsigned)c.flags & ~(unsigned)PURSUIT_ONBOARD_FLAGS) return 0;
    if ((unsigned)c.light > PURSUIT_LIGHT_{P.LIGHT_NAMES[max(P.LIGHT_NAMES)]}) return 0;
    if (!__builtin_isfinite(c.roll)  || !__builtin_isfinite(c.pitch)) return 0;
    if (!__builtin_isfinite(c.yaw_rate) || !__builtin_isfinite(c.alt_sp)) return 0;
    if (pursuit_onboard_frame_age_ms(&c) >= 0x80000000u) return 0;   /* exposure after the send */
    return 1;
}}

/* 1 if the buffer is a well-formed onboard telemetry packet. */
static inline int pursuit_onboard_telem_valid(const uint8_t *buf, uint32_t len)
{{
    if (len != sizeof(pursuit_onboard_telem_t)) return 0;
    pursuit_onboard_telem_t t;
    __builtin_memcpy(&t, buf, sizeof(t));
    if (t.magic != PURSUIT_TELEM_MAGIC) return 0;
    if (t.version != PURSUIT_ONBOARD_VERSION) return 0;
    if (t.crc != pursuit_crc16(buf, (uint32_t)sizeof(t) - 2u)) return 0;
    if ((unsigned)t.mode >= PURSUIT_MODE_COUNT) return 0;
    if ((unsigned)t.reason >= PURSUIT_REASON_COUNT) return 0;
    if ((unsigned)t.source > PURSUIT_SRC_{P.SRC_NAMES[max(P.SRC_NAMES)]}) return 0;
    if ((unsigned)t.light > PURSUIT_SHOW_{P.SHOW_NAMES[max(P.SHOW_NAMES)]}) return 0;
    if ((unsigned)t.yaw_cdeg >= 36000u || (unsigned)t.throttle_pm > 1000u) return 0;
    if ((unsigned)t.lq > 100u && (unsigned)t.lq != PURSUIT_LQ_UNKNOWN) return 0;
    if (pursuit_zone_state(t.front) == PURSUIT_ZONE_RESERVED) return 0;
    if (pursuit_zone_state(t.rear) == PURSUIT_ZONE_RESERVED) return 0;
    return 1;
}}

/* 1 if the buffer is a well-formed ToF frame. */
static inline int pursuit_tof_valid(const uint8_t *buf, uint32_t len)
{{
    if (len != sizeof(pursuit_tof_t)) return 0;
    pursuit_tof_t f;
    __builtin_memcpy(&f, buf, sizeof(f));
    if (f.magic != PURSUIT_TOF_MAGIC) return 0;
    if (f.version != PURSUIT_ONBOARD_VERSION) return 0;
    if (f.crc != pursuit_crc16(buf, (uint32_t)sizeof(f) - 2u)) return 0;
    if ((unsigned)f.flags & ~(unsigned)PURSUIT_TOF_FLAGS) return 0;
    if (pursuit_zone_state(f.rear) == PURSUIT_ZONE_RESERVED) return 0;
    for (uint32_t i = 0; i < PURSUIT_TOF_ZONES; ++i)
        if (pursuit_zone_state(f.front[i]) == PURSUIT_ZONE_RESERVED) return 0;
    return 1;
}}

#endif /* PURSUIT_LINK_H */
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true",
                    help="verify the file on disk is current")
    args = ap.parse_args()

    text = render()

    if args.check:
        if not os.path.exists(args.out):
            print(f"MISSING {args.out}")
            return 1
        current = open(args.out).read()
        if current != text:
            print(f"STALE   {args.out}: rerun gen_protocol_header.py")
            return 1
        print(f"ok      {args.out} is current")
        return 0

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(text)
    load = P.line_load()
    print(f"wrote {args.out}  "
          f"(laptop cmd {P.CMD_SIZE}B, telem {P.TELEM_SIZE}B; onboard cmd "
          f"{P.ONBOARD_CMD_SIZE}B, telem {P.ONBOARD_TELEM_SIZE}B, ToF "
          f"{P.TOF_SIZE}B; line {load.to_companion * 100:.1f} % / "
          f"{load.to_vision * 100:.1f} %, both {load.both * 100:.2f} %)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
