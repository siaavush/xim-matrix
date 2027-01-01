"""Read-only Manager 7 XMC/XMMB field map. Offsets exclude the clipboard envelope."""

import struct
from string import ascii_uppercase


# Only these exports have been matched to this layout. A firmware date is not a schema.
EXPORT_VERSIONS = frozenset((20260714, 20260930))
CONFIG_SIZE = 0xaa0
BINDING_START, BINDING_END = 0x352, 0x852
PREFIX = {"XMC": 14, "XMMB": 16}
GROUPS = ascii_uppercase[:15]
CONDITIONS = ("Held", "Unheld", "Press", "Release", "Double", "Tap", "Hold", "Analog/private")
ACTIVATIONS = ("Active", "Hip only", "ADS only", "Inactive")
LETTERS_DIGITS = ascii_uppercase + "1234567890"
FUNCTION_KEYS = [f"F{i}" for i in range(1, 13)]
MODIFIERS = ["LeftControl", "LeftShift", "LeftAlt", "LeftWindows",
             "RightControl", "RightShift", "RightAlt", "RightWindows"]
MOUSE = "MouseLeft MouseRight MouseMiddle MouseBack MouseForward".split()
KEY_NAMES = [
    "MVMT", *LETTERS_DIGITS, *FUNCTION_KEYS,
    *"Minus Equals LeftBracket RightBracket Semicolon Quote Comma Period Slash Backslash Tilde ReverseQuote".split(),
    *"Backspace Delete Space Tab Insert Escape Enter Home End LeftArrow RightArrow UpArrow DownArrow".split(),
    *"PageUp PageDown CapsLock PrintScreen ScrollLock Pause NumLock".split(),
    *"NumPadSlash NumPadAsterisk NumPadMinus NumPadPlus NumPadPeriod NumPadEnter".split(),
    *("NumPad" + c for c in "1234567890"), "Menu", *MODIFIERS, "Application", "Pipe",
]
PAD_NAMES = """
RightStick LeftStick RightTrigger LeftTrigger RightTriggerPosition LeftTriggerPosition
RightStickMagnitude LeftStickMagnitude RightStickAngle LeftStickAngle RightStickPress LeftStickPress
RightBumper LeftBumper Alpha Beta Gamma Delta Up Down Right Left Plus Minus Guide Engage Share
BackRightUpper BackRightLower BackLeftUpper BackLeftLower Next Previous
""".split()
INPUTS = {
    0: "None", 1: "Aim", 2: "Haptic", 4: "MouseSensor", **dict(enumerate(MOUSE, 5)),
    10: "MouseScrollUp", 11: "MouseScrollDown", 12: "MousePanLeft", 13: "MousePanRight",
    **{14+i: f"Mouse{i+1}" for i in range(12)}, 26: "MouseWheel",
    **dict(enumerate(("Key" + k for k in KEY_NAMES), 34)),
    **dict(enumerate(("Pad" + k for k in PAD_NAMES), 160)),
    197: "PadRoll", 198: "PadPitch", 250: "Fire", 255: "Continuous",
}
MOVEMENT = ("WASD", "ESDF", "RDFG", "TFGH", "YGHJ", "UHJK", "IJKL", "ZQSD", "ZGHJ", "Arrows")
PLATFORMS = ("Xbox One", "PS4", "Xbox 360", "PS3", "Xbox Series X/S", "PS5", "PC XInput")
PS = "R2 L2 R3 L3 R1 L1 Cross Circle Square Triangle Up Down Right Left Options Touchpad PS Share".split()
XBOX = "RT LT RS LS RB LB A B X Y Up Down Right Left Menu View Guide Share".split()


