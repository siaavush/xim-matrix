# XIM MATRIX

Inspect and edit XIM MATRIX Manager exports locally. Remap keys, build Smart Actions, or adjust aim settings without connecting a device. The editor writes a new Manager copy block and leaves the original file untouched.

Use the [skill instructions](SKILL.md) with a compatible agent, or run the Python commands below. Keep the whole directory together: the skill uses the scripts, references and presets alongside it.

## Quick start

File editing needs **Python 3.10+** and no third-party packages. Run these commands from the repository root.

1. In Manager, copy a full config for your game and platform. Save the complete three-line block as `profile.txt`.
2. Inspect the bindings. If `F` and `R` each appear once and neither is a movement key, swap them:

   ```sh
   python3 xim.py profile.txt
   python3 xim.py profile.txt --move F=R --move R=F -o swapped.txt
   python3 xim.py swapped.txt
   ```

3. Check the result. Copy all three lines from `swapped.txt` and paste them into a duplicate config in Manager.

`--move` keeps each binding's actions, timing and flags. Choose a new output filename for each edit. The editor refuses to overwrite an existing file.

## Choose the right export

| Format | Contains | Paste in Manager |
| --- | --- | --- |
| `XMC` | Full profile, including game, platform, aim settings and bindings | Config editor |
| `XMMB` | One binding, without game or platform information | Add Binding |

Start with a matching export, not a blank file. Game presets are optional and only appear for a matching game and platform. See the [preset index](presets/index.json).

## More examples

```sh
# Print settings and bindings as JSON without editing the profile.
python3 xim.py profile.txt --fields

# Hold both bumpers while F6 is held. This replaces an existing simple F6 binding.
python3 xim.py profile.txt --bind 'KeyF6=RightBumper+LeftBumper' -o bumpers.txt

# Change only the stored Hip mouse sensitivity, in cm per 360-degree turn.
python3 xim.py profile.txt --set Hip.mouseSensitivity=12.5 -o hip.txt
```

Use `--row` for repeated inputs or advanced conditions. Add `--repo repo.ximmr` to look up game names and calibration from a local XIMR file. See [editing examples](SKILL.md#edit-a-copy) and the [field reference](fields.md) for units and limits.

## Bluetooth (optional)

Install `bleak` in a Python environment and disconnect Manager before connecting. These commands list nearby devices and inspect one without changing profiles:

```sh
python3 -m pip install bleak
python3 xim_ble.py scan
python3 xim_ble.py --device "ID_FROM_SCAN" probe
```

Replace `ID_FROM_SCAN` with the exact identifier printed by `scan`. Back up profiles before making changes. **`keep` permanently deletes omitted slots.** Direct writes skip Manager's import validation. Read the [Bluetooth guide](ble.md) before writing to a device.

## Compatibility

The file editor supports export versions `20260714` and `20260930`. The Bluetooth client supports firmware `7.00.20260930`. Some fields are read-only, and not every offline edit can be uploaded directly. Use Manager to check an edited copy before playing.
