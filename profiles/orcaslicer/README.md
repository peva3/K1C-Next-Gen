# OrcaSlicer profiles

Importable **user presets** for OrcaSlicer 2.3 or newer (schema checked against the OrcaSlicer
v2.3.1 and current `main` sources). They inherit from presets that ship with OrcaSlicer:

- machine **K1C-NG 0.4 nozzle** inherits `Creality K1C 0.4 nozzle`
- processes inherit `0.20mm Standard @Creality K1C`, `0.16mm Optimal @Creality K1C`,
  `0.24mm Draft @Creality K1C`
- filaments inherit `Generic PLA/PETG/ABS/ASA/TPU @System` from the Orca filament library

| File | Contents |
|---|---|
| `K1C-NG-OrcaSlicer.zip` | All nine presets in one archive for **File > Import > Import Configs** |
| `machine/K1C-NG 0.4 nozzle.json` | Klipper flavor, 220 x 220 x 250 mm, hardened-steel 0.4 mm nozzle, K1C limits, `START_PRINT EXTRUDER_TEMP=[nozzle_temperature_initial_layer] BED_TEMP=[bed_temperature_initial_layer_single]`, `END_PRINT`, PAUSE for pauses and filament changes (no `M600`), optional timelapse line |
| `process/K1C-NG 0.20mm Standard @K1C-NG.json` | 0.20 mm layers, the field-tested Cura PLA speeds/accelerations/flows mapped to Orca keys (150 mm/s, 8000/3000/2000/1000, 50 % grid, 2 walls, 4/4 shells, 500 mm/s travel, SCV 5) |
| `process/K1C-NG 0.16mm Fine @K1C-NG.json` | 0.16 mm layers, 0.40/0.42 mm lines, 5/5 shells, same speeds/accelerations |
| `process/K1C-NG 0.28mm Draft @K1C-NG.json` | 0.28 mm layers (0.24 first layer), 0.45/0.48 mm lines, 4/3 shells, speeds limited for 14 mm3/s |
| `filament/K1C-NG PLA @K1C-NG.json` | 225 C, bed 45/55 C, 0.97 flow, 14 mm3/s, fan 100 % from layer 2, retraction 0.8 mm @ 40 mm/s, Z-hop 0.4, PA 0.04 |
| `filament/K1C-NG PETG @K1C-NG.json` | 235/240 C, bed 75 C, 0.95 flow, 10 mm3/s, fan 30-60 % after layer 2, PA 0.04 |
| `filament/K1C-NG ABS @K1C-NG.json` | 250 C, bed 95/100 C, 0.95 flow, 11 mm3/s, fan 10-30 % after layer 3, PA 0.04, exhaust (M106 P3) 30 % / 60 % |
| `filament/K1C-NG ASA @K1C-NG.json` | 250/255 C, bed 95/100 C, 0.95 flow, 10 mm3/s, fan 10-30 % after layer 3, PA 0.04, exhaust (M106 P3) 30 % / 60 % |
| `filament/K1C-NG TPU @K1C-NG.json` | 225 C, bed 45 C, 1.00 flow, 4.5 mm3/s, fan 40-60 % from layer 2, retraction 0.5 mm @ 25 mm/s, PA 0.02 |

## Import

1. Start OrcaSlicer 2.3 or newer (it needs the Creality K1C system presets and the
   `OrcaFilamentLibrary`, both of which ship with it).
2. **File > Import > Import Configs...** and choose `K1C-NG-OrcaSlicer.zip`, or select the JSON
   files under `machine/`, `process/` and `filament/` (the zip is simply those nine files with flat
   names). You should see nine configs imported.
3. Pick the printer **K1C-NG 0.4 nozzle**, the process **K1C-NG 0.20mm Standard @K1C-NG** and the
   filament **K1C-NG PLA @K1C-NG** (or PETG/ABS/ASA/TPU).

If the zip is not accepted by an older build, import the JSON files one by one or copy them into
Orca's user folder (`<Orca config>/user/default/machine/`, `.../process/`, `.../filament/`) and
restart Orca.

The presets are user presets (`"from": "User"`, `"*_settings_id"` equal to the name) with an
explicit `compatible_printers` list naming `K1C-NG 0.4 nozzle`.

## Notes

- Klipper flavor: Orca emits no heating commands of its own; `START_PRINT` heats, waits, homes,
  wipes, probes the mesh (adaptive when object definitions are known) and purges. Pressure advance
  is set with `SET_PRESSURE_ADVANCE` from the filament profile (0.04, or 0.02 for TPU).
- K1C fan mapping on K1C-NG: `M106 P0` part fan (`fan0`), `M106 P2` side auxiliary fan (`fan2`),
  `M106 P3` exhaust (`fan1`, rear chamber fan). The profiles keep the auxiliary fan off. ABS/ASA
  enable Orca's air filtration, which drives `M106 P3` at 30 % while printing and 60 % after the
  print; `END_PRINT` switches `fan1` off.
- There is no `M600` macro. A filament change in Orca runs the machine's change-filament G-code,
  which here is `PAUSE`; swap the spool by hand, purge and resume.
- The layer-change G-code carries a commented `;TIMELAPSE_TAKE_FRAME` for moonraker-timelapse
  (remove the `;` to take one frame per layer, see `docs/CAMERA.md`).
- Orca's `SET_VELOCITY_LIMIT ... SQUARE_CORNER_VELOCITY=5` matches Klipper's configured
  `square_corner_velocity: 5.0`; acceleration control uses the proven 8000/3000/2000/1000 values.
