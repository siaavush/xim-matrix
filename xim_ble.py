"""Talk to a XIM MATRIX over Bluetooth LE, mirroring Manager 7.00.20260714 (XIM::Tweaker).

Modes:
  scan               list advertising devices without connecting
  probe              read-only: firmware, config list, active slot
  compare CONFIG     read-only: diff the active config against an XMC file
  backup DIR         save every slot as a pasteable XMC in DIR, then reactivate the original slot
  load SLOT          make SLOT the active config
  add CONFIG REPO    add an XMC to the next empty slot and make it active (Manager's NewConfig)
  keep DIR SLOT...   back up every slot to DIR, then keep only SLOT... in that order (deletes the rest)
"""
import argparse
import asyncio, base64, struct, sys, time, zlib
from pathlib import Path
from bleak import BleakScanner, BleakClient
from bleak.exc import BleakError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xim
import xim_fields as fields

SERVICE = "b7af0000-11d7-4d47-94ea-c7e255720093"
WRITE = "b7af0001-11d7-4d47-94ea-c7e255720093"
NOTIFY = "b7af0002-11d7-4d47-94ea-c7e255720093"
CLIENT = b"7.00.20260714"
FIRMWARE_EXPORT = {"7.00.20260930": 20260930}
CONFIG_SIZE = fields.CONFIG_SIZE
SLOTS = 0x18
FILLED = range(0x864, 0x866)  # mappingAimStickInnerDeadzone, set from database info on add

TABLE = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TABLE.append(c)


def crc(packet):
    # Manager seeds with 0xff (not 0xffffffff) and skips the CRC field at bytes 4..7.
    if not packet:
        return 0xFFFFFF00
    value = 0xFF
    for i, b in enumerate(packet):
        if i & ~3 != 4:
            value = TABLE[(b ^ value) & 0xFF] ^ (value >> 8)
    return ~value & 0xFFFFFFFF


assert crc(b"") == 0xFFFFFF00


