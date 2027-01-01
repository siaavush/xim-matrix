# XIM MATRIX Bluetooth LE protocol

Source: Manager 7.00.20260714 (Java `Wireless`, native `XIM::Tweaker` in the library cited in [fields.md](fields.md)). Original device operations were verified on firmware 7.00.20260930. The generalized discovery and guards have offline simulations only.

## Use

Run in a Python 3.10+ environment with `bleak` installed. `scan` does not connect. Use the exact OS identifier from the current scan. Never guess a target from a name.

```sh
python3 xim_ble.py scan
python3 xim_ble.py --device "$ID" probe
python3 xim_ble.py --device "$ID" compare "$CONFIG"
```

Only after the user requests a slot change, run the relevant command with `--device "$ID"`: `backup DIR`, `load SLOT`, `add CONFIG REPO`, or `keep DIR SLOT...`. Slots are zero-based. `keep` requires `--confirm-delete` if any slots are omitted. Confirm the exact removal with the user before using that flag. Do not run these as a batch. `backup` temporarily changes the active profile. Stop gameplay first.

`add` needs a named XMC and both translators. Only simple held, press and analog records with known actions and supported flags/thresholds pass this conservative gate. Other exports can still be edited offline and imported via Manager. An unknown firmware stops after identification. Do not infer an export version from a firmware suffix.

Verify the active index and read-back. If the connection drops before save, probe first and restore the previous saved slot with `load` if needed. If save or reorder confirmation is missing, inspect the device before retrying. Never repeat an uncertain write automatically.

## Link

- Advertised name `XMMANAGE`. Service `b7af0000-11d7-4d47-94ea-c7e255720093`.
- Write characteristic `b7af0001-...` (write without response). Notify characteristic `b7af0002-...`.
- MTU 515, max write 512. Send one packet per write.
- Each reply starts with a 2-byte little-endian length. Join notifications until `len(buffer) - 2 == length`.
- Pairing is only checked by the app: Manager stores 6 bytes from advertisement bytes 36-41. The device does not enforce pairing.
- The XIM serves one BLE client. While the phone Manager is connected, the device does not advertise.

## Packet

- Byte 0: command. Byte 1: status. Bytes 2-3: little-endian request ID. Increment it and never send 0.
- Bytes 4-7: CRC32. Use the reflected `0xEDB88320` table and seed `0xFF` (not `0xFFFFFFFF`). Skip bytes 4-7, then apply a bitwise NOT.
- Pad each request to its fixed length. A reply echoes the request ID and carries a valid CRC.
- Status 0: OK; the reply length must match. Status 1: busy; wait 100 ms and resend. Allow at most 4 retries. Timeout: 1.5 s. Never replay a failed SaveActives or SaveConfigOrder.

## Commands

| Cmd | Name | Request -> reply | Body |
|---|---|---|---|
| `0x00` | Ping | 8 -> 8 | |
| `0x01` | BeginSession | 0x28 -> 0x38 | 32-byte client name `7.00.20260714`. Reply: firmware `[8:40]`, minimum Manager u32 `@40`, accept u8 `@52` |
| `0x0a` | ReadActiveConfigBlock | 12 -> 0x1d0 | u32 block 0-5. Data `@8`: 0x1c8 bytes; 0x1b8 for block 5 |
| `0x0b` | ReadActiveConfigIndex | 8 -> 12 | u32 `@8` |
| `0x0d` | ReadActiveDatabaseInfo | 8 -> 0x6c | |
| `0x14` | BeginActiveWrite | 8 -> 8 | |
| `0x15` | WriteActiveConfigBlock | 100 -> 8 | u32 block 0-30, then 0x58 bytes; 0x50 for block 30 |
| `0x17` | WriteActiveDatabaseBlock | 0x60 -> 8 | u32 block 0-68, u8 database (0 Hip, 1 ADS), u8 `1`, data `@14`: 0x50 bytes; 0x10 for block 68 |
| `0x1d` | EndActiveWrite | 8 -> 8 | |
| `0x1e` | SaveActives | 12 -> 8 | 3 flag bytes. New config: `00 01 01`. Save existing: `00 01 00` |
| `0x1f` | SaveConfigOrder | 32 -> 8 | 24 slot indices; `0xff` marks unused |
| `0x29` | LoadConfig | 12 -> 8 | u32 slot; makes it active |
| `0x32` | ReadConfigInfo | 12 -> 0x3c | Name `[8:56]` (empty = no config), game u16 `@56`, platform u8 `@59` |
| `0x33` | ReadConfigCount | 8 -> 12 | u32 `@8` |
| `0xff` | EndSession | 8 -> 8 | |

