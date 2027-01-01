"""Offline generalized editor checks. No personal exports or game downloads."""

import contextlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import xim
import xim_bindings as bindings
import xim_fields as fields
from test_fields import block


def profile(game=12, platform=4, rows=b""):
    data = bytearray(fields.CONFIG_SIZE)
    data[:5] = b"Test\0"
    struct.pack_into("<HBB", data, 0x30, game, 0, platform)
    data[0x5a] = 1
    struct.pack_into("<H", data, 0x5e, 80)
    data[fields.BINDING_START:fields.BINDING_START+len(rows)] = rows
    data[0x8ed] = 0x68
    data[0xa42] = 0x80
    data[0x72+84:0x72+86] = b"\xab\xcd"
    data[-1] = 245
    return block(data)


class EditorTests(unittest.TestCase):
    def edit(self, text, *args):
        with tempfile.TemporaryDirectory() as folder:
            src, dst = Path(folder)/"source", Path(folder)/"copy"
            src.write_text(text)
            with patch.object(sys, "argv", ["xim.py", str(src), *args, "-o", str(dst)]), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    xim.main()
                except SystemExit:
                    self.assertFalse(dst.exists())
                    raise
                finally:
                    self.assertEqual(src.read_text(), text)
            return dst.read_text()

    def test_platforms_and_layout_come_from_export(self):
        movement = bytes.fromhex("22 c7 ff 04 01 00 02 00")
        for platform, label in ((1, "Cross"), (4, "A"), (5, "Cross"), (6, "A")):
            src = profile(platform=platform, rows=movement)
            edited = self.edit(src, "--bind", f"W={label}", "--bind", "MouseScrollUp=KeyF8")
            report = xim.inspect_fields(edited)
            self.assertEqual(report["movementLayouts"], ["ESDF"])
            self.assertEqual(report["inputFamilies"], ["Keyboard", "Mouse"])
            self.assertEqual(report["aimSources"], ["Mouse"])
            self.assertEqual(report["mappingBindingList"][1]["actions"][0]["word"], 0x1731)
            self.assertEqual(report["mappingBindingList"][1]["actions"][0]["button"], label)
            with self.assertRaises(SystemExit):
                self.edit(src, "--bind", f"E={label}")
        with self.assertRaises(SystemExit):
            self.edit(profile(), "--bind", "F=Cross")

    def test_game_presets_do_not_leak(self):
        source = self.edit(profile(4548, 5), "--set", "mappingCategoryNameA=Slim-JIM ",
                           "--set", "mappingCategoryNameB=Hor-Wiring")
        edited = self.edit(source, "--bind", "V=SLIMJIM", "--bind", "Z=HOTWIRE")
        expected = bytes.fromhex("38 c0 0f 06 01 00 44 d9 3c c2 1f 16 01 00 f1 14 4c 15 a0 0f af 10 f6 ff")
        self.assertEqual(b"".join(xim.parse(edited)[3]), expected)
        blank = self.edit(profile(4548, 5), "--bind", "V=SLIMJIM")
        self.assertIsNone(xim.inspect_fields(blank)["mappingBindingList"][0]["categorySlot"])
        custom = self.edit(profile(4548, 5), "--set", "mappingCategoryNameG=Slim-JIM", "--bind", "V=SLIMJIM")
        self.assertEqual(xim.inspect_fields(custom)["mappingBindingList"][0]["categorySlot"], "G")
        for other in (profile(4548, 4), profile(312, 5), block(expected[8:], "XMMB")):
            with self.assertRaises(SystemExit):
                self.edit(other, "--bind", "Z=HOTWIRE")

    def test_advanced_row_and_ambiguous_inputs(self):
        src = profile(rows=bytes.fromhex("28 c0 ff 06 01 00 31 17") * 2)
        with self.assertRaises(SystemExit):
            self.edit(src, "--bind", "F=RT")
        changes = {"condition": "Double", "activation": "ADS only", "group": "C", "category": "D",
                   "modifier": 1, "finish": True, "toggle": True, "variance": False,
                   "actions": ["RT:64", "Wait:11250", "Tap:A", "EnableGroup:O"]}
        copy = self.edit(src, "--row", "2="+json.dumps(changes))
        a, b = xim.inspect_fields(copy)["mappingBindingList"]
        self.assertEqual(a["rawHex"], "28c0ff0601003117")
        self.assertEqual(b["rawHex"][:12], "286c32190100")
        self.assertEqual([a["value"] for a in b["actions"][:4]], [64, 10000, 1000, 250])
        self.assertEqual(b["actions"][4]["mode"], "Tap")
        self.assertEqual(b["actions"][5]["group"], "O")
        updated = self.edit(copy, "--row", '2={"finish":false}')
        self.assertEqual(xim.parse(updated)[3][1][4:], xim.parse(copy)[3][1][4:])

    def test_analog_thresholds_and_record_slack(self):
        src = profile(rows=bytes.fromhex("a8 6c 32 03 06 00 12 34"))
        copy = self.edit(src, "--row", '1={"threshold":3}', "--row",
                         'new={"input":"KeyMVMT","movementKeys":"Arrows","actions":["LeftStick"]}')
        self.assertEqual(xim.parse(copy)[3], [bytes.fromhex("a8 6c 32 03 03 00 12 34"),
                                             bytes.fromhex("22 c7 ff 04 09 00 02 00")])
        with self.assertRaises(SystemExit):
            self.edit(copy, "--bind", "Up=A")
        with self.assertRaises(SystemExit):
            self.edit(copy, "--row", '2={"actions":["Tap:A"]}')

    def test_scales_masks_curve_and_preserved_bytes(self):
        src = profile()
        out = self.edit(src, "--set", "Hip.mouseSensitivity=4.7", "--set", "ADS.motionSensitivity=1.25",
                        "--set", "mappingSimulateAnalogSAL=40", "--set", "Hip.mouseSmoothingStandardResponse=2.1",
                        "--set", "mappingMoveStickOuterDeadzone=30000", "--set", "mappingMoveStickInnerDeadzone=2000",
                        "--set", "Hip.mouseCurve=[[0,0],[6000,4000],[10000,10000]]",
                        "--set", "mappingGroupADSLevelA=2", "--set", "mappingAllowAutoBindPadButtons=true")
        expected = bytearray(xim.parse(src)[2][14:])
        for offset, value in ((0x62, 47), (0x21c, 125), (0x68, 21), (0x872, 2000), (0x874, 30000)):
            struct.pack_into("<H", expected, offset, value)
        expected[0x85f], expected[0x8ed], expected[0xa42] = 40, 0x62, 0x81
        expected[0x72:0xc6] = struct.pack("<6H", 0, 0, 6000, 4000, 10000, 10000) + b"\xff"*72
        self.assertEqual(xim.parse(out)[2][14:], expected)

    def test_unsafe_or_unrepresentable_edits_leave_no_output(self):
        for setting in ("platform=5", "gameUID=42", "Hip.mouseSensitivity=1.23", "aimerMouseDPI=8040",
                        "mappingSimulateAnalogSAL=101", "mappingGroupADSLevelA=9", "inGameZoomV=5",
                        "Hip.mouseCurve=[[0,0],[9999,0],[8000,1],[9000,1],[10000,10000]]"):
            with self.subTest(setting=setting), self.assertRaises(SystemExit):
                self.edit(profile(), "--set", setting)
        for action in ("Tap:RT", "RT:101", "Wait:500001", "RightStickAngle:360", "EnableGroup:P"):
            with self.subTest(action=action), self.assertRaises(SystemExit):
                self.edit(profile(), "--bind", "G="+action)

    def test_unknown_tail_cannot_be_truncated(self):
        data = bytearray(fields.CONFIG_SIZE)
        data[fields.BINDING_END-1] = 33
        src = block(data)
        copy = self.edit(src, "--set", "Hip.mouseInvert=2")
        self.assertEqual(xim.parse(copy)[4], xim.parse(src)[4])
        with self.assertRaises(SystemExit):
            self.edit(src, "--bind", "MouseForward=KeySpace")

    def test_named_inputs_and_action_ranges_round_trip(self):
        for num, name in fields.INPUTS.items():
            if num:
                self.assertEqual(bindings.key(name), num)
        for lo, hi, token, _ in fields.ACTIONS:
            for word in {lo, (lo+hi)//2, hi}:
                action = fields.action(word)
                spec = "#"+token
                if "mode" in action:
                    spec = action["mode"]+":"+spec
                for param in ("value", "group", "direction", "sight", "slot", "only"):
                    if param in action:
                        spec += ":"+str(action[param])
                self.assertEqual(bindings.action_word(spec), word, spec)
