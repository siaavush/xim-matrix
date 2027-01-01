"""Validated edits in displayed units. Use the inspected offsets, never caller-supplied bytes."""

import json
import re
import struct
from fractions import Fraction

import xim_fields as f
from xim_bindings import key, scaled


# Inclusive storage bounds and the factor from displayed to stored units.
AIM = {
    "mouseSensitivity": (0, 50000, 10), "motionSensitivity": (0, 50000, 100),
    "stickXSensitivity": (0, 1000, 10), "stickYSensitivity": (0, 1000, 10),
    "stickResponse": (0, 1, 1), "stickAimingWith": (0, 1, 1), "stickInvert": (0, 3, 1),
    "motionSmoothingCustomStability": (0, 1000, 10),
}
for source in ("mouse", "motion"):
    for suffix in ("Precision", "Response", "Easing"):
        AIM[source+"SmoothingStandard"+suffix] = (0, 1000, 10)
    for suffix, maximum in (("YScale", 500), ("SmoothingClassicSmooth", 50), ("SmoothingClassicSynch", 50),
                            ("SmoothingPreset", 4), ("Invert", 3), ("QuantizeMagnitude", 100), ("QuantizeAngle", 100)):
        AIM[source+suffix] = (0, maximum, 1)
    AIM[source+"SmoothingClassicDecay"] = (0, 200, 10)
    AIM[source+"SmoothingCustomMode"] = (1, 2, 1)

CONFIG = {
    "beacon": (0, 15, 1), "aimerMouseDPI": (1, 5000, Fraction(1, 100)),
    "motionEngageMode": (0, 5, 1), "motionEngageEaseIn": (0, 250, 1),
    "motionEngageFireAutoHold": (0, 30000, 1),
    "adsActivateDelay": (0, 5000, 1), "adsDeactivateDelay": (0, 5000, 1),
    "velocityBoundaryValue": (0, 15000, 1), "hapticsMode": (0, 1, 1),
    "mappingModifierMode": (0, 2, 1), "mappingWaitVariance": (0, 100, 1),
    "mappingAimMVariance": (0, 250, 10), "mappingAimAVariance": (0, 250, 10),
    "mappingQuickPull": (0, 3, 1), "mappingQuickPullSoftRelease": (0, 100, 1),
    "consoleUpdateRateRequest": (0, 3, 1), "consoleStickUpscale": (0, 4, 1),
}
for suffix in ("SAI", "SAM", "SAL", "SS", "T"):
    CONFIG["mappingSimulateAnalog"+suffix] = (0, 100, 1)
for prefix in ("mappingAimStick", "mappingMoveStick"):
    for suffix in ("InnerDeadzone", "OuterDeadzone", "BaseDeadzone"):
        CONFIG[prefix+suffix] = (0, 32767, 1)
    CONFIG[prefix+"AxialDeadzone"] = (0, 225, 10)
    CONFIG[prefix+"Orientation"] = (-900, 900, 10)
    CONFIG[prefix+"XOffset"] = CONFIG[prefix+"YOffset"] = (-32767, 32767, 1)
for slot in f.GROUPS:
    CONFIG["mappingGroupMode"+slot] = (0, 1, 1)
    CONFIG["mappingGroupADSLevel"+slot] = (0, 8, 1)
    CONFIG["mappingCategoryColor"+slot] = (0, 14, 1)
for index in range(8):
    CONFIG[f"velocitySightScale{index}"] = (0, 250, 1)


def curve_bytes(text):
    points = json.loads(text)
    if not isinstance(points, list) or len(points) not in range(3, 22, 2):
        raise ValueError("Curve needs a start and 1-10 control/end pairs")
    previous = [0, 0]
    for pair in points:
        if (not isinstance(pair, list) or len(pair) != 2 or
                any(type(v) is not int or not p <= v <= 10000 for p, v in zip(previous, pair))):
            raise ValueError("Curve requires monotonic integer pairs in 0..10000")
        previous = pair
    if points[0] != [0, 0] or points[-1] != [10000, 10000]:
        raise ValueError("Use curve endpoints [0,0] and [10000,10000]")
    return b"".join(struct.pack("<HH", *p) for p in points).ljust(84, b"\xff")


def number(name, text, entry, limits):
    if name == "hotkey" or name.startswith("mappingModifierTable"):
        return 0 if text.lower() == "none" else key(text)
    if isinstance(entry["value"], bool) and name not in ("universal", "inGameSightsEnabled"):
        if text.lower() not in ("true", "false"):
            raise ValueError(f"{name} requires true or false")
        return int(text.lower() == "true")
    if "rawRange" in entry:
        bounds = entry["rawRange"]
        value = scaled(text, 10**entry["radix"])
        if not (bounds["min"] <= value <= bounds["max"] and 0 <= value <= 65535
                and bounds["step"] > 0 and (value - bounds["min"]) % bounds["step"] == 0):
            raise ValueError(f"{name} violates game calibration range or step")
        return value
    if name not in limits:
        raise ValueError(f"Read-only field: {name}")
    low, high, factor = limits[name]
    value = scaled(text, factor)
    if not low <= value <= high:
        raise ValueError(f"{name} outside {low/factor}..{high/factor}")
    return value


def update(title, raw, report, pairs):
    if report["tag"] != "XMC":
        raise ValueError("Settings require a full XMC")
    data = bytearray(raw[f.PREFIX["XMC"]:])
    seen = set()
    for pair in pairs:
        path, sep, text = pair.partition("=")
        section, _, name = path.rpartition(".")
        if not sep or section not in ("", "config", "Hip", "ADS") or (section or "config", name) in seen:
            raise ValueError(f"Invalid or repeated setting: {path}")
        seen.add((section or "config", name))
        aim = section in ("Hip", "ADS")
        fields = report["aimingList"][section] if aim else report["config"]
        if name not in fields:
            raise ValueError(f"Unknown field: {path}")
        entry = fields[name]
        start, width = entry["offset"], entry["size"]
        if "points" in entry:
            data[start:start+84] = curve_bytes(text)
        elif name == "name" or re.fullmatch(r"mapping(Group|Category)Name[A-O]", name):
            encoded = text.encode("utf-8")
            if len(encoded) >= width or not text.isprintable() or (name == "name" and (not text.strip() or "]" in text)):
                raise ValueError(f"Invalid {name}; use at most {width-1} printable UTF-8 bytes")
            if name == "name":
                title = f">>> XIM MATRIX [{text}] START COPY >>>"
            end = max(len(encoded), len(entry["value"].encode("utf-8"))) + 1
            data[start:start+end] = encoded.ljust(end, b"\0")
        else:
            value = number(name, text, entry, AIM if aim else CONFIG)
            if "mask" in entry:
                mask = entry["mask"]
                data[start] = (data[start] & ~mask) | (value * (mask & -mask))
            else:
                data[start:start+width] = value.to_bytes(width, "little", signed=value < 0)
    for prefix, pos in (("mappingAimStick", 0x864), ("mappingMoveStick", 0x872)):
        if any(("config", prefix+s+"Deadzone") in seen for s in ("Inner", "Outer")):
            inner, outer = struct.unpack_from("<HH", data, pos)
            if inner >= outer:
                raise ValueError(f"{prefix} inner deadzone must be below outer")
    return title, raw[:f.PREFIX["XMC"]] + data