class Device:
    def __init__(self, client):
        self.client = client
        self.buffer = bytearray()
        self.queue = asyncio.Queue()
        self.next_id = 0
        self.log = []
        self.t0 = time.time()

    def on_notify(self, _, data):
        self.buffer += data
        if len(self.buffer) > 2 and len(self.buffer) - 2 == struct.unpack_from("<H", self.buffer)[0]:
            self.queue.put_nowait(bytes(self.buffer[2:]))
            self.buffer.clear()

    def alloc(self):
        self.next_id = (self.next_id + 1) & 0xFFFF
        return 1 if self.next_id & 0xFFFE == 0 else self.next_id

    async def command(self, cmd, body=b"", size=8, length=None):
        packet = bytearray(struct.pack("<BBH", cmd, 0, self.alloc()) + b"\0" * 4 + body)
        if length:
            packet += b"\0" * (length - len(packet))
        struct.pack_into("<I", packet, 4, crc(packet))
        failures = 0
        self.log.append((round(time.time() - self.t0, 3), hex(cmd), body[:4].hex()))
        while True:
            while not self.queue.empty():
                self.queue.get_nowait()
            await self.client.write_gatt_char(WRITE, bytes(packet), response=False)
            try:
                reply = await asyncio.wait_for(self._matching(packet), 1.5)
            except asyncio.TimeoutError:
                reply = None
            if reply is not None and len(reply) >= 8 and struct.unpack_from("<I", reply, 4)[0] == crc(reply):
                if reply[1] == 1 and failures < 4 and cmd not in (0x1E, 0x1F):
                    failures += 1
                    await asyncio.sleep(0.1)
                    continue
                if reply[1] == 0 and len(reply) == size:
                    return reply
            if cmd in (0x1E, 0x1F):
                raise RuntimeError("Persistence not confirmed; probe before retrying")
            failures += 1
            if failures > 4:
                raise RuntimeError(f"command 0x{cmd:02x} failed: {reply.hex() if reply else 'timeout'}")

    async def _matching(self, packet):
        while True:
            reply = await self.queue.get()
            if len(reply) >= 4 and reply[2:4] == packet[2:4]:
                return reply

    async def begin(self):
        for _ in range(3):
            await self.command(0x00)
        reply = await self.command(0x01, CLIENT.ljust(32, b"\0"), 0x38, 0x28)
        firmware = reply[8:40].split(b"\0")[0].decode(errors="replace")
        minimum, accepted = struct.unpack_from("<I", reply, 40)[0], reply[52]
        if accepted != 1:
            raise RuntimeError(f"session rejected: firmware {firmware}, minimum manager {minimum}")
        return firmware

    async def end(self):
        await self.command(0xFF)

    async def count(self):
        return struct.unpack_from("<I", await self.command(0x33, size=12), 8)[0]

    async def info(self, slot):
        reply = await self.command(0x32, struct.pack("<I", slot), 0x3C)
        name = reply[8:56].split(b"\0")[0].decode(errors="replace")
        return name, struct.unpack_from("<H", reply, 56)[0], reply[59]

    async def active_index(self):
        return struct.unpack_from("<I", await self.command(0x0B, size=12), 8)[0]

    async def load(self, slot):
        await self.command(0x29, struct.pack("<I", slot), 8, 12)

    async def read_active_config(self):
        data = b""
        for block in range(6):
            reply = await self.command(0x0A, struct.pack("<I", block), 0x1D0)
            data += reply[8:8 + (0x1B8 if block == 5 else 0x1C8)]
        return data

    async def write_database(self, index, translator):
        assert len(translator) == 68 * 0x50 + 0x10
        await self.command(0x14)
        for block in range(0x45):
            chunk = translator[block * 0x50:block * 0x50 + (0x10 if block == 0x44 else 0x50)]
            await self.command(0x17, struct.pack("<IBB", block, index, 1) + chunk, 8, 0x60)
        await self.command(0x1D)
        return (await self.command(0x0D, size=0x6C))[8:]

    async def write_config(self, config):
        await self.command(0x14)
        for block in range(0x1F):
            chunk = config[block * 0x58:block * 0x58 + (0x50 if block == 0x1E else 0x58)]
            await self.command(0x15, struct.pack("<I", block) + chunk, 8, 100)
        await self.command(0x1D)


def load_config(path, *, for_add=False):
    text = Path(path).expanduser().read_text(encoding="utf-8-sig")
    title, tag, raw, rows, tail = xim.parse(text)
    if tag != "XMC":
        raise SystemExit(f"stop: {path} is not a full XMC config")
    data = bytearray(raw[fields.PREFIX[tag]:])
    if for_add:
        report = fields.inspect_export(title, tag, raw, rows, tail)
        config = report["config"]
        if not config["name"]["value"] or config["platform"]["label"] == "Unknown":
            raise ValueError("Cannot add an unnamed or unknown-platform profile")
        if any(tail) or any(r["inputName"] == "Unknown" or not r["actions"] or
                            any(a["token"] is None for a in r["actions"]) for r in report["mappingBindingList"]):
            raise ValueError("Unsupported records or nonzero binding tail; import through Manager")
        # Keep direct writes narrower than offline edits. Movement layouts share the same analog record.
        for row, decoded in zip(rows, report["mappingBindingList"], strict=True):
            if "movementKeys" in decoded and row[1] == 0xc7 and not (row[3] & 3):
                continue
            xim.validate_simple(row)
    return data


def export(config, firmware):
    if firmware not in FIRMWARE_EXPORT or len(config) != CONFIG_SIZE:
        raise ValueError("Unsupported firmware or config size; cannot verify backup")
    tag = "XMC".encode("utf-16-be")
    raw = len(tag).to_bytes(4, "big") + tag + FIRMWARE_EXPORT[firmware].to_bytes(4, "big") + config
    name = config[:0x30].split(b"\0")[0].decode("utf-8")
    blob = len(raw).to_bytes(4, "big") + zlib.compress(raw)
    text = f">>> XIM MATRIX [{name}] START COPY >>>\nXMC:{base64.b64encode(blob).decode()}:XMC\n<<< XIM MATRIX END COPY <<<\n"
    if xim.parse(text)[2] != raw:
        raise ValueError("Backup does not match device bytes")
    return text