def action_ranges():
    # Inclusive ranges in Actions::Database. Token indices are not action words.
    yield 0, 0, "N", "None"
    for first, tokens, names in (
        (1, "CCRS CCLS", "RightStick LeftStick"),
        (1000, "CCRSX CCRSY CCLSX CCLSY", "RightStickX RightStickY LeftStickX LeftStickY"),
        (2000, "CCRTR CCLTR", "RightTrigger LeftTrigger"),
        (5972, "CCSWU CCSWD CCSWR CCSWL", "SwipeUp SwipeDown SwipeRight SwipeLeft"),
        (7000, "MS", "MouseSensor"), (7010, "MW", "MouseWheel"), (8000, "KWASD", "KeyWASD"),
        (40000, "SCCS", "SwapSticks"), (56000, "ME MT MP", "MotionEngage MotionToggle MotionPause"),
        (56145, "GER GEA", "EnableRest EnableAll"), (56162, "GDR GDA", "DisableRest DisableAll"),
        (56179, "GTA", "ToggleAll"), (56186, "GR", "GroupRevert"),
        (58000, "LCN LCP", "LoadNextConfig LoadPreviousConfig"), (65535, "WF", "WaitForever"),
    ):
        for word, (token, name) in enumerate(zip(tokens.split(), names.split(), strict=True), first):
            yield word, word, token, name
    yield from (
        (3000, 4000, "CCRSM", "RightStickMagnitude"), (4001, 4360, "CCRSA", "RightStickAngle"),
        (4361, 5361, "CCLSM", "LeftStickMagnitude"), (5362, 5721, "CCLSA", "LeftStickAngle"),
        (5722, 5822, "CCRTT", "RightTrigger"), (5823, 5923, "CCLTT", "LeftTrigger"),
        (40001, 40101, "MCCRSS", "RightStickSensitivity"), (40102, 40202, "MCCLSS", "LeftStickSensitivity"),
        (45000, 48599, "AVMG", "AimVelocityMagnitude"), (48600, 48609, "AVMC", "AimVelocityMagnitude"),
        (50000, 53599, "AVA", "AimVelocityAngle"), (54000, 54499, "MASG", "AimSensitivity"),
        (54500, 54509, "MASC", "AimSensitivity"), (54510, 55010, "MASY", "AimSensitivityY"),
        (55011, 55511, "MASX", "AimSensitivityX"), (55600, 55700, "ATA", "AimTurnAssist"),
        (55800, 55808, "ALO", "AimLevelOverride"), (56100, 56114, "GE", "EnableGroup"),
        (56115, 56129, "GEO", "EnableGroupOnly"), (56130, 56144, "GET", "EnableGroupRunning"),
        (56147, 56161, "GD", "DisableGroup"), (56164, 56178, "GT", "ToggleGroup"),
        (56180, 56181, "GC", "GroupCycle"), (56182, 56183, "GCS", "GroupCycleSet"),
        (56184, 56185, "GCR", "GroupCycleReset"), (58002, 58025, "LCD", "LoadConfig"),
        (64525, 65524, "W", "Wait"), (65525, 65534, "WS", "Wait"),
    )
    buttons = "CCRST CCLST CCRSH CCLSH CCAL CCBE CCGA CCDE CCU CCD CCR CCL CCST CCBK CCGD CCSP".split()
    names = "RightStickPress LeftStickPress RightBumper LeftBumper Alpha Beta Gamma Delta Up Down Right Left Start Back Guide Special"
    for first, tokens, labels in (
        (5924, buttons, names.split()), (7100, "ML MR MM MB MF".split(), MOUSE),
        (8112, ["K" + k for k in LETTERS_DIGITS], ["Key" + k for k in LETTERS_DIGITS]),
        (8220, "KEN KES KBK KTB KSP KMI KEQ KLB KRB KBS".split(),
         [INPUTS[k] for k in (101, 100, 95, 98, 97, 83, 84, 85, 86, 92)]),
        (8253, "KSC KQU KRQ KCA KPE KSL KCL".split(), [INPUTS[k] for k in (87, 88, 94, 89, 90, 91, 110)]),
        (8274, ["K" + k for k in FUNCTION_KEYS], ["Key" + k for k in FUNCTION_KEYS]),
        (8310, "KPRS KSLK KPAU KINS KHM KPU KDEL KED KPD KRAR KLAR KDAR KUAR".split(),
         [INPUTS[k] for k in (111, 112, 113, 99, 102, 108, 96, 103, 109, 105, 104, 107, 106)]),
        (8772, "KLC KLS KLA KLW KRC KRS KRA KRW".split(), ["Key" + k for k in MODIFIERS]),
    ):
        for i, (token, name) in enumerate(zip(tokens, labels, strict=True)):
            yield first + 3*i, first + 3*i + 2, token, name