Monitor packets use `0xc8`-`0xcc`. They are not used here.

## Sequences

- **Session:** send 3 Pings, then BeginSession; stop unless the accept byte is 1. Finish with EndSession.
- **Storage:** at most 24 slots, kept compact. Slots `0..count-1` exist.
- **Activate:** LoadConfig(slot).
- **Read a slot:** LoadConfig(slot), then read blocks 0-5, giving the 2720-byte config.
- **Add (Manager `NewConfig`):**
  1. BeginActiveWrite, then LoadConfig(count).
  2. Write the Hip translator: BeginActiveWrite, 69 database blocks, EndActiveWrite, ReadActiveDatabaseInfo. Repeat for ADS.
  3. Set `mappingAimStickInnerDeadzone` (u16 `@0x864`) = min(info `@0x60`, info `@0x62`). Info starts at reply byte 8. This is not the game's own deadzone setting.
  4. Write the config: BeginActiveWrite, 31 blocks, EndActiveWrite.
  5. EndActiveWrite, then SaveActives `00 01 01`.
  Nothing persists before SaveActives. After a failed add, LoadConfig the previous slot.
- **Delete or reorder (Manager `SaveConfigOrder`):** send the kept slot indices in their new order. Manager's list removal is local. This command is its only persistence path. Observed: keeping `[2]` of 3 left count 1 and active index 0, with the active config unchanged.

Native addresses: `TransferCommand` `0xe7174c`, `StartSession` `0xe74498`, `LoadConfig` `0xe749f8`, `NewConfig` `0xe74efc`, `SaveConfigOrder` `0xe75af8`, `ProtocolSaveConfigOrder` `0xe72924`, `WriteActiveDatabase` `0xe7412c`.

## Config and backups

- The device config equals the XMC clipboard raw minus its 14-byte prefix. `add` fills `0x864`-`0x865` from translator data. `compare` skips these two bytes; use `--fields` on both files for an exact comparison of this setting.
- Prefix: `00 00 00 06`, UTF-16BE `XMC`, big-endian version. The version matched the firmware date (`20260930`) on firmware 7.00.20260930.
- Name: bytes `0x00`-`0x2f`. Game UID: u16 `@0x30`. Platform: u8 `@0x33`.
- Names need not be unique. Identify slots by index and content.

## Game repository

- `https://cloud.xim.tech/Manager/VersionXR` provides the repository URL on line 1 and its MD5 on line 2. Use the official HTTPS source and check download integrity before use. No user export is needed to download this file.
- Format: `XIMR` magic, u32 entry count `@0xc`, sorted `(u32 key, u32 offset)` table `@0x10`. Blob base: `0x10 + 8 * count`.
- Key: `type | (platform & 0x3f) << 10 | gameUID << 16`. Hip translator type `0x8c`, ADS type `0x8d`.
- Translator data starts at blob + `0x30`, 5456 bytes.

## Troubleshooting

- All systems: close Manager on other devices, wake the intended XIM, verify Bluetooth and rescan. On intermittent drops, reduce nearby 2.4 GHz interference before retrying a read.
- macOS: check Bluetooth permission for the app launching Python. If it aborts, use an authorized Terminal session. CoreBluetooth reason 708 indicated a supervision timeout in one setup.
- Windows: check the Bluetooth adapter, Bluetooth permissions and the active Python environment.
- Linux: check the BlueZ service, adapter power and access to the system D-Bus. Do not assume root access is needed.
