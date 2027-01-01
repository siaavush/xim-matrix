"""Encode Manager inputs, actions and binding records using the reader's tables."""

import json
import re
import struct
from fractions import Fraction
from pathlib import Path

import xim_fields as f


KEYS = {name.upper(): i for i, name in f.INPUTS.items() if i}
KEYS.update({name[3:]: i for name, i in KEYS.items() if name.startswith("KEY")})
KEYS.update({f"M{i}": KEYS[name.upper()] for i, name in enumerate(f.MOUSE, 1)})
for alias, name in {"BACKTICK": "REVERSEQUOTE", "LCTRL": "LEFTCONTROL", "LSHIFT": "LEFTSHIFT",
                    "LEFT": "LEFTARROW", "RIGHT": "RIGHTARROW", "UP": "UPARROW", "DOWN": "DOWNARROW"}.items():
    KEYS[alias] = KEYS[name]

RANGES = {token: (lo, hi) for lo, hi, token, name in f.ACTIONS}
NAMES = {name.upper(): token for lo, hi, token, name in f.ACTIONS}
NAMES.update(WAIT="W", AIMVELOCITYMAGNITUDE="AVMG", AIMSENSITIVITY="MASG")
MODES = ("RELEASE", "PRESS", "TAP")
ANALOG_INPUTS = {1, 4, 26, 34, 160, 161, 162, 163}
ANALOG_OUTPUTS = {"CCRS", "CCLS", "CCRSX", "CCRSY", "CCLSX", "CCLSY", "CCRTR", "CCLTR", "MS", "MW", "KWASD"}


def key(name):
    if not isinstance(name, str) or name.upper() not in KEYS:
        raise ValueError(f"Unknown input: {name}")
    return KEYS[name.upper()]


def scaled(value, factor=1):
    text = str(value)
    if len(text) > 24 or not re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        raise ValueError(f"Expected a decimal number: {text}")
    number = Fraction(text) * factor
    if number.denominator != 1:
        raise ValueError(f"Not representable at this precision: {text}")
    return int(number)


def action_word(spec, platform=None):
    if not isinstance(spec, str) or not spec:
        raise ValueError("Expected a named action")
    parts = spec.upper().split(":")
    mode = parts.pop(0) if parts[0] in MODES else None
    if len(parts) not in (1, 2) or not all(parts):
        raise ValueError(f"Invalid action: {spec}")
    name, value = parts[0], parts[1] if len(parts) == 2 else None
    token = name[1:] if name.startswith("#") else NAMES.get(name)
    # Standalone bindings have no platform. Accept explicit button names from either family.
    families = (f.PS, f.XBOX) if platform is None else (f.buttons_for(platform),)
    for family in families:
        for i, button in enumerate(family):
            if button.upper() == name:
                if i == 17 and platform not in (None, 1, 4, 5):
                    raise ValueError(f"Unavailable button: {name}")
                token = f.action(5722 + 101*i if i < 2 else 5924 + 3*(i-2))["token"]
    if token not in RANGES:
        raise ValueError(f"Unknown action for this target: {spec}")
    lo, hi = RANGES[token]
    if hi - lo == 2 and value is None:
        return lo + MODES.index(mode or "PRESS")
    if mode and not (mode == "PRESS" and token in ("CCRTT", "CCLTT")):
        raise ValueError(f"Button mode not applicable: {spec}")
    if lo == hi and value is None:
        return lo
    if token in ("CCRTT", "CCLTT") and value is None:
        return hi
    if value is None or hi - lo in (0, 2):
        raise ValueError(f"Invalid action parameter: {spec}")
    if token in ("GE", "GEO", "GET", "GD", "GT"):
        if value not in tuple(f.GROUPS):
            raise ValueError("Choose a group A-O")
        n = f.GROUPS.index(value)
    elif token == "GC":
        n = ("NEXT", "PREVIOUS").index(value)
    elif token in ("GCS", "GCR"):
        n = ("FALSE", "TRUE").index(value)
    elif token == "ALO" and value == "CLEAR":
        n = 8
    elif token in ("AVMC", "MASC", "WS"):
        n = scaled(value, Fraction(1, {"AVMC": 360, "MASC": 500, "WS": 1000}[token])) - 1
    else:
        n = scaled(value, 10 if token in ("CCRSM", "CCLSM", "AVMG", "AVA") else 1)
        if name == "WAIT" and n == 0:
            raise ValueError("Wait must be positive")
        if name == "WAIT" and n >= 1000:
            return action_word(f"#WS:{n}")
        if name == "AIMVELOCITYMAGNITUDE" and n >= 3600:
            return action_word(f"#AVMC:{value}")
        if name == "AIMSENSITIVITY" and n >= 500:
            return action_word(f"#MASC:{value}")
    if not 0 <= n <= hi - lo:
        raise ValueError(f"Action parameter out of range: {spec}")
    return lo + n


