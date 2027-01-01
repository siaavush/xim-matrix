"""Use only simulated devices. Never scan for Bluetooth hardware."""

import importlib.util
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

if importlib.util.find_spec("bleak") is None:
    raise unittest.SkipTest("Use the BLE environment for device simulations")

import xim_ble as ble


class BluetoothTests(unittest.IsolatedAsyncioTestCase):
    async def test_target_must_be_unambiguous(self):
        results = {key: (SimpleNamespace(address=key, name="MATRIX"), SimpleNamespace(service_uuids=[ble.SERVICE]))
                   for key in ("ID1", "ID2")}
        with patch.object(ble.BleakScanner, "discover", new=AsyncMock(return_value=results)):
            self.assertIsNone(await ble.discover(None, True))
            with self.assertRaisesRegex(SystemExit, "multiple"):
                await ble.discover(None, False)
            with self.assertRaisesRegex(SystemExit, "not found"):
                await ble.discover("other", False)
            self.assertEqual((await ble.discover("id2", False)).address, "ID2")

    async def test_firmware_and_deletion_guards(self):
        dev = AsyncMock()
        with self.assertRaisesRegex(SystemExit, "unsupported firmware"):
            await ble.run(dev, "load", ["0"], "7.00.20990101")
        dev.count.assert_not_awaited()
        dev.active_index.return_value = 1
        with patch.object(ble, "listing", return_value=2), self.assertRaisesRegex(SystemExit, "confirm-delete"):
            await ble.run(dev, "keep", ["backups", "1"], "7.00.20260930")
        dev.load.assert_not_awaited()
        dev.command.assert_not_awaited()

    async def test_failed_backup_restores_original_slot(self):
        dev = AsyncMock()
        dev.active_index.side_effect = [1, 0, 1]
        dev.read_active_config.return_value = b"truncated"
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError, "config size"):
            await ble.backup(dev, 2, "7.00.20260930", folder)
        dev.load.assert_awaited_with(1)

    async def test_uncertain_save_never_replayed(self):
        client = AsyncMock()
        dev = ble.Device(client)
        with patch.object(dev, "_matching", return_value=b"bad"), self.assertRaisesRegex(RuntimeError, "confirmed"):
            await dev.command(0x1e)
        client.write_gatt_char.assert_awaited_once()

    async def test_read_back_mismatch_stops_add(self):
        dev = AsyncMock()
        dev.active_index.side_effect = [0, 1]
        dev.read_active_config.return_value = bytes(ble.CONFIG_SIZE)
        dev.write_database.return_value = bytes(100)
        config = bytearray(ble.CONFIG_SIZE)
        config[:4] = b"Test"
        with patch.object(ble, "listing", side_effect=[1, 2]), patch.object(ble, "load_config", return_value=config), \
                patch.object(ble, "translators", return_value=(b"hip", b"ads")), \
                self.assertRaisesRegex(SystemExit, "read-back mismatch"):
            await ble.run(dev, "add", ["profile", "repo"], "7.00.20260930")