ACTIONS = sorted(action_ranges())


def buttons_for(platform):
    if platform in range(len(PLATFORMS)):
        return PS if platform in (1, 3, 5) else XBOX
    return ()


def action(word, platform=None, *, role=False):
    for lo, hi, token, name in ACTIONS:
        if lo <= word <= hi:
            break
    else:
        return {"word": word, "token": None, "name": "Unknown"}
    result = {"word": word, "token": token, "name": name}
    n = word - lo
    if 5722 <= word <= 5971 and (buttons := buttons_for(platform)):
        index = (word - 5722)//101 if word < 5924 else 2 + (word - 5924)//3
        if index != 17 or platform in (1, 4, 5):
            result["button"] = buttons[index]
    if lo == hi or role and token in ("CCRTT", "CCLTT"):
        return result
    if hi - lo == 2:
        result["mode"] = ("Release", "Press", "Tap")[n]
    elif token in ("CCRSM", "CCLSM"):
        result.update(value=n/10, unit="%")
    elif token in ("CCRSA", "CCLSA", "AVA"):
        result.update(value=n/10 if token == "AVA" else n, unit="degrees")
    elif token in ("AVMG", "AVMC"):
        result.update(value=n/10 if token == "AVMG" else (n+1)*360, unit="degrees/s when calibrated")
    elif token == "ALO":
        result["sight"] = n if n < 8 else "Clear"
    elif token in ("GE", "GEO", "GET", "GD", "GT"):
        result["group"] = GROUPS[n]
    elif token == "GC":
        result["direction"] = ("Next", "Previous")[n]
    elif token in ("GCS", "GCR"):
        result["only"] = bool(n)
    elif token == "LCD":
        result.update(slot=n, configNumber=n+1)
    elif token in ("W", "WS"):
        result.update(value=n if token == "W" else (n+1)*1000, unit="ms")
    else:
        result.update(value=(n+1)*500 if token == "MASC" else n, unit="%")
    return result


def binding(record, offset, platform):
    key = record[0]
    flags = int.from_bytes(record[1:4], "little")
    threshold = int.from_bytes(record[4:6], "little")
    condition, activation, modifier = flags & 7, flags >> 4 & 3, flags >> 6 & 3
    group, category, count = flags >> 8 & 15, flags >> 12 & 15, flags >> 18
    result = {
        "offset": offset, "size": len(record), "rawHex": record.hex(),
        "input": key, "inputName": INPUTS.get(key, "Unknown"), "threshold": threshold,
        "condition": condition, "conditionName": CONDITIONS[condition],
        "toggle": bool(flags & 8), "activation": activation,
        "activationName": ACTIVATIONS[activation],
        "modifier": modifier, "modifierTable": None if modifier == 3 else modifier,
        "group": group, "groupSlot": None if group == 15 else GROUPS[group],
        "category": category, "categorySlot": None if category == 15 else GROUPS[category],
        "finish": bool(flags & 0x10000), "variance": bool(flags & 0x20000),
        "actionCount": count, "actions": [action(w, platform) for w in struct.unpack_from(f"<{count}H", record, 6)],
    }
    if key == 2:
        result["rumbleFingerprint"] = f"{threshold:04X}" if threshold else None
    elif key == 34 and threshold < len(MOVEMENT):
        result["movementKeys"] = MOVEMENT[threshold]
    elif 164 <= key <= 167:
        result["thresholdPercent"] = threshold
    elif key in (168, 169):
        result["thresholdDegrees"] = threshold * 45
    elif key in (197, 198):
        result["thresholdDegrees"] = threshold
    return result