def translators(repo_path, config):
    try:
        db, table = xim.read_repository(repo_path)
    except ValueError as error:
        raise SystemExit(f"stop: {error}") from error
    game, platform = struct.unpack_from("<H", config, 0x30)[0], config[0x33]
    out = []
    for kind in (0x8C, 0x8D):  # Hip, ADS translator
        offset = table.get(kind | (platform & 0x3F) << 10 | game << 16)
        if offset is None:
            raise SystemExit(f"stop: repository has no translator for game {game} platform {platform}")
        end = offset + 0x30 + 68 * 0x50 + 0x10
        if end > len(db) or any(offset < other < end for other in table.values()):
            raise SystemExit("stop: truncated XIMR translator")
        out.append(db[offset + 0x30:end])
    return out


async def listing(dev):
    total = await dev.count()
    if total > SLOTS:
        raise SystemExit("stop: unsupported slot count")
    slots = [await dev.info(i) for i in range(SLOTS)]
    print("config count:", total)
    for i, (name, game, platform) in enumerate(slots):
        if name:
            print(f"  slot {i:2}: {name!r} game={game} platform={platform}")
    active = await dev.active_index()
    print("active index:", active)
    if total and active >= total:
        print("warning: active slot is outside the saved list; use load to restore a saved slot")
    if [bool(s[0]) for s in slots] != [i < total for i in range(SLOTS)]:
        raise SystemExit("stop: slot list is not compact; inspect in Manager")
    return total


async def backup(dev, total, firmware, outdir):
    previous = await dev.active_index()
    if previous >= total:
        raise SystemExit("stop: select a saved slot before backing up")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    configs = []
    directory = Path(outdir).expanduser()
    directory.mkdir(parents=True, exist_ok=True)
    try:
        for slot in range(total):
            await dev.load(slot)
            if await dev.active_index() != slot:
                raise SystemExit(f"stop: could not activate slot {slot} for backup")
            configs.append(await dev.read_active_config())
            text = export(configs[-1], firmware)
            out = directory / f"xim-slot{slot}-{stamp}.txt"
            with out.open("x", encoding="utf-8") as f:
                f.write(text)
            if load_config(out) != configs[-1]:
                raise SystemExit(f"stop: failed backup verification for slot {slot}")
            print(f"backed up slot {slot} -> {out}")
    finally:
        await dev.load(previous)
        if await dev.active_index() != previous:
            raise SystemExit(f"RESTORE NEEDED: run load {previous}")
    return configs


