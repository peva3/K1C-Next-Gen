# Cura profiles (Cura 5.x, layout of 5.14.1)

| File | Purpose |
|---|---|
| `definitions/creality_k1c_k1cng.def.json` | Printer definition **Creality K1C (K1C-NG)**, inherits `creality_base` (shipped with Cura), 220 x 220 x 250 mm, gantry 45 mm, K1C limits, proven start G-code (`M140 S0`, `M104 S0`, `START_PRINT ...`, `SET_PRESSURE_ADVANCE ADVANCE=0.04`) and `END_PRINT` |
| `extruders/creality_k1c_k1cng_extruder_0.def.json` | Extruder 1: 0.4 mm nozzle, 1.75 mm filament |
| `variants/creality_k1c_k1cng_0.4.inst.cfg` | 0.4 mm nozzle variant container (matches the `0.4mm Nozzle` variants of Cura's `creality_base` qualities) |
| `profiles/K1C-NG PLA 0.20 Standard.curaprofile` | **Field-tested baseline, effective settings** (skirt, supports off): 225 C, 0.97 flow / 105 % first layer, 150 mm/s, 8000/3000/2000/1000 acceleration, 0.8 mm @ 40 mm/s retraction, 0.4 mm Z-hop, 50 % grid, 2 walls, 4 top/bottom layers, 100 % fan from layer 2, bed 45/55 C |
| `profiles/K1C-NG PLA 0.20 Standard (Tree Support).curaprofile` | The same tuned profile with the values saved in its quality profile: 5 mm brim and tree supports enabled (0.42 mm support lines, 80 % support flow, overhang threshold from Cura's `creality_base` formula, about 46 deg) |
| `profiles/K1C-NG PLA 0.16 Fine.curaprofile` | 0.16 mm layers (0.20 first layer), 0.40/0.42 mm lines, 5/5 shells, 220 C |
| `profiles/K1C-NG PLA 0.28 Draft.curaprofile` | 0.28 mm layers (0.24 first layer), 0.45/0.48 mm lines, 4/3 shells, 230 C, speeds held inside 14 mm3/s |
| `profiles/K1C-NG PETG 0.20 Standard.curaprofile` | 235/240 C, bed 75 C, 0.95 flow, 100 mm/s, fan 30-60 % from layer 4 |
| `profiles/K1C-NG ABS 0.20 Standard.curaprofile` | 250 C, bed 95/100 C, 0.95 flow, 110 mm/s, fan 10-30 % from layer 4, 5 mm brim |
| `profiles/K1C-NG ASA 0.20 Standard.curaprofile` | 250/255 C, bed 95/100 C, 0.95 flow, 100 mm/s, fan 10-30 % from layer 4, 5 mm brim |
| `profiles/K1C-NG TPU 0.20 Standard.curaprofile` | 225 C, bed 45 C, 45 mm/s, fan 40-60 %, 0.5 mm @ 25 mm/s retraction |

## Install

### Automatic (user configuration directory only)

From the repository root (or from `/usr/share/k1c-ng/slicer-profiles` on the printer):

```sh
python3 tools/install_cura_profiles.py                 # newest detected Cura version
python3 tools/install_cura_profiles.py --list          # show what was detected
python3 tools/install_cura_profiles.py --all           # every installed Cura version
python3 tools/install_cura_profiles.py --cura-config-dir "/path/to/cura/5.14"
python3 tools/install_cura_profiles.py --no-profiles   # printer definition only
python3 tools/install_cura_profiles.py --uninstall     # remove what it installed
```

It copies the three definition files and extracts each `.curaprofile` into two
`quality_changes/*.inst.cfg` containers in the Cura user configuration folder
(`%APPDATA%\cura\5.14` on Windows, `~/Library/Application Support/Cura/5.14` on macOS,
`~/.local/share/cura/5.14` on Linux, plus Flatpak/Snap locations). Cura's installation folder is
never written to.

### Manual

1. Copy `definitions/creality_k1c_k1cng.def.json` into `<cura config>/definitions/`,
   `extruders/creality_k1c_k1cng_extruder_0.def.json` into `<cura config>/extruders/` and
   `variants/creality_k1c_k1cng_0.4.inst.cfg` into `<cura config>/variants/`.
2. Alternatively import the `.curaprofile` files in Cura: **Preferences > Configure Cura >
   Profiles > Import** (or drag them onto the Cura window). They import as custom profiles for the
   active printer and can be exported again normally.
3. Restart Cura, add a non-networked printer **Creality3D > Creality K1C (K1C-NG)**, nozzle
   **0.4mm Nozzle**, material **Generic PLA** (or PETG/ABS/TPU; ASA can be added as a generic
   material), and select the profile (for example **K1C-NG PLA 0.20 Standard**) under Quality.

## Notes

- The start G-code is the proven one: Cura's own preheat lines are cancelled with `M140 S0` /
  `M104 S0`, then `START_PRINT EXTRUDER_TEMP={material_print_temperature_layer_0}
  BED_TEMP={material_bed_temperature_layer_0}` heats, homes, wipes, probes and purges, then
  `SET_PRESSURE_ADVANCE ADVANCE=0.04`. `END_PRINT` ends the print. Keep pressure advance 0.04
  unless you have calibrated your own value.
- `material_print_temperature_layer_0` and `material_bed_temperature_layer_0` are what START_PRINT
  receives; the other print temperatures are used by Cura for its own temperature commands.
- Jerk control is off: Klipper's `square_corner_velocity: 5.0` from the printer configuration
  applies. Acceleration control is on with the proven values.
- The profiles are validated against Cura 5.14.1 (`setting_version = 27`). Other Cura 5.x versions
  read the definition and upgrade the profile containers; older versions may not know every
  setting key and will ignore unknown ones.
