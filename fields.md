# XIM MATRIX field reference

Use `python3 xim.py EXPORT --fields` for JSON. Add `--repo REPO.ximmr` for local game metadata on XMC. No copy block is written. Do not pass JSON to Manager or the BLE client.

## Scope and evidence

This map covers the 2,720-byte Config in Manager 7.00.20260714 and the observed 20260930 exports. It does not cover old TV1-TV5 layouts, device globals or firmware runtime state. Source: ARM64 Manager library, SHA-256 `d3595b182b54fed46ccfac41325930478e2bf21aad2ab99e9ba7db42fe43454c`. This is not a published file specification.

Clipboard: Base64 wraps a big-endian u32 inflated length and zlib stream. The inflated header is a big-endian byte count, UTF-16BE tag, then big-endian u32 version. XMC is 2,734 bytes including its 14-byte prefix. XMMB uses a 16-byte prefix. Use `xim.parse(text)` for all supported records and `xim.inspect_fields(text, repo=None)` for interpreted fields. Legacy `xim.decode` and `xim.read` still reject variants outside their original simple subset. `xim.encode` checks structural round-trip, not full Manager acceptance.

| Native source | What it establishes |
|---|---|
| `ActiveConfig::copyFrom/copyTo`, `ActiveAiming::copyFrom/copyTo`, `ActiveBinding::copyFrom/copyTo` | Offsets, widths, signs, packed bits, six copied curves |
| Qt property tables at ELF `bc266c`, `bc9350`, `bca584` | 196 stored Config properties, 34 per aim, 11 per binding |
| `Inputs` initializer `d50ee4`, `conditionLabel` `d5044c`, `thresholdLabel` `d4ff70` | 170 input IDs, conditions and thresholds |
| `Actions` initializer `d20014`, enum `bc089c`, `find` `d1aaf8`, `label` `d1b474`, `overlayVisible` `d1b0c0` | 164 ranges including None, units, digital modes, group variants |
| `VerifyConfig`, `VerifyCurve`, `VerifyBinding`, `MappingSettings::WriteBinding` | Structural constraints. The reader is not a substitute for import validation. |
| Manager QML: Identity, Aim, Spinner, Activation, Edit, Connection, Mappings, Picker, Input, RumbleTrigger, Calibration, Deadzoner | Labels, display scales and when settings apply |

Only actual fields get offsets. Of 219 Config properties, `aimingList` and `mappingBindingList` are represented separately and `mappingBindingCount` is computed. The other 20 are 18 icon URLs, `platformSpecialAvailable` and `modified`. Binding `warn` is also UI state. No invented offsets for these.

## Storage

All offsets below are hex, from the first byte of Config. Add `0x0e` for the inflated XMC. All numbers here are little-endian. `u8/u16` are unsigned, `i16/i32` signed. Strings are UTF-8 terminated by NUL within their allocation. JSON `value` is stored data; `display` is the scaled value. Units refer to `display` when present. Packed fields give a byte offset and mask. `rawHex` retains string slack and unclassified data.