async def run(dev, mode, args, firmware, confirm_delete=False):
    if firmware not in FIRMWARE_EXPORT:
        raise SystemExit(f"stop: unsupported firmware {firmware}; no configuration commands sent")
    total = await listing(dev)
    if mode == "probe":
        return
    if mode == "compare":
        active, ref = await dev.read_active_config(), load_config(args[0])
        diff = [hex(i) for i in range(CONFIG_SIZE) if active[i] != ref[i] and i not in FILLED]
        print(f"active vs {args[0]}: {len(diff)} bytes differ (ignoring 0x864-0x865)", diff[:16])
    elif mode == "backup":
        await backup(dev, total, firmware, args[0])
    elif mode == "load":
        slot = int(args[0])
        if not 0 <= slot < total:
            raise SystemExit(f"stop: slot {slot} does not exist")
        await dev.load(slot)
        if await dev.active_index() != slot:
            raise SystemExit(f"stop: active slot does not match {slot}")
        print("active index:", slot)
    elif mode == "keep":
        kept = [int(s) for s in args[1:]]
        previous = await dev.active_index()
        if not kept or len(set(kept)) != len(kept) or not all(0 <= s < total for s in kept):
            raise SystemExit("stop: give distinct existing slots to keep")
        if previous not in kept:
            raise SystemExit(f"stop: active slot {previous} would be deleted; load a kept slot first")
        if len(kept) < total and not confirm_delete:
            raise SystemExit("stop: keep would delete slots; confirm the exact selection with --confirm-delete")
        await backup(dev, total, firmware, args[0])
        active = await dev.read_active_config()
        order = bytes(kept) + b"\xff" * (SLOTS - len(kept))
        print("sending config order", order[:len(kept)].hex(" "))
        await dev.command(0x1F, order, 8, 0x20)
        total = await listing(dev)
        same = await dev.read_active_config() == active
        print("active config unchanged:", same)
        if total != len(kept) or await dev.active_index() != kept.index(previous) or not same:
            raise SystemExit("stop: device state after reorder is unexpected; compare with the backups")
    elif mode == "add":
        config = load_config(args[0], for_add=True)
        hip, ads = translators(args[1], config)
        if total >= SLOTS:
            raise SystemExit("stop: all slots are full")
        previous = await dev.active_index()
        if total and previous >= total:
            raise SystemExit("stop: restore a saved slot before adding")
        name = config[:0x30].split(b"\0")[0].decode(errors="replace")
        print(f"adding {name!r} to slot {total}")
        started = time.time()
        try:
            await dev.command(0x14)
            await dev.load(total)
            await dev.write_database(0, hip)
            info = await dev.write_database(1, ads)
            struct.pack_into("<H", config, 0x864, min(struct.unpack_from("<HH", info, 0x60)))
            await dev.write_config(bytes(config))
            await dev.command(0x1D)
        except (BleakError, RuntimeError, OSError, asyncio.TimeoutError) as error:
            recovery = f"run load {previous}" if total else "inspect in Manager"
            raise SystemExit(f"RESTORE NEEDED: write failed before save: {error}; {recovery}") from error
        print("Saving. If confirmation fails, probe and compare before retrying.")
        await dev.command(0x1E, b"\0\1\1", 8, 12)
        print(f"written in {time.time() - started:.1f}s")
        if (await listing(dev) != total + 1 or await dev.active_index() != total
                or await dev.read_active_config() != bytes(config)):
            raise SystemExit("stop: save or read-back mismatch; inspect in Manager before retrying")
        print("read-back matches: True")
    else:
        raise SystemExit(__doc__)


async def discover(address, scan):
    results = await BleakScanner.discover(timeout=8.0, return_adv=True)
    devices = [d for d, adv in results.values() if SERVICE in {u.lower() for u in adv.service_uuids or []}]
    if address:
        devices = [d for d in devices if d.address.casefold() == address.casefold()]
    if not devices:
        raise SystemExit("XIM MATRIX not found: verify the ID, disconnect Manager and wake the intended device")
    if scan or len(devices) > 1:
        for device in devices:
            print(device.address, repr(device.name))
        if scan:
            return None
        raise SystemExit("stop: multiple XIM devices; select the intended one with --device ID")
    return devices[0]


async def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("scan", "probe", "compare", "backup", "load", "add", "keep"))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--device", metavar="ID", help="Exact Bluetooth address or OS identifier from scan")
    parser.add_argument("--confirm-delete", action="store_true", help="Allow keep to remove omitted slots")
    options = parser.parse_intermixed_args()
    mode, args = options.mode, options.args
    need = dict(scan=0, probe=0, compare=1, backup=1, load=1, add=2)
    if not (len(args) >= 2 if mode == "keep" else need.get(mode) == len(args)):
        parser.error("Wrong number of arguments; see --help")
    if options.confirm_delete and mode != "keep":
        parser.error("--confirm-delete only applies to keep")
    if mode in ("load", "backup", "add", "keep") and not options.device:
        parser.error("Select the intended device with --device ID from scan before changing slots")
    found = await discover(options.device, mode == "scan")
    if found is None:
        return
    async with BleakClient(found, timeout=20.0) as client:
        print("connected", found.address, "mtu", client.mtu_size)
        dev = Device(client)
        await client.start_notify(NOTIFY, dev.on_notify)
        firmware = await dev.begin()
        print("firmware:", firmware)
        try:
            await run(dev, mode, args, firmware, options.confirm_delete)
        finally:
            if client.is_connected:
                await dev.end()
                await client.stop_notify(NOTIFY)


if __name__ == "__main__":
    asyncio.run(main())
