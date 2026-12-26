# K1C-NG slicer profiles

Ready-to-import profiles for the **Creality K1C running K1C-NG** (Kalico/zklippy):

- 220 x 220 x 250 mm build volume, 0.4 mm Unicorn nozzle, direct-drive extruder, 1.75 mm filament
- Klipper via Kalico/zklippy, Moonraker on port 7125
- stock Creality `START_PRINT EXTRUDER_TEMP=... BED_TEMP=...` and `END_PRINT` macros
- no active chamber heater, no `M600` macro (see [docs/SLICER-PROFILES.md](../docs/SLICER-PROFILES.md))
- Klipper limits used everywhere: 600 mm/s, 20000 mm/s^2, Z 10 mm/s / 300 mm/s^2, square corner
  velocity 5 mm/s; rated nozzle 300 C, rated bed 100 C

The **PLA 0.20 mm baseline is a field-tested Cura 5.14 profile** that has been in use on a stock
K1C (and on a K1 SE) for several days: 225 C, 0.97 flow (105 % on the first layer), 150 mm/s
print/walls/infill, 100 mm/s top/bottom, 500 mm/s travel, 8000/3000/2000/1000 mm/s^2
print/walls/top/first-layer acceleration, 0.8 mm retraction at 40 mm/s with 0.4 mm Z-hop, 50 % grid
infill, 2 walls, 4 top/bottom layers, 100 % part fan from layer 2, bed 45/55 C, skirt, supports
off, pressure advance 0.04. The Cura PLA 0.20 profile carries those values unchanged; the
OrcaSlicer and PrusaSlicer PLA profiles map them to their own keys, and PETG, ABS, ASA, TPU and
the 0.16/0.28 mm PLA layers are derived from the same baseline within the K1C hardware limits.

## Layout

| Path | Contents |
|---|---|
| `cura/` | Cura printer definition, extruder definition, 0.4 mm variant container and `.curaprofile` files (PLA 0.20 Standard = proven baseline, PLA 0.20 Tree Support, PLA 0.16 Fine, PLA 0.28 Draft, PETG/ABS/ASA/TPU 0.20 Standard) |
| `orcaslicer/` | OrcaSlicer user presets: `machine/`, `process/`, `filament/` JSON files and `K1C-NG-OrcaSlicer.zip` for File > Import > Import Configs |
| `prusaslicer/` | `K1C-NG-PrusaSlicer-config-bundle.ini` (6 filament, 3 print, 1 printer preset) for File > Import > Import Config Bundle |
| `tools/validate_profiles.py` | Stdlib-only validation of every file, geometry/limits, placeholder expansion, baseline preservation and private-data scan |
| `tools/install_cura_profiles.py` | Cross-platform installer for Cura's user configuration directory |

On a K1C-NG printer the same tree is installed read-only at
`/usr/share/k1c-ng/slicer-profiles/` (package `k1c-ng-slicer-profiles`).

## Quick start

- **Cura 5.x**: `python3 tools/install_cura_profiles.py` (or `--cura-config-dir <dir>`), restart Cura,
  add the printer **Creality K1C (K1C-NG)**, pick a `K1C-NG ...` profile. The
  `cura/profiles/*.curaprofile` files can also be imported by hand. Details: `cura/README.md`.
- **OrcaSlicer 2.3 or newer**: File > Import > Import Configs, select
  `orcaslicer/K1C-NG-OrcaSlicer.zip` (or the individual JSON files), then choose the printer
  **K1C-NG 0.4 nozzle**. Details: `orcaslicer/README.md`.
- **PrusaSlicer 2.6 or newer**: File > Import > Import Config Bundle, select
  `prusaslicer/K1C-NG-PrusaSlicer-config-bundle.ini`, then pick the printer **K1C-NG 0.4 nozzle**,
  print **K1C-NG 0.20mm Standard** and filament **K1C-NG PLA**. Details: `prusaslicer/README.md`.

Full documentation, material tables, G-code contract, MQTT/Home Assistant notes and caveats:
[docs/SLICER-PROFILES.md](../docs/SLICER-PROFILES.md).

## Validate

```sh
python3 tools/validate_profiles.py
python3 tools/validate_profiles.py --cura-resources "/path/to/Cura/share/cura/resources"   # optional key check
```

## Licence

MIT, like the rest of K1C-NG. The build plate geometry, machine limits and macro calling
convention follow Creality's K1C configuration and the community Cura K1C definition that was
already in use; the profiles are provided as a starting point and must be verified on your
printer (see the caveats in the documentation).