| Offset | Stored value |
|---|---|
| `000` | Name, 48 bytes |
| `030/032/033` | Game UID u16, beacon u8 (RGB hex), platform u8 |
| `034/035` | Game settings type (Standard, Custom, Manual), sights enabled |
| `036/038/03a/03c` | Sensitivity H/V, zoom H/V, u16 each |
| `03e..04d/04e` | Eight sight values, then view, u16 each |
| `050/051/052` | Motion engagement mode, ease-in u8, auto-hold u16 (ms) |
| `054/055/056/058` | ADS inheritance, smooth transition, activation and deactivation delays u16 (ms) |
| `05a..05c/05e` | Mouse, motion and stick source flags; mouse DPI u16 times 100 |
| `060/061` | Notify aim change and maximum turn speed exceeded |
| `062/1ac` | Hip and ADS aim structures, each `14a` bytes |
| `2f8/2fc` | Hip X/Y calibration i32, fixed-point /1000 |
| `300..31f/320..33f` | Eight ADS X then eight ADS Y calibrations i32, /1000 |
| `340/342/343..34a` | Velocity boundary u16 degrees/s, mode u8, eight sight scales in percent |
| `350/351` | Load hotkey input ID, rumble mode |
| `352..851` | 1,280-byte binding area |
| `852/854` | ADS and Fire role words u16. Trigger role IDs are canonical, not physical pressure. |
| `856..858/859` | Three modifier input IDs, modifier mode |
| `85a/85b/85c` | Wait variance %, aim magnitude variance /10 %, aim angle variance /10 degrees |
| `85d..861` | SAB inertia, micro, limit, movement, triggers in % |
| `862/870` | Aim and movement stick blocks. Relative `+0` axial deadzone u8 /10 degrees; `+2/+4/+6` inner/outer/base u16; `+8/+a` X/Y offsets i16; `+c` orientation i16 /10 degrees |
| `87e/87f` | Quick Pull mode, soft release % |
| `880..8e8` | Group names A-O, 7 bytes each |
| `8e9/8eb` | Exclusive mode and startup masks, 15 bits each, A first at bit 0 |
| `8ed..8f4` | Group ADS levels, low nibble first. 0-7 sight index, 8 no override. |
| `8f5` | Bit 0 suppresses SAB warnings |
| `8f6..a30/a31..a38` | Category names A-O, 21 bytes each; color indexes, low nibble first |
| `a41..a42` | Auto-bind bits 0-8: mouse sensor, wheel, mouse buttons, keyboard, right/left stick, right/left trigger, pad buttons |
| `a4a..a4d` | Connection request, rate request, stick upscale, universal flag |

Platform IDs 0-6: Xbox One, PS4, Xbox 360, PS3, Xbox Series, PS5, PC XInput. `velocityBoundaryMode` depends on the **output** target, not the input mouse: 1 is Uniform for controller output and Limit for mouse output. The decoder gives both readings. Console rates and connection methods are requests, not telemetry.

### Aim offsets relative to Hip or ADS

| Mouse | Motion | Interpretation |
|---|---|---|
| `00` | `70` | Sensitivity u16. Mouse /10 cm per 360 degrees, motion /100 multiplier |
| `02` | `72` | Y scale u16 % |
| `04/06/08` | `74/76/78` | Standard smoothing precision, response, easing u16 /10 % |
| - | `7a` | Custom stability u16 /10 % |
| `0a..0c` | `7c..7e` | Classic smooth, decay /10, synch u8 |
| `0d/0e/0f` | `7f/80/81` | Custom mode, preset, inversion (off, Y, X, YX) |
| - | `82/83` | Tilt aim, gravity alignment |
| `10` | `84` | Curve, 86 bytes |
| `66/67` | `da/db` | Magnitude and angle quantization, both % |

Stick: `e4/e6` X/Y sensitivity u16 /10 %, `e8` native/custom, `e9` right/left, `ea` inversion, `ec` curve. Every curve has 21 pairs of u16 coordinates: start, then up to ten control/end pairs. Scale 0..10000. JSON `null` means `ffff` for that coordinate, not zero. Retain the two bytes at relative curve offset `54` as `trailerHex`.

**ADS:** `Activation.qml` passes the selected index unchanged. `Aim.qml` hides all ADS aim controls for 0, shows only sensitivity for 1, and shows all for 2. `Edit.qml` calls `propagateInhertiableAimingSettings` on a **mode change**. It copies no inputs at 0, Hip sensitivities at 1, and sensitivities plus other Hip settings and curves at 2. That copy initializes editable values; it does not establish continuous inheritance. Read stored Hip and ADS independently. Firmware behavior requires a device test.

### Binding fields

An XMMB has a 16-byte clipboard header then a one-byte length. Its row offset is relative to the row itself. XMC row offsets are relative to Config. Input 0 ends the list. Record size is `max(8, 6 + 2*count)`, at most 50 action words. A zero-count record is not a one-word action. Preserve every byte after the terminator. Nonzero tails forbid resizing, not same-length edits.

