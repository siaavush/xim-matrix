# Doom: The Dark Ages - PS5

Game UID 4503, platform 5. The XIMR of 2026-12-22 has Hip and ADS translators for it. Bindings: [doom-the-dark-ages.binds](doom-the-dark-ages.binds). Default in-game controls assumed. Not tested on a device.

| Input | Button | On foot | Dragon / Atlan |
|---|---|---|---|
| Left click | R2 | Fire | Autocannon / punch |
| Right click | L2 | Shield block, parry. Add left click to bash | Assault mode / sources disagree |
| Middle click, E | L1 | Shield throw (hold to target) | Descend |
| Q | R1 | Tap: quick switch. Hold: weapon wheel | Ascend / finisher (one source) |
| R, Caps Lock, Mouse Forward | R3 | Melee | Use ability |
| F, Mouse Back | Circle | Use | Dodge |
| C | Square | Swap weapon within class | |
| V | Triangle | BFC | |
| Space | Cross | Jump | Atlan dash (one source) |
| Left Shift | L3 | Sprint | Boost |
| Left Ctrl, backtick | Touchpad, Share | Dossier (sources disagree which) | |
| Arrows | D-pad | Down: objective ping. Left: zoom | |
| Tab, Escape | PS, Options | System, pause | |

Atlan dash is L2 or Cross and the finisher is R1 or L2, depending on the source. Check Inputs > Atlan.

## Settings

- In game, [required by XIM](https://community.xim.tech/pub/xim-game-settings): Horizontal Sensitivity 100, Vertical Sensitivity 100, Look Acceleration 0.
- **L2 is the shield, not a scope.** In Manager set ADS to inherit all Hip settings. Otherwise aim speed changes on every block.
- Sprint is a toggle by default. Auto-Sprint and Weapon Wheel Open Delay are in the game's settings.

Sources: [Magic Game World](https://www.magicgameworld.com/?p=110071), [ShortcutPosters](https://shortcutposters.com/games/doom-the-dark-ages/), [accessibility guide](https://news.blizzard.com/en-us/article/24205456/doom-the-dark-ages-accessibility-guide).

## Apply

Export a new PS5 config for this game from Manager, then from the repository folder:

```sh
sed 's/^/--bind=/' games/doom-the-dark-ages.binds | xargs python3 xim.py "$EXPORT" --set aimerMouseDPI=18000 --set Hip.mouseSensitivity=2 --set ADS.mouseSensitivity=2 --set mappingSimulateAnalogSAL=25 -o "$OUTPUT"
```

The aim values are the GTA VI profile's Hip speed, chosen by the user.

Inputs not listed in the binds file keep what the export had. Check for Aim and WASD rows in the summary.
