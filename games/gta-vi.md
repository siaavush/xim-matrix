# Grand Theft Auto VI - PS5

[AMG GTA VI KBM SAB25](gta-vi-ps5-kbm-sab25.txt) is a full keyboard and mouse profile with 32 bindings and SAB Aiming Limit 25. To try it, copy all three lines into a duplicate config in XIM MATRIX Manager.

Only for game UID 4548, platform 5. The inspected XIMR contained `GTAVI-Hip-P5.1` and `GTAVI-ADS-P5.1`, but no custom calibration record. That does not establish the game's required response curve or deadzones.

## Optional actions

See [named presets](../presets/gta-vi.json). These are examples from one keyboard/mouse setup, not game defaults.

- `SLIMJIM`: hold for Aim Turn Assist 20%. This is not sensitivity. Originally V.
- `HOTWIRE`: on press, left stick 100% at 90 degrees, right stick 100% at 270 degrees, wait two seconds. Originally Z. One export spells the category `Hor-Wiring`.
- `1=PRESS:RIGHT,WAIT:500,TAP:R1,RELEASE:RIGHT`: 500 ms worked consistently in one setup, 100 ms was too short. A later export used 415 ms. Preserve the actual timing unless asked to change it.

Past mappings included backtick for Share, Caps Lock for R3, middle click for L1, side buttons for Circle and L3+R3, Tab for PS and Escape for Options. Do not assume a new export has those mappings.

## Example tuning, not defaults

One 18,000 DPI setup used Hip 2.0 cm/360 and ADS 5.0 cm/360, ADS inheritance 2 (Inherit nothing). Hip used `[[0,0],[2500,2200],[5000,4600],[7500,9500],[10000,10000]]`. ADS stayed linear. Another variant changed only the name and SAB Aiming Limit from 50 to 25. Do not apply this tuning to another profile without a request.

The profile's steady red beacon was its identity color. Rapid red flashes during fast turns can indicate the turn limit. Check the current beacon, alert flags and game settings before diagnosing. The example used Linear with left/right in-game deadzones 4/0; official recommendations were not verified.
