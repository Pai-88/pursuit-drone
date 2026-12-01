"""A safe loader for the small YAML subset this project's profiles use.

PyYAML is used whenever it imports. The onboard image is not known to ship
it, so the camera profile and the device profile are written in a subset this
reads the same way: nested mappings by indentation, `key: value` scalars
(int, float, true/false, null, quoted or bare strings), flow lists such as
`[1, 2, [3, 4]]`, block lists of scalars (`- item`) and `#` comments. Anything
else raises ValueError rather than being guessed at. tests/test_portable.py
checks it against PyYAML on every profile in vision/configs.
"""
from __future__ import annotations

import re

_NUM = re.compile(r"^[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?$")
_INT = re.compile(r"^[-+]?\d+$")


def _strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(text: str):
    t = text.strip()
    if t == "" or t in ("~", "null", "Null", "NULL"):
        return None
    if t in ("true", "True", "TRUE"):
        return True
    if t in ("false", "False", "FALSE"):
        return False
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "'\"":
        return t[1:-1]
    if _INT.match(t):
        return int(t)
    if _NUM.match(t):
        return float(t)
    if t[0] in "[{&*!|>%@`":
        raise ValueError(f"unsupported YAML value: {t!r}")
    return t


def _flow(text: str):
    """Parse a flow sequence like [1, [2, 3], x]."""
    pos = 0

    def parse():
        nonlocal pos
        while pos < len(text) and text[pos] == " ":
            pos += 1
        if text[pos] == "[":
            pos += 1
            items = []
            while True:
                while pos < len(text) and text[pos] == " ":
                    pos += 1
                if text[pos] == "]":
                    pos += 1
                    return items
                items.append(parse())
                while pos < len(text) and text[pos] == " ":
                    pos += 1
                if text[pos] == ",":
                    pos += 1
                elif text[pos] != "]":
                    raise ValueError(f"bad flow list: {text!r}")
        start = pos
        while pos < len(text) and text[pos] not in ",]":
            pos += 1
        return _scalar(text[start:pos])

    value = parse()
    if text[pos:].strip():
        raise ValueError(f"trailing text after flow list: {text!r}")
    return value


def _value(text: str):
    t = text.strip()
    if t.startswith("["):
        return _flow(t)
    return _scalar(t)


def loads(text: str):
    lines = []
    for raw in text.splitlines():
        if "\t" in raw[:len(raw) - len(raw.lstrip())]:
            raise ValueError("tabs in indentation")
        line = _strip_comment(raw)
        if line.strip() in ("", "---"):
            continue
        lines.append((len(line) - len(line.lstrip(" ")), line.strip()))

    def block(i: int, indent: int):
        if i < len(lines) and lines[i][1].startswith("- "):
            items = []
            while i < len(lines) and lines[i][0] == indent \
                    and lines[i][1].startswith("- "):
                items.append(_value(lines[i][1][2:]))
                i += 1
            return items, i
        out: dict = {}
        while i < len(lines) and lines[i][0] == indent:
            content = lines[i][1]
            if ":" not in content:
                raise ValueError(f"expected 'key: value': {content!r}")
            key, _, rest = content.partition(":")
            key = key.strip()
            if not key or key in out:
                raise ValueError(f"empty or repeated key: {key!r}")
            i += 1
            if rest.strip():
                out[key] = _value(rest)
            elif i < len(lines) and lines[i][0] > indent:
                out[key], i = block(i, lines[i][0])
            else:
                out[key] = None
        return out, i

    if not lines:
        return {}
    value, i = block(0, lines[0][0])
    if i != len(lines):
        raise ValueError(f"bad indentation near {lines[i][1]!r}")
    return value


def load_file(path: str):
    """PyYAML's safe_load when it imports, else this subset."""
    with open(path) as fh:
        text = fh.read()
    try:
        import yaml
    except ImportError:
        return loads(text)
    return yaml.safe_load(text)
