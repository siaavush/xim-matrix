"""Offline checks. No device, game download or personal export required."""

import base64
import struct
import unittest
import zlib

import xim
import xim_fields as fields
import xim_settings


def block(payload, tag="XMC", version=20260930):
    name = tag.encode("utf-16-be")
    prefix = struct.pack(">I", len(name)) + name + struct.pack(">I", version)
    raw = prefix + (bytes([len(payload)]) if tag == "XMMB" else b"") + payload
    encoded = base64.b64encode(struct.pack(">I", len(raw)) + zlib.compress(raw)).decode()
    return f">>> XIM MATRIX [Test] START COPY >>>\n{tag}:{encoded}:{tag}\n<<< XIM MATRIX END COPY <<<"


class FieldTests(unittest.TestCase):
    def test_all_storage_and_packed_fields(self):
        data = bytearray(0xaa0)
        data[0:5] = b"Test\0"
        struct.pack_into("<H", data, 0x5e, 180)
        struct.pack_into("<H", data, 0x62, 20)
        struct.pack_into("<H", data, 0x1ac, 50)
        data[0x72:0xc8] = struct.pack("<6H", 0, 0, 5000, 5000, 10000, 10000) + b"\xff"*72 + b"\xab\xcd"
        struct.pack_into("<i", data, 0x33c, 4567)
        struct.pack_into("<h", data, 0x87c, -225)
        data[0x8ea] = 0xc0
        data[0x8ed] = 0x28
        data[0xa31] = 0x43
        data[0xa42] = 0x81
        data[0xa9f] = 123
        r = xim.inspect_fields(block(data, version=20260714))
        c, aims = r["config"], r["aimingList"]
        self.assertEqual(c["aimerMouseDPI"]["display"], 18000)
        self.assertEqual([a["mouseSensitivity"]["display"] for a in aims.values()], [2.0, 5.0])
        self.assertEqual(aims["Hip"]["mouseCurve"]["points"][2:4], [[10000, 10000], [None, None]])
        self.assertEqual(c["velocityCalibrationADSY7"]["value"], 4567)
        self.assertEqual(c["mappingMoveStickOrientation"]["display"], -22.5)
        self.assertEqual(c["mappingGroupModeO"]["value"], 1)
        self.assertEqual(c["mappingGroupADSLevelB"]["value"], 2)
        self.assertEqual(c["mappingCategoryColorA"]["value"], 3)
        self.assertTrue(c["mappingAllowAutoBindPadButtons"]["value"])
        self.assertFalse(c["mappingAllowAutoBindPadLeftTrigger"]["value"])
        self.assertEqual(r["unmapped"][-1]["rawHex"][-2:], "7b")
        self.assertEqual(aims["Hip"]["mouseCurve"]["trailerHex"], "abcd")
        self.assertEqual(sum(x["size"] for x in r["unmapped"] if "mask" not in x), 157)
        self.assertEqual(sum(x.get("mask", 0).bit_count() for x in r["unmapped"]), 24)

    def test_extended_records_outside_legacy_decoder(self):
        data = bytearray(0xaa0)
        data[0x352:0x362] = bytes.fromhex("a8 6c 32 03 06 00 12 34 02 c2 ff 06 ab cd f6 ff")
        text = block(data)
        a, b = xim.inspect_fields(text)["mappingBindingList"]
        self.assertEqual((a["conditionName"], a["activationName"], a["modifier"]), ("Double", "ADS only", 1))
        self.assertTrue(a["toggle"] and a["finish"] and a["variance"])
        self.assertEqual((a["groupSlot"], a["categorySlot"], a["thresholdDegrees"]), ("C", "D", 270))
        self.assertEqual(a["actions"], [])
        self.assertEqual((b["offset"], b["rumbleFingerprint"], b["actions"][0]["value"]), (0x35a, "CDAB", 2000))
        with self.assertRaises(ValueError):
            xim.decode(text)

    def test_actions_and_edit_boundary(self):
        text = block(bytes.fromhex("3c c2 1f 16 01 00 f1 14 4c 15 a0 0f af 10 f6 ff"), "XMMB")
        row, = xim.inspect_fields(text)["mappingBindingList"]
        self.assertEqual([a["value"] for a in row["actions"]], [100, 90, 100, 270, 2000])
        title, tag, raw, rows = xim.decode(text)
        moved = xim.change(tag, rows, {0x3c: 0x2a}, {})
        _, _, _, changed = xim.decode(xim.encode(title, tag, raw, moved))
        self.assertEqual(changed, [b"\x2a" + rows[0][1:]])
        self.assertEqual(fields.action(0x16bf, 5)["button"], "L2")
        self.assertEqual(xim.describe(b"\xbf\x16", 5), "L2:0%")
        self.assertEqual(xim.describe(b"\xbf\x16"), "LEFTTRIGGER:0%")
        self.assertEqual(fields.action(0x1724, 5)["mode"], "Release")
        self.assertIsNone(fields.action(8250)["token"])
        with self.assertRaises(ValueError):
            xim.step("TAP:R2")

    def test_bad_lengths_strings_and_coordinates(self):
        for record in (b"\x01\xc2\xff\x0a" + bytes(4), b"\x01\xc2\xff\xce" + bytes(104),
                       bytes(8), b"\x01\xc2\xff\x06" + bytes(5)):
            with self.assertRaises(ValueError):
                xim.inspect_fields(block(record, "XMMB"))
        for offset, invalid in ((0x880, b"1234567"), (0x298, struct.pack("<H", 10001))):
            data = bytearray(0xaa0)
            data[offset:offset+len(invalid)] = invalid
            with self.assertRaises(ValueError):
                xim.inspect_fields(block(data))

    def test_game_specific_scale(self):
        data = bytearray(0xaa0)
        struct.pack_into("<HBB", data, 0x30, 1, 0, 5)
        struct.pack_into("<H", data, 0x36, 375)
        c = fields.config_fields(data)
        db = bytearray(0x500)
        db[:5] = b"Game\0"
        struct.pack_into("<5i", db, 5, 10, 400, 5, 2, 400)
        self.assertFalse(fields.game_details(c, db, {0x10073: 0}))
        self.assertNotIn("display", c["inGameSensitivityH"])
        self.assertTrue(fields.game_details(c, db, {0x10073: 0, 0x11482: 5}))
        self.assertEqual(c["inGameSensitivityH"]["display"], 3.75)
        title, _, raw, _, _ = xim.parse(block(data))
        report = {"tag": "XMC", "config": c}
        _, edited = xim_settings.update(title, raw, report, ["inGameSensitivityH=3.80"])
        self.assertEqual(struct.unpack_from("<H", edited, 14+0x36)[0], 380)
        with self.assertRaises(ValueError):
            xim_settings.update(title, raw, report, ["inGameSensitivityH=3.81"])


if __name__ == "__main__":
    unittest.main()