def action_words(specs, platform):
    if not isinstance(specs, list) or not specs:
        raise ValueError("Supply a nonempty list of action strings")
    words = []
    for spec in specs:
        if isinstance(spec, str) and spec.upper().startswith("WAIT:"):
            ms = scaled(spec[5:])
            if not 1 <= ms <= 500000:
                raise ValueError("Wait must fit in 50 actions")
            tens, remainder = divmod(ms, 10000)
            seconds, ms = divmod(remainder, 1000)
            words.extend([RANGES["WS"][1]] * tens)
            if seconds:
                words.append(action_word(f"Wait:{seconds*1000}"))
            if ms:
                words.append(action_word(f"Wait:{ms}"))
        else:
            words.append(action_word(spec, platform))
        if len(words) > 50:
            raise ValueError("Manager accepts at most 50 actions per binding")
    return words


def describe_action(a):
    token = a["token"]
    if token is None:
        return f"Unknown({a['word']})"
    name = a.get("button", a["name"]).upper()
    if "mode" in a:
        return (a["mode"].upper() + ":" if a["mode"] != "Press" else "") + name
    if token in ("CCRTT", "CCLTT") and a["value"] == 100:
        return name
    if token in ("CCRTR", "CCLTR"):
        return "#" + token
    for param in ("value", "group", "sight", "direction", "only", "slot"):
        if param in a:
            suffix = "%" if a.get("unit") == "%" else ""
            return f"{name}:{a[param]}{suffix}"
    return name


def presets_for(config):
    if not config:
        return {}, None
    folder = Path(__file__).with_name("presets")
    index = json.loads((folder/"index.json").read_text(encoding="utf-8"))
    slug = index.get(f'{config["gameUID"]["value"]}:{config["platform"]["value"]}')
    if slug is None:
        return {}, None
    if not isinstance(slug, str) or not re.fullmatch("[a-z0-9-]+", slug):
        raise ValueError("Invalid game preset name")
    presets = json.loads((folder/f"{slug}.json").read_text(encoding="utf-8"))["bindings"]
    for preset in presets.values():
        names = {name.casefold() for name in preset.pop("categoryNames", [])}
        matches = [s for s in f.GROUPS if config["mappingCategoryName"+s]["value"].strip().casefold() in names]
        if len(matches) == 1:
            preset["category"] = matches[0]
    return presets, slug


def choice(value, names):
    if isinstance(value, str):
        for i, name in enumerate(names):
            if value.casefold() == name.casefold():
                return i
    raise ValueError(f"Expected one of {', '.join(names)}, got {value!r}")


def integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"Expected an integer 0..{maximum}, got {value!r}")
    return value


def patch_row(old, changes, platform):
    """Patch one record. Leave unmentioned flags and zero-count record slack intact."""
    if not isinstance(changes, dict) or not changes:
        raise ValueError("Expected a nonempty binding object")
    patch = changes.copy()
    source = key(patch.pop("input")) if "input" in patch else old[0] if old else None
    if source not in f.INPUTS or not source or (old and old[0] not in f.INPUTS):
        raise ValueError("A known input is required")
    if old and source != old[0] and (special(source) or special(old[0]) or old[1] & 7 == 7):
        raise ValueError("Cannot move an analog or threshold input; use a matching binding")
    return bytes([source]) + body(patch, platform, old, source)


