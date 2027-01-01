# The Last of Us Part I - PS5

**No XIM translator.** The XIMR of 2026-12-22 has The Last Of Us (4205, PS3/PS4) and Part II (4391, PS4), but no Part I. Candidates with PS5 translators are Uncharted 4 (4273) and Generic (61440). XIM says an unlisted game may work with another game's translator. Neither candidate has been tested here.

Bindings: [the-last-of-us-part-1.binds](the-last-of-us-part-1.binds). Default in-game controls assumed. Not tested on a device.

| Input | Button | Action |
|---|---|---|
| Right click | L2 | Aim |
| Left click | R2 | Aiming: fire. Not aiming: **reload**, quick throw, use (hold) |
| E, Q | R1 | Tap: swap weapon. Hold: Listen Mode |
| R | R2, Hip only | Reload. Does nothing while L2 is held |
| Middle click | Square | Melee. Aiming: swap shoulder |
| F | Triangle | Interact, grab |
| C, Mouse Back | Circle | Crouch |
| Space | Cross | Jump, climb. Aiming: scope. Hold: craft |
| Left Shift | L1 | Sprint (hold) |
| Caps Lock | R3 | Flashlight |
| Mouse Forward | L3 | Look at, hints |
| Left Ctrl | Touchpad | Backpack |
| 1 / 2 / 3 / 4 | D-pad Left / Right / Up / Down | Weapon cross. Slot contents not confirmed |
| Arrows | D-pad | Same |
| Backtick, Tab, Escape | Share, PS, Options | Capture, system, pause |

- R uses [a Hip only binding](the-last-of-us-part-1-reload.txt) so it cannot fire while aiming. Keep the in-game Aiming Mode on Hold. R2 also does quick throw and use.
- Shaking a dim flashlight needs controller motion. Commands can be remapped in the game's controls menu.
- Aiming, sprint, Listen Mode, crafting and backpack weapon swap can each be set to hold or toggle in game.

Sources: [PlayStation Blog](https://blog.playstation.com/2022/08/26/the-last-of-us-part-i-full-list-of-accessibility-features/), [WhatIfGaming](https://whatifgaming.com/the-last-of-us-part-1-all-controls/), [ShortcutPosters](https://shortcutposters.com/games/the-last-of-us-part-1/). [ludo.guide](https://www.ludo.guide/guide/the-last-of-us-part-i/getting-started/controls-basic-movement) gives a different layout that contradicts PlayStation's own page.

## Apply

In Manager create a PS5 config with the chosen stand-in game and export it. From the repository folder:

```sh
sed 's/^/--bind=/' games/the-last-of-us-part-1.binds | xargs python3 xim.py "$EXPORT" --set aimerMouseDPI=18000 --set Hip.mouseSensitivity=2 --set ADS.mouseSensitivity=5 --set mappingSimulateAnalogSAL=25 -o "$OUTPUT"
```

The aim values are the GTA VI profile's, chosen by the user. Set ADS to inherit nothing in Manager before exporting.

Start with maximum in-game aim sensitivity, XIM's general rule, and everything else at default. Inputs not listed in the binds file keep what the export had. Check for Aim and WASD rows in the summary.