Byte 0: input. Bytes 1-3: little-endian flags. Bits 0-2 condition, 3 toggle, 4-5 activation, 6-7 modifier, 8-11 group, 12-15 category, 16 finish, 17 variance, 18-23 action count. Bytes 4-5: u16 threshold. Action words start at byte 6. Conditions 0-7: held, unheld, press, release, double, tap, hold, analog/private. Activation 0-3: active, Hip only, ADS only, inactive. Modifiers 0-2 select the modifier table; 3 means none. Group and category 15 mean none. `finish` means uninterruptible, `variance` enables behavior simulation for the sequence.

- Input 2: threshold is the 16-bit rumble fingerprint, zero if not learned. Input 34: movement preset, default WASD. Inputs 164-167: percentage. Inputs 168/169: direction index times 45 degrees. Inputs 197/198: roll/pitch degrees.
- `xim_fields.INPUTS` and `action_ranges()` are the lookup tables. **Do not use enum ordinals as action words.** `action()` keeps the word, token and parameter. A standalone XMMB has no platform, so it gets generic button names.
- Decimal action ranges: right/left stick magnitude `3000..4000` / `4361..5361` in tenths of a percent; angle `4001..4360` / `5362..5721` in degrees. Subtract the range minimum first. Trigger pressure `5722..5822` / `5823..5923` spans 0-100%. `toRoleAction` normalizes these to 5723/5824.
- Digital button triples use Release, Press, Tap. Keyboard outputs have gaps. Smart Actions include aim velocity, aim sensitivity, turn assist, motion control, groups, config switching and waits. `LCD` stores a zero-based slot; Manager displays slot + 1. `ffff` is Wait Forever **only in an action word**.

### Game metadata and limits

`--repo` reads the XIMR index once. `Database::GameName` uses `(gameUID << 16) | 0x73`. `GameVelocityCalibrations` uses `(gameUID << 16) | ((platform & 63) << 10) | 0x82`. The six 20-byte ranges are H/V sensitivity, H/V zoom, shared sight and view. Each has five i32 values: min, max, step, radix, default. Display = stored / `10**radix`. Sight names start at `144`, stride `66`. When absent, leave raw values alone. The export cannot reveal the game's live response curve or deadzones.

Selected `VerifyConfig` limits, **stored units**: mouse/motion sensitivity 50000, Y scale 500, standard smoothing/stability 1000, classic smooth/decay/synch 50/200/50, stick sensitivity 1000, quantization and SAB 100. DPI 1-5000 for a named config. ADS delays 5000, motion hold 30000, ease-in 250, velocity boundary 15000, sight scales 250, wait variance 100, aim variances 250. Do not extrapolate validation to neighboring fields.

**Unknown storage:** 157 whole bytes plus 24 spare bits outside mapped fields, and two trailer bytes per curve. Whole-byte gaps: `05d`, `0ca..0d1`, `13e..145`, `14d`, `1a4..1ab`, `214..21b`, `288..28f`, `297`, `2ee..2f7`, `34b..34f`, `863`, `871`, `a39..a40`, `a43..a49`, `a4e..a9f`. The reader reports exact masks for spare bits. Do not call them padding or clear them. Unlabeled enum values, including connection 6/7 and smoothing custom mode 0, stay numeric.

Native ELF references: `Actions::encodeWait` `0xd1e65c`, `ActiveAiming::copyFrom` `0xd3f7e4`, `ActiveAiming::copyTo` `0xd41e44`, `ActiveConfig::propagateInhertiableAimingSettings` `0xd4219c`, `EvaluateCurve` `0xd76e04`, `VerifyCurve` `0xd77294`, `MappingSettings::WriteBinding` `0xd77104`, `VerifyBinding` `0xd7733c`, `VerifyConfig` `0xd751f0`, `Serialize::Migrate::DecodeConfig` `0xd66e10`. Decompilation had analysis warnings. When updating for a new Manager, repeat the Qt property comparison, check input and action database boundaries, then compare real exports byte for byte before expanding write support.