def body(changes, platform, old=None, source=None):
    patch = changes.copy()
    analog = source in ANALOG_INPUTS
    flags = int.from_bytes(old[1:4], "little") if old else (0xffc7 if analog else 0x2ffc0)
    threshold = int.from_bytes(old[4:6], "little") if old else int(not analog)
    if "movementKeys" in patch:
        if source != 34 or "threshold" in patch:
            raise ValueError("Use movementKeys only on KeyMVMT, without threshold")
        patch["threshold"] = choice(patch.pop("movementKeys"), f.MOVEMENT)
    if "threshold" in patch or not old:
        if not old and special(source) and not analog and "threshold" not in patch:
            raise ValueError("Supply the input's threshold explicitly")
        if source == 34:
            limit = len(f.MOVEMENT) - 1
        elif source in range(164, 168):
            limit = 100
        elif source in (168, 169):
            limit = 7
        else:
            limit = 65535
        threshold = integer(patch.pop("threshold", threshold), limit)
        if analog and source != 34 and threshold:
            raise ValueError("Analog passthrough requires a zero threshold")
    for field, shift, width in (("condition", 0, 3), ("toggle", 3, 1), ("activation", 4, 2),
                                ("modifier", 6, 2), ("group", 8, 4), ("category", 12, 4),
                                ("finish", 16, 1), ("variance", 17, 1)):
        if field not in patch:
            continue
        value = patch.pop(field)
        if width == 1:
            if type(value) is not bool:
                raise ValueError(f"{field} requires true or false")
        elif field == "condition":
            value = choice(value, f.CONDITIONS)
        elif field == "activation":
            value = choice(value, f.ACTIVATIONS)
        elif field == "modifier":
            value = 3 if value is None else integer(value, 2)
        else:
            value = 15 if value is None else choice(value, f.GROUPS)
        flags = flags & ~(((1 << width) - 1) << shift) | value << shift
    if (not old or "condition" in changes) and (flags & 7 == 7) != analog:
        raise ValueError("Analog/private is reserved for analog inputs")
    if "actions" in patch:
        words = action_words(patch.pop("actions"), platform)
        analog_words = [w for w in words if f.action(w)["token"] in ANALOG_OUTPUTS]
        if (flags & 7 == 7 and len(words) != 1) or bool(analog_words) != (flags & 7 == 7):
            raise ValueError("Analog input requires one passthrough action; digital input requires digital actions")
        payload = struct.pack(f"<{len(words)}H", *words)
        flags = flags & 0x3ffff | len(words) << 18
    elif old:
        payload = old[6:]
    else:
        raise ValueError("New binding needs actions")
    if patch:
        raise ValueError(f"Unknown binding fields: {', '.join(patch)}")
    return flags.to_bytes(3, "little") + struct.pack("<H", threshold) + payload


def special(source):
    return source in ANALOG_INPUTS or source in (2, 197, 198) or source in range(164, 170)


def movement_keys(records):
    reserved = set()
    for row in records:
        if row[0] != 34:
            continue
        preset = int.from_bytes(row[4:6], "little")
        if preset >= len(f.MOVEMENT):
            raise ValueError("Unknown keyboard movement layout")
        layout = f.MOVEMENT[preset]
        names = ("Up", "Down", "Left", "Right") if layout == "Arrows" else layout
        reserved.update(key(n) for n in names)
    return reserved


def check_movement(before, after):
    if before == after:
        return
    previously = movement_keys(before) & {r[0] for r in before}
    conflicts = (movement_keys(after) & {r[0] for r in after}) - previously
    if conflicts:
        raise ValueError("Reserved movement inputs: " + ", ".join(f.INPUTS[i] for i in sorted(conflicts)))
