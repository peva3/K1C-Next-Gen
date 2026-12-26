# PrusaSlicer config bundle

`K1C-NG-PrusaSlicer-config-bundle.ini` holds one printer, three print and five filament presets
for PrusaSlicer 2.6 or newer (INI keys checked against PrusaSlicer 2.6's default FFF bundle and
the Creality K1 community bundle):

| Section | Preset |
|---|---|
| `[printer:K1C-NG 0.4 nozzle]` | Klipper flavor, bed 0x0..220x220, height 250, 0.4 mm nozzle, limits 600 mm/s / 20000 mm/s^2 / 300 mm/s^2, SCV 5, Klipper retraction 0.8 mm @ 40 mm/s, Z-hop 0.4, `autoemit_temperature_commands = 0`, start `START_PRINT EXTRUDER_TEMP=[first_layer_temperature] BED_TEMP=[first_layer_bed_temperature]`, end `END_PRINT`, pauses `PAUSE`, no `M600` |
| `[print:K1C-NG 0.16mm Fine]` | 0.16 mm layers (0.20 first layer), 0.40/0.42 mm widths, 5/5 solid layers, PLA baseline speeds and accelerations |
| `[print:K1C-NG 0.20mm Standard]` | 0.20 mm layers, 0.42/0.45 mm widths, 4/4 solid layers, 50 % grid, 150 mm/s print/perimeters/infill, 100 mm/s top, 500 mm/s travel, 8000/3000/2000/1000 accelerations, 2 skirt loops |
| `[print:K1C-NG 0.28mm Draft]` | 0.28 mm layers (0.24 first layer), 0.45/0.48 mm widths, 4/3 solid layers, speeds limited for 14 mm3/s |
| `[filament:K1C-NG PLA]` | 225 C, bed 45/55 C, 0.97 extrusion multiplier, 14 mm3/s, 100 % fan after layer 1 |
| `[filament:K1C-NG PETG]` | 235/240 C, bed 75/75 C, 0.95, 10 mm3/s, fan 30-60 % after layer 2 |
| `[filament:K1C-NG ABS]` | 250 C, bed 95/100 C, 0.95, 11 mm3/s, fan 10-30 % after layer 3, exhaust fan 30 % via `M106 P3 S77` |
| `[filament:K1C-NG ASA]` | 250/255 C, bed 95/100 C, 0.95, 10 mm3/s, fan 10-30 % after layer 3, exhaust fan 30 % via `M106 P3 S77` |
| `[filament:K1C-NG TPU]` | 225 C, bed 45/45 C, 1.00, 4.5 mm3/s, fan 40-60 % after layer 1, 0.5 mm @ 25 mm/s retraction |

## Import

1. **File > Import > Import Config Bundle...** and select `K1C-NG-PrusaSlicer-config-bundle.ini`.
2. Select the printer **K1C-NG 0.4 nozzle**, the print **K1C-NG 0.20mm Standard** and the filament
   **K1C-NG PLA** (the bundle's `[presets]` section already selects these).
3. If PrusaSlicer asks for a bed model or texture, leave them empty; the bed is the 220 x 220 mm
   rectangle from `bed_shape`.

## Notes

- Placeholders `[first_layer_temperature]` and `[first_layer_bed_temperature]` are expanded by
  PrusaSlicer before START_PRINT is called; `autoemit_temperature_commands = 0` keeps
  PrusaSlicer from adding its own heating commands.
- The ABS/ASA filaments start the exhaust fan with `M106 P3 S77` in `start_filament_gcode`. On
  K1C-NG `P3` is routed to the rear/chamber fan (`fan1`), and `END_PRINT` switches it off. On
  stock Creality firmware `P3` would drive the part fan, so remove that line if you use the
  filament on stock firmware.
- PrusaSlicer has no first-layer flow multiplier; the first-layer over-extrusion of the proven
  Cura profile (105 % flow, 110 % line width) is mapped to `first_layer_extrusion_width = 0.5`
  with the 0.97 extrusion multiplier, which gives the same first-layer volume per millimetre.
- No `M600` macro exists on K1C-NG: `color_change_gcode` and `pause_print_gcode` use `PAUSE`.