BEACONS = "ff0000 00ff00 0000ff ffff00 ff00ff 00ffff 66b032 8601af fe2763 fd5308 a7194b 3d01a4 d0ea2b fabc02 0392ce 000000".split()
CATEGORY_COLORS = "ccbbbb bbccbb bbbbcc ccccbb ccbbcc bbcccc c1c6be c3bbc6 cbbdc1 cbc0bb c6bcc0 bfbbc5 c8cabd cbc7bb bbc4c8".split()
INVERT = ("Off", "Y", "X", "YX")
AUTO_BIND = "MouseSensor MouseWheel MouseButtons KeyboardButtons PadRightStick PadLeftStick PadRightTrigger PadLeftTrigger PadButtons".split()


def field(data, offset, fmt="B", *, labels=None, unit=None, divisor=None, mask=None):
    value, = struct.unpack_from("<" + fmt, data, offset)
    result = {"offset": offset, "size": struct.calcsize("<" + fmt)}
    if isinstance(value, bytes):
        if b"\0" not in value:
            raise ValueError(f"Unterminated string at {offset:#x}")
        result["rawHex"] = value.hex()
        value = value.split(b"\0", 1)[0].decode("utf-8")
    if fmt == "?" and data[offset] > 1:
        result["rawHex"] = f"{data[offset]:02x}"
    if mask is not None:
        result["mask"] = mask
        value = (value & mask) // (mask & -mask)
        if mask.bit_count() == 1 and labels is None:
            value = bool(value)
    result["value"] = value
    if labels is not None:
        result["label"] = labels.get(value, "Unknown") if isinstance(labels, dict) else (
            labels[value] if 0 <= value < len(labels) else "Unknown")
    if divisor:
        result["display"] = value / divisor
    if unit:
        result["unit"] = unit
    return result


def curve(data, offset):
    points = []
    for x, y in struct.iter_unpack("<HH", data[offset:offset+84]):
        if any(v > 10000 and v != 0xffff for v in (x, y)):
            raise ValueError(f"Invalid curve coordinate at {offset + 4*len(points):#x}")
        points.append([None if v == 0xffff else v for v in (x, y)])
    return {"offset": offset, "size": 86, "points": points, "trailerHex": data[offset+84:offset+86].hex()}


def aiming(data, base):
    fields = {}
    for source, start, classic, points, presets in (
        ("mouse", 0, 0x0a, 0x10, ("Disabled", "Light", "Balanced", "Synchronous", "Custom")),
        ("motion", 0x70, 0x7c, 0x84, ("Disabled", "Balanced", "Focused", "Twitchy", "Custom")),
    ):
        mouse = source == "mouse"
        fields[source+"Sensitivity"] = field(data, base+start, "H", divisor=10 if mouse else 100,
                                             unit="cm/360" if mouse else "motion multiplier")
        fields[source+"YScale"] = field(data, base+start+2, "H", unit="%")
        for i, suffix in enumerate(("Precision", "Response", "Easing")):
            fields[source+"SmoothingStandard"+suffix] = field(data, base+start+4+i*2, "H", divisor=10, unit="%")
        if not mouse:
            fields["motionSmoothingCustomStability"] = field(data, base+0x7a, "H", divisor=10, unit="%")
        for i, suffix in enumerate(("Smooth", "Decay", "Synch")):
            fields[source+"SmoothingClassic"+suffix] = field(data, base+classic+i, divisor=10 if i == 1 else None)
        fields[source+"SmoothingCustomMode"] = field(data, base+classic+3, labels={1: "Standard", 2: "Classic"})
        fields[source+"SmoothingPreset"] = field(data, base+classic+4, labels=presets)
        fields[source+"Invert"] = field(data, base+classic+5, labels=INVERT)
        fields[source+"Curve"] = curve(data, base+points)
        fields[source+"QuantizeMagnitude"] = field(data, base+points+86, unit="%")
        fields[source+"QuantizeAngle"] = field(data, base+points+87, unit="%")
    fields.update(
        motionTiltAim=field(data, base+0x82, "?"), motionGravityAlign=field(data, base+0x83, "?"),
        stickXSensitivity=field(data, base+0xe4, "H", divisor=10, unit="%"),
        stickYSensitivity=field(data, base+0xe6, "H", divisor=10, unit="%"),
        stickResponse=field(data, base+0xe8, labels=("Native", "Custom")),
        stickAimingWith=field(data, base+0xe9, labels=("Right", "Left")),
        stickInvert=field(data, base+0xea, labels=INVERT), stickCurve=curve(data, base+0xec),
    )
    return fields


def config_fields(data):
    if len(data) != CONFIG_SIZE:
        raise ValueError("Expected a 2720-byte device Config")
    fields = {
        "name": field(data, 0, "48s"), "gameUID": field(data, 0x30, "H"),
        "beacon": field(data, 0x32, labels=BEACONS), "platform": field(data, 0x33, labels=PLATFORMS),
        "inGameSettingsType": field(data, 0x34, labels=("Standard", "Custom", "Manual")),
        "inGameSightsEnabled": field(data, 0x35, "?"),
        "motionEngageMode": field(data, 0x50, labels=("Disabled", "ADS", "Aim and fire", "Always on",
                                                     "Custom engage", "Custom toggle")),
        "motionEngageEaseIn": field(data, 0x51, unit="ms"),
        "motionEngageFireAutoHold": field(data, 0x52, "H", unit="ms"),
        "adsInheritSettings": field(data, 0x54), "adsSmoothTransition": field(data, 0x55, "?"),
        "adsActivateDelay": field(data, 0x56, "H", unit="ms"),
        "adsDeactivateDelay": field(data, 0x58, "H", unit="ms"),
        "aimerMouse": field(data, 0x5a, "?"), "aimerMotion": field(data, 0x5b, "?"),
        "aimerStick": field(data, 0x5c, "?"), "aimerMouseDPI": field(data, 0x5e, "H", unit="DPI"),
        "notifyAimChanges": field(data, 0x60, "?"), "notifyMaximumTurnSpeedExceeded": field(data, 0x61, "?"),
        "velocityBoundaryValue": field(data, 0x340, "H", unit="degrees/s"),
        "velocityBoundaryMode": field(data, 0x342),
        "hotkey": field(data, 0x350, labels=INPUTS), "hapticsMode": field(data, 0x351, labels=("Off", "Passthrough")),
        "mappingModifierMode": field(data, 0x859, labels=("Exclude", "Include", "Exclude all")),
        "mappingWaitVariance": field(data, 0x85a, unit="%"),
        "mappingAimMVariance": field(data, 0x85b, divisor=10, unit="%"),
        "mappingAimAVariance": field(data, 0x85c, divisor=10, unit="degrees"),
        "mappingQuickPull": field(data, 0x87e, labels=("Normal", "Right", "Left", "Both")),
        "mappingQuickPullSoftRelease": field(data, 0x87f, unit="%"),
        "mappingSuppressSABWarnings": field(data, 0x8f5, mask=1),
        "consoleConnectionMethodRequest": field(data, 0xa4a, labels=(
            "Disconnected", "Controller passthrough", "PS5 Remote Play", "PC XInput",
            "Mouse and keyboard", "Mouse, keyboard and controller")),
        "consoleUpdateRateRequest": field(data, 0xa4b, labels=("Standard", "250 Hz", "500 Hz", "1000 Hz")),
        "consoleStickUpscale": field(data, 0xa4c, labels=("Never", "Firing ADS", "Firing all", "Aim actions", "Always")),
        "universal": field(data, 0xa4d, "?"),
    }
    fields["aimerMouseDPI"]["display"] = fields["aimerMouseDPI"]["value"] * 100
    # Manager initializes newly editable settings on mode changes; this isn't live inheritance.
    inherit = fields["adsInheritSettings"]
    code = inherit["value"]
    if code <= 2:
        inherit.update(managerUI=("Inherit all", "Sensitivity only", "Inherit nothing")[code],
                       editableADS=("None", "Sensitivity", "All")[code],
                       hipToAdsCopyOnModeChange=("None", "Sensitivity", "Sensitivity and other aim settings")[code])
    boundary = fields["velocityBoundaryMode"]
    mode = boundary["value"]
    boundary["controllerTarget"] = {0: "Standard", 1: "Uniform", 2: "Limit", 3: "Reduce"}.get(mode, "Unknown")
    boundary["mouseTarget"] = {0: "Standard", 1: "Limit"}.get(mode, "Not listed")
    for i, suffix in enumerate(("SensitivityH", "SensitivityV", "ZoomH", "ZoomV",
                                *(f"Sight{n}" for n in range(8)), "View")):
        fields["inGame"+suffix] = field(data, 0x36+2*i, "H")
    for i in range(8):
        fields[f"velocitySightScale{i}"] = field(data, 0x343+i, unit="%")
    for axis, hip, ads in (("X", 0x2f8, 0x300), ("Y", 0x2fc, 0x320)):
        fields["velocityCalibrationHip"+axis] = field(data, hip, "i", divisor=1000)
        for i in range(8):
            fields[f"velocityCalibrationADS{axis}{i}"] = field(data, ads+4*i, "i", divisor=1000)
    for role, offset in (("ADS", 0x852), ("Fire", 0x854)):
        entry = field(data, offset, "H")
        entry["action"] = action(entry["value"], data[0x33], role=True)
        fields["mappingRole"+role] = entry
    for i in range(3):
        fields[f"mappingModifierTable{i}"] = field(data, 0x856+i, labels=INPUTS)
    for i, (suffix, label) in enumerate((("SAI", "Aiming inertia"), ("SAM", "Aiming micro"),
                                         ("SAL", "Aiming limit"), ("SS", "Movement stick"), ("T", "Triggers"))):
        fields["mappingSimulateAnalog"+suffix] = {**field(data, 0x85d+i, unit="%"), "label": label}
    for prefix, pos in (("mappingAimStick", 0x862), ("mappingMoveStick", 0x870)):
        fields[prefix+"AxialDeadzone"] = field(data, pos, divisor=10, unit="degrees")
        for i, suffix in enumerate(("InnerDeadzone", "OuterDeadzone", "BaseDeadzone", "XOffset", "YOffset")):
            fields[prefix+suffix] = field(data, pos+2+i*2, "H" if i < 3 else "h")
        fields[prefix+"Orientation"] = field(data, pos+12, "h", divisor=10, unit="degrees")
    for i, slot in enumerate(GROUPS):
        bit, nibble = 1 << (i % 8), 15 << (4 * (i % 2))
        fields["mappingGroupName"+slot] = field(data, 0x880+7*i, "7s")
        fields["mappingGroupMode"+slot] = field(data, 0x8e9+i//8, mask=bit, labels=("Non-exclusive", "Exclusive"))
        fields["mappingGroupStartup"+slot] = field(data, 0x8eb+i//8, mask=bit)
        fields["mappingGroupADSLevel"+slot] = field(data, 0x8ed+i//2, mask=nibble, labels={
            **{n: f"Sight {n}" for n in range(8)}, 8: "No override"})
        fields["mappingCategoryName"+slot] = field(data, 0x8f6+21*i, "21s")
        fields["mappingCategoryColor"+slot] = field(data, 0xa31+i//2, mask=nibble, labels=CATEGORY_COLORS)
    for i, suffix in enumerate(AUTO_BIND):
        fields["mappingAllowAutoBind"+suffix] = field(data, 0xa41+i//8, mask=1 << (i % 8))
    return fields


def game_details(fields, db, index):
    game = fields["gameUID"]["value"] << 16
    platform = fields["platform"]["value"]
    pos = index.get(game | 0x73)
    if pos is None:
        raise ValueError("Game UID not found in supplied XIMR")
    end = db.find(b"\0", pos, pos+256)
    if end < 0:
        raise ValueError("Invalid XIMR game name")
    fields["gameUID"]["label"] = db[pos:end].decode("utf-8")
    pos = index.get(game | (platform & 63) << 10 | 0x82)
    if pos is None:
        return False
    if pos + 0x144 + 8*0x66 > len(db):
        raise ValueError("Truncated XIMR calibration")
    groups = (["SensitivityH"], ["SensitivityV"], ["ZoomH"], ["ZoomV"],
              [f"Sight{i}" for i in range(8)], ["View"])
    for i, suffixes in enumerate(groups):
        low, high, step, radix, default = struct.unpack_from("<5i", db, pos+20*i)
        if not high:
            continue
        if not 0 <= radix <= 9:
            raise ValueError("Invalid XIMR decimal scale")
        for j, suffix in enumerate(suffixes):
            entry = fields["inGame"+suffix]
            if i == 4:
                start = pos+0x144+j*0x66
                end = db.find(b"\0", start, start+0x66)
                if end < 0:
                    raise ValueError("Invalid XIMR sight name")
                if end == start:
                    continue
                entry["label"] = db[start:end].decode("utf-8")
            entry.update(display=entry["value"] / 10**radix, radix=radix,
                         rawRange={"min": low, "max": high, "step": step, "default": default})
    return True


def unmapped(data, sections):
    used = bytearray(len(data))
    used[BINDING_START:BINDING_END] = b"\xff" * (BINDING_END - BINDING_START)
    for section in sections:
        for key, item in section.items():
            start = item["offset"]
            mask = item.get("mask", 255)
            for i in range(start, start+item["size"]):
                if used[i] & mask:
                    raise ValueError(f"Overlapping field {key} at {i:#x}")
                used[i] |= mask
    result = []
    i = 0
    while i < len(data):
        if not used[i]:
            start = i
            while i < len(data) and not used[i]:
                i += 1
            result.append({"offset": start, "size": i-start, "rawHex": data[start:i].hex()})
            continue
        if used[i] != 255:
            mask = 255 ^ used[i]
            result.append({"offset": i, "size": 1, "mask": mask, "rawHex": f"{data[i] & mask:02x}"})
        i += 1
    return result


def inspect_export(title, tag, raw, records, tail, repository=None):
    prefix = PREFIX[tag]
    report = {"title": title, "tag": tag, "version": int.from_bytes(raw[prefix-4:prefix], "big")}
    platform = None
    offset = 0
    if tag == "XMC":
        data = raw[prefix:]
        platform, offset = data[0x33], BINDING_START
        fields = config_fields(data)
        if repository is not None:
            report["gameCalibrationAvailable"] = game_details(fields, *repository)
        aims = {"Hip": aiming(data, 0x62), "ADS": aiming(data, 0x1ac)}
        report.update(config=fields, aimingList=aims, unmapped=unmapped(data, [fields, *aims.values()]))
        report["aimSources"] = [s for s in ("Mouse", "Motion", "Stick") if fields["aimer"+s]["value"]]
    rows = []
    for record in records:
        rows.append(binding(record, offset, platform))
        offset += len(record)
    report.update(mappingBindingList=rows, mappingBindingCount=len(rows))
    report["movementLayouts"] = list(dict.fromkeys(r["movementKeys"] for r in rows if "movementKeys" in r))
    report["inputFamilies"] = sorted({family for row in rows for family, prefix in
                                      (("Keyboard", "Key"), ("Mouse", "Mouse"), ("Controller", "Pad"))
                                      if row["inputName"].startswith(prefix)})
    if tag == "XMC":
        report["bindingTail"] = {"offset": offset, "size": len(tail), "rawHex": tail.hex()}
    return report
