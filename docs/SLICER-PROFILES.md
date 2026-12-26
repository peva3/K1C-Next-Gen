# Slicer profiles: Cura, OrcaSlicer and PrusaSlicer

K1C-NG ships ready-to-import slicer profiles for the Creality K1C in `profiles/` of the
repository, installed on the printer under `/usr/share/k1c-ng/slicer-profiles/` by the
`k1c-ng-slicer-profiles` package. This document describes what the profiles contain, how they
were built, how to install them and what to check before relying on them.

The **PLA 0.20 mm baseline is a field-tested Cura 5.14 profile**: the tuned Cura profile that had
been in daily use for several days on a stock K1C (and on a K1 SE) before this fork. The Cura
`K1C-NG PLA 0.20 Standard` profile carries those tuned values unchanged, the OrcaSlicer and
PrusaSlicer PLA profiles map the same values to their own settings, and PETG, ABS, ASA, TPU and
the 0.16/0.28 mm PLA layers are derived from that baseline inside the K1C limits.

All profile files are validated statically by `profiles/tools/validate_profiles.py`. The
OrcaSlicer and PrusaSlicer presets were checked against the schema and option names of OrcaSlicer
(2.3.1 and current sources) and PrusaSlicer (2.6+ keys); they have not been sliced in those two
applications, nor has any of this been printed on K1C-NG yet. Print a small test first.

## At a glance

| Slicer | Profiles |
|---|---|
| Cura 5.x (`profiles/cura/`) | definition **Creality K1C (K1C-NG)** + profiles: PLA 0.20 Standard (field-tested baseline, skirt, supports off), PLA 0.20 Standard (Tree Support), PLA 0.16 Fine, PLA 0.28 Draft, PETG 0.20 Standard, ABS 0.20 Standard, ASA 0.20 Standard, TPU 0.20 Standard |
| OrcaSlicer 2.3+ (`profiles/orcaslicer/`) | printer **K1C-NG 0.4 nozzle**, processes 0.16 mm Fine / 0.20 mm Standard / 0.28 mm Draft, filaments PLA / PETG / ABS / ASA / TPU; `K1C-NG-OrcaSlicer.zip` for import |
| PrusaSlicer 2.6+ (`profiles/prusaslicer/`) | printer **K1C-NG 0.4 nozzle**, prints 0.16 mm Fine / 0.20 mm Standard / 0.28 mm Draft, filaments PLA / PETG / ABS / ASA / TPU in one config bundle `.ini` |

| Material | Nozzle (other / first layer) | Bed (other / first layer) | Flow (other / first) | Max flow | Part fan | Retraction | PA |
|---|---|---|---|---|---|---|---|
| PLA (0.20 / 0.16 / 0.28) | 225 / 225 C (0.16: 220, 0.28: 230) | 45 / 55 C | 97 % / 105 % | 14 mm3/s | 100 %, from layer 2 | 0.8 mm @ 40 mm/s, Z-hop 0.4 | 0.04 |
| PETG | 235 / 240 C | 75 / 75 C | 95 % / 100 % | 10 mm3/s | 30-60 %, after layer 2 | 0.8 mm @ 40 mm/s, Z-hop 0.4 | 0.04 |
| ABS | 250 / 250 C | 95 / 100 C | 95 % / 100 % | 11 mm3/s | 10-30 %, after layer 3 | 0.8 mm @ 40 mm/s, Z-hop 0.4 | 0.04 |
| ASA | 250 / 255 C | 95 / 100 C | 95 % / 100 % | 10 mm3/s | 10-30 %, after layer 3 | 0.8 mm @ 40 mm/s, Z-hop 0.4 | 0.04 |
| TPU | 225 / 225 C | 45 / 45 C | 100 % / 100 % | 4.5 mm3/s | 40-60 %, from layer 2 | 0.5 mm @ 25 mm/s, Z-hop 0.4 | 0.02 |

Cura plans its flow as 97 % with 105 % on the first layer; OrcaSlicer and PrusaSlicer use a
0.97 flow ratio and reproduce the same first-layer volume per millimetre with a wider first-layer
line (0.50 mm instead of 0.42 mm; 0.54 mm for the 0.28 mm draft). The 105 % column is therefore
the effective first-layer over-extrusion, not a separate OrcaSlicer/PrusaSlicer setting.

Bed temperatures never exceed the 100 C rating of the K1C bed (the config allows more, the
profiles do not use it). Nozzle temperatures stay well below the 300 C rating. There is no
active chamber heater on the K1C: ABS and ASA rely on the passive enclosure only, and the
profiles never call a chamber heater or `M141`.

## Printer model used by the profiles

| Property | Value | Source |
|---|---|---|
| Build volume | 220 x 220 x 250 mm, origin front-left, CoreXY | K1C stock `printer.cfg` / Cura K1C definition |
| Usable bed mesh | 5..215 mm in X and Y (5 x 5, bicubic, adaptive margin 3) | `k1os_kalico.cfg` `[bed_mesh]` |
| Nozzle | 0.4 mm Unicorn (tri-metal, treated as hardened steel), 1.75 mm filament, direct drive | K1C hardware |
| Motion limits | 600 mm/s, 20000 mm/s^2, Z 10 mm/s, Z accel 300 mm/s^2, E accel 5000 mm/s^2, E feedrate 100 mm/s, square corner velocity 5.0 mm/s | K1C stock `printer.cfg` |
| Steppers | rotation_distance X/Y 40, Z 8, E 6.9 (pressure advance 0.04, smooth time 0.040 in stock `[extruder]`) | K1C stock `printer.cfg` |
| Temperatures | nozzle rated 300 C (config max 320 C), bed rated 100 C (config max 115 C) | Creality K1C product parameters |
| Start macro | `START_PRINT EXTRUDER_TEMP=<n> BED_TEMP=<n>` - bed on, nozzle to 140 C, home, load-cell wipe on the silicone pad, heat, wait, accurate Z, bed mesh (adaptive when objects are defined), purge line, then returns at print temperature | K1C stock `gcode_macro.cfg`, `k1os_kalico.cfg` |
| End macro | `END_PRINT` - heaters off, fans off, park, cool down, steppers off | K1C stock `gcode_macro.cfg` |
| Pause / cancel / resume | `PAUSE`, `RESUME`, `CANCEL_PRINT` | Klipper / Kalico, stock K1C macros |
| Object exclusion | `[exclude_object]` configured; `EXCLUDE_OBJECT_DEFINE/START/END` from the slicer; `EXCLUDE_OBJECT_RESET` shim | `k1os_kalico.cfg`, stock config |
| Fans | `M106 P0` part fan (`fan0`), `P1` chamber/rear fan (`fan1`), `P2` side auxiliary fan (`fan2`); K1C-NG converter routes `M106 P3` (OrcaSlicer's exhaust/air filtration) to `fan1` | `docs/KALICO.md`, `k1os-kalico-config` |
| `M600` | **not available**: the stock K1C macro set has no `M600` macro and K1C-NG adds none | K1C stock `gcode_macro.cfg` |
| Chamber heater | none (heated bed only) | K1C hardware |

K1 SE note: the user who tuned the Cura baseline reports that the same profile also worked well
on a K1 SE. The profiles keep the same 220 x 220 x 250 mm geometry and only call
`START_PRINT` / `END_PRINT`, so they stay compatible with that printer as far as the macros are
concerned; nothing here was validated on a K1 SE by the project.

## The field-tested Cura PLA baseline and how it maps

The baseline was imported into Cura 5.14.1 as a custom profile derived from the community
"Creality K1C" definition and a tuned "PLA 0.20 mm" profile, then refined with a scripted set of
changes: temperatures, speeds and accelerations, flow, retraction, cooling and surface quality.
On the printer its saved quality profile said *brim + tree supports*, while the active machine
user settings overrode that to *skirt + supports off*; the effective active print is what worked.

| Setting | Cura, effective proven profile | OrcaSlicer (`K1C-NG 0.20mm Standard` + `K1C-NG PLA`) | PrusaSlicer (`K1C-NG 0.20mm Standard` + `K1C-NG PLA`) |
|---|---|---|---|
| Layer height / first layer | 0.20 / 0.20 mm | 0.20 / 0.20 mm | 0.20 / 0.20 mm |
| Line widths | 0.42 general, outer wall 0.42, inner wall 0.45, top/bottom 0.42, infill 0.42, support 0.42; first layer 110 % (0.462) | 0.42 general, outer 0.42, inner 0.45, top 0.42, sparse infill 0.42, solid infill 0.42, support 0.42; first layer 0.50 | 0.42 general, external perimeter 0.42, perimeter 0.45, infill 0.42, solid infill 0.42, top 0.42, support 0.42; first layer 0.50 |
| Nozzle / bed | 225 / 225 C; bed 55 C first layer, 45 C after | same (plate temperatures set for all plate types) | same |
| Flow | 97 %, first layer 105 % | filament flow 0.97; first layer width 0.50 gives 0.485 mm effective line volume, the same first-layer volume per mm as Cura's 0.462 x 1.05 | extrusion multiplier 0.97; first layer width 0.50, same mapping as OrcaSlicer |
| Print / wall / infill | 150 / 150 / 150 mm/s | outer 150, inner 150, sparse infill 150, internal solid 150 | perimeter 150, external perimeter 150, infill 150, solid infill 150 |
| Top-bottom / gap fill | 100 mm/s top-bottom; roofing 100 mm/s | top surface 100, gap infill 100 | top solid infill 100, gap fill 100 |
| First layer / travel | 50 mm/s first layer, 150 mm/s first-layer travel, 500 mm/s travel, 10 mm/s Z-hop | 50 / 50 mm/s first layer print, 150 mm/s first-layer travel, 500 mm/s travel | 50 mm/s first layer, 500 mm/s travel, 10 mm/s Z travel |
| Support (default off) | 75 mm/s support, 100 mm/s support bottom/infill/interface/roof | support 75, support interface 100 | support 75, interface speed 100 % |
| Skirt / brim | skirt at 40 mm/s | 2 skirt loops at 2 mm, skirt 40 mm/s, auto brim up to 5 mm | 2 skirts at 2 mm, no brim by default |
| Bridge | wall 45 mm/s, skin 35 / 50 / 60 mm/s, bridge flow 80-110 %, bridge fan 100 % | bridge 35 mm/s, internal bridge 100 % of that, overhang speeds 50 / 25 / 10 mm/s | bridge 35 mm/s, dynamic overhang speeds 15 / 25 / 35 / 60 mm/s |
| Acceleration | print/infill/travel/support/prime tower 8000, walls 3000, top-bottom 2000, first layer/skirt-brim 1000, first-layer travel 1000 mm/s^2 | default 8000, walls 3000, top 2000, first layer 1000, travel 8000, sparse and internal solid infill 8000, bridge 1000; accel-to-decel 50 % | default 8000, perimeters 3000, infill/solid 8000, top 2000, first layer 1000, bridge 1000, travel = default |
| Jerk / square corner velocity | jerk control off, so Klipper's 5.0 mm/s applies | `SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=5` (all jerk values 5) | machine jerk X/Y = 5 mm/s |
| Infill / shells | 50 % grid, 2 walls, 4 bottom + 4 top layers, 0.8 mm, 30 % infill overlap, wall printing order optimised | sparse infill 50 % grid, 2 wall loops, 4 + 4 shells, top thickness 0.8 mm, infill/wall overlap 30 %, inner wall first | 50 % grid, 2 perimeters, 4 + 4 solid layers, 0.8 mm minimum thickness, 30 % infill overlap |
| Top / bottom surface | lines, monotonic ordering, 1 roofing layer | top monotonic line, bottom/internal solid monotonic | top monotonic lines, bottom monotonic |
| Retraction | 0.8 mm, 40 mm/s retract and prime, minimum travel 1.0 mm, 1 mm extrusion window, Z-hop 0.4 mm on every retraction, retract on layer change, combing without outer surfaces, 5 mm combing max, wipe 0.2 mm | filament retraction 0.8 mm, 40 mm/s retract and deretract, min travel 1 mm, wipe on (2 mm, 70 % before wipe), Z-hop 0.4 mm, retract on layer change | printer retract 0.8 mm @ 40 mm/s, 0.4 mm lift, 70 % before wipe, wipe on, retract on layer change, 1 mm minimum travel |
| Cooling | 100 % / 100 %, full fan from layer 2, min layer time 10 s, fan speed max below 15 s, min speed 20 mm/s, bridge fan 100 % | fan 100/100, fan off first layer, fan cooling layer time 15 s, slow down below 10 s to 20 mm/s, overhang fan 100 %, auxiliary fan 0 | fan 100/100, off first layer, fan below layer time 15 s, slowdown below 10 s, min print speed 20 mm/s, bridge fan 100 % |
| Pressure advance | `SET_PRESSURE_ADVANCE ADVANCE=0.04` in the start G-code | filament PA enabled, 0.04 | not set by the bundle: the printer's configured PA (0.04 in stock `[extruder]`) applies |
| Seam | sharpest corner | aligned (OrcaSlicer has no sharpest-corner option) | aligned |
| Bed adhesion / support | skirt, supports off; optional profile: 5 mm brim + tree supports | auto brim (5 mm), 2 skirt loops, supports off | 2 skirts, supports off |

Cura settings that have no direct OrcaSlicer/PrusaSlicer equivalent (the separate bridge skin
speed layers 2 and 3, small-feature speed factor, slicing tolerance, "retract before outer wall
force retracted") are represented by the closest standard keys; they do not change the
volumetric or thermal behaviour of the baseline.

The Cura `.curaprofile` for **K1C-NG PLA 0.20 Standard** keeps every proven value and container
layout; only the profile name differs. `K1C-NG PLA 0.20 Standard (Tree Support).curaprofile`
is the same tuned profile with the values saved in its quality profile (5 mm brim, tree supports
on). The validator locks the baseline values in Cura and checks the mapped values in OrcaSlicer
and PrusaSlicer.

## Cura

Files in `profiles/cura/`:

- `definitions/creality_k1c_k1cng.def.json` - printer **Creality K1C (K1C-NG)**, inherits the
  `creality_base` definition shipped with Cura, `quality_definition: creality_base`, 0.4 mm
  variant, extruder `creality_k1c_k1cng_extruder_0`. Geometry, gantry height 45 mm, head
  polygon, limits, retraction 0.8 mm @ 40 mm/s and the start/end G-code are the proven
  definition's values; only the id/name change.
- `extruders/creality_k1c_k1cng_extruder_0.def.json` - 0.4 mm nozzle, 1.75 mm filament.
- `variants/creality_k1c_k1cng_0.4.inst.cfg` - `0.4mm Nozzle` variant container, so Cura finds
  its `creality_base` qualities for the 0.4 mm nozzle.
- `profiles/*.curaprofile` - ready-to-import profiles (listed in `profiles/cura/README.md`).

Start G-code (unchanged from the field-tested definition):

```gcode
M140 S0
M104 S0
START_PRINT EXTRUDER_TEMP={material_print_temperature_layer_0} BED_TEMP={material_bed_temperature_layer_0}
SET_PRESSURE_ADVANCE ADVANCE=0.04
```

End G-code: `END_PRINT`.

Cura emits its own `M140`/`M104` preheat before the start G-code; the first two lines cancel
them so `START_PRINT` controls heating (the nozzle stays at 140 C for homing and the pad wipe
instead of oozing at print temperature). Cura's own `M190`/`M109` waits after the start G-code
are harmless because `START_PRINT` already waited. Acceleration control is on; jerk control is
off. `SET_PRESSURE_ADVANCE ADVANCE=0.04` is the proven value (it overrides the printer's
configured pressure advance, including for TPU; remove the line or edit it if you want a
different value for a material).

Install with the helper (recommended) or by hand:

```sh
python3 profiles/tools/install_cura_profiles.py                 # newest detected Cura version
python3 profiles/tools/install_cura_profiles.py --dry-run
python3 profiles/tools/install_cura_profiles.py --cura-config-dir "/path/to/cura/5.14"
python3 profiles/tools/install_cura_profiles.py --uninstall
```

The helper writes only into Cura's **user configuration** directory
(`%APPDATA%\cura\<version>` on Windows, `~/Library/Application Support/Cura/<version>` on
macOS, `~/.local/share/cura/<version>` on Linux, plus Flatpak/Snap locations): the definition,
extruder and variant files, and each `.curaprofile`'s two containers as
`quality_changes/*.inst.cfg`. It never writes into Cura's installation folder and refuses to.
By hand, copy those five files into `definitions/`, `extruders/` and `variants/` of the same
configuration directory, and import the `.curaprofile` files with **Preferences > Configure
Cura > Profiles > Import** (or drag them onto the Cura window). Then add the printer
**Creality3D > Creality K1C (K1C-NG)** with the 0.4 mm nozzle and pick a `K1C-NG ...` profile.

Material selection: PLA (Generic PLA); PETG (Generic PETG); ABS and TPU (Generic ABS / Generic
TPU); for ASA add a generic ASA material or start from PETG with the ASA temperatures from the
table. The print/bed temperatures come from the profile, so the material choice mostly matters
for Cura's material-based quality lookup (`standard` exists for PLA, PETG, ABS and TPU on
`creality_base`).

## OrcaSlicer

Files in `profiles/orcaslicer/`: `K1C-NG-OrcaSlicer.zip` (all nine presets, flat names) and the
same nine files as `machine/`, `process/`, `filament/` JSON. They are **user presets** as
OrcaSlicer's import expects them (`from: "User"`, `name`, `inherits`, `version`,
`is_custom_defined`, `printer_settings_id` / `print_settings_id` / `filament_settings_id`;
no system-only keys such as `type`, `instantiation`, `setting_id` or `filament_id`), with an
explicit `compatible_printers: ["K1C-NG 0.4 nozzle"]` for the processes and filaments.

Import: **File > Import > Import Configs...**, select `K1C-NG-OrcaSlicer.zip` (OrcaSlicer 2.3.1
and newer read `.zip` archives of preset JSON files) or the individual JSON files. Then choose
the printer **K1C-NG 0.4 nozzle**. If your build does not accept the zip, import the JSON files
directly or copy them into `<Orca config>/user/default/machine|process|filament/` and restart
OrcaSlicer.

The presets inherit from presets shipped with OrcaSlicer 2.3+: machine `Creality K1C 0.4 nozzle`,
processes `0.20mm Standard @Creality K1C`, `0.16mm Optimal @Creality K1C`,
`0.24mm Draft @Creality K1C`, and filaments `Generic PLA/PETG/ABS/ASA/TPU @System` from the Orca
filament library. If OrcaSlicer reports that a parent cannot be found, update OrcaSlicer; an
older build may use different parent names.

Machine preset details:

- Klipper flavor (`gcode_flavor: klipper`): OrcaSlicer then emits no temperature commands of its
  own, so it calls `START_PRINT EXTRUDER_TEMP=[nozzle_temperature_initial_layer]
  BED_TEMP=[bed_temperature_initial_layer_single]` and follows with `M83` (relative extrusion);
  `START_PRINT` heats, waits, homes, wipes, probes, purges. End G-code is `END_PRINT`.
- 220 x 220 x 250 mm, hardened-steel 0.4 mm nozzle variant, K1C motion limits (600 / 20000 /
  300 / 5000, E 100 mm/s, jerk 20/20/5/10), retraction 0.8 mm @ 40/40 mm/s, Z-hop 0.4 mm,
  wipe 2 mm / 70 % before wipe.
- `auxiliary_fan: 1` (side fan `fan2`, `M106 P2`), `support_air_filtration: 1` (exhaust `fan1`,
  `M106 P3`) and `support_chamber_temp_control: 0` (no chamber heater).
- `machine_pause_gcode: PAUSE`; `change_filament_gcode` is a commented `PAUSE` instead of the
  stock K1C G2 spiral (no `M600` macro; the `G2` arc command is not enabled in the stock
  configuration). Print a paused print's filament swap by hand, purge and resume.
- Layer-change G-code contains a commented `;TIMELAPSE_TAKE_FRAME`; remove the `;` to let
  moonraker-timelapse take a frame per layer (see [CAMERA.md](CAMERA.md)).
- OrcaSlicer's Klipper flavor emits `SET_VELOCITY_LIMIT`, `SET_PRESSURE_ADVANCE`, `M106`/`M107`
  (P0 part, P2 auxiliary, P3 exhaust) and `EXCLUDE_OBJECT_*`: all supported by Kalico/zklippy.
  Arc fitting is off because the stock K1C configuration does not enable `[gcode_arcs]`.

Process presets (PLA baseline; other materials auto-limit through their filament max volumetric
speed):

| | 0.16 mm Fine | 0.20 mm Standard | 0.28 mm Draft |
|---|---|---|---|
| Layers (first layer) | 0.16 (0.20) mm | 0.20 (0.20) mm | 0.28 (0.24) mm |
| Lines outer / inner / sparse / solid / top (first layer) | 0.40 / 0.42 / 0.42 / 0.40 / 0.40 (0.50) | 0.42 / 0.45 / 0.42 / 0.42 / 0.42 (0.50) | 0.45 / 0.48 / 0.48 / 0.45 / 0.45 (0.54) |
| Shells top / bottom | 5 / 5 | 4 / 4 | 4 / 3 |
| Outer / inner / sparse / solid mm/s | 150 / 150 / 150 / 150 | 150 / 150 / 150 / 150 | 105 / 95 / 95 / 95 |
| Top / gap fill mm/s | 100 / 100 | 100 / 100 | 85 / 90 |
| First layer / travel mm/s | 50 / 500 | 50 / 500 | 45 / 500 |
| Acceleration default / walls / top / first / travel | 8000 / 3000 / 2000 / 1000 / 8000 | same | same |
| Peak PLA flow (0.97 flow) | 9.8 mm3/s | 13.1 mm3/s | 12.4 mm3/s |

Common to all three: 50 % grid infill, 2 wall loops, 30 % infill/wall overlap, monotonic top
and bottom surfaces, 2 skirt loops at 40 mm/s with auto brim up to 5 mm, supports off, prime
tower off, `exclude_object` and `gcode_label_objects` on, aligned seam, classic wall generator,
inner/outer wall order, SCV/jerk 5, accel-to-decel 50 %, standby temperature delta -5 C, ooze
prevention off. The first-layer line width (0.50 mm, 0.54 mm for the draft profile) reproduces
the proven Cura first-layer volume per millimetre at 0.97 flow, so no newer-only
first-layer-flow key is needed and the presets stay readable by OrcaSlicer 2.3.

Filament presets: the material table above. Each sets all four plate temperatures
(`cool`/`eng`/`hot`/`textured`) so the plate choice does not change the result, enables pressure
advance (0.04; TPU 0.02), keeps the side auxiliary fan off
(`additional_cooling_fan_speed: 0`), and sets `filament_notes` with the material's summary.
ABS and ASA enable OrcaSlicer's air filtration: `M106 P3` runs `fan1` (rear/chamber fan) at
30 % while printing and 60 % once the print is complete; `END_PRINT` switches it off. On stock
Creality firmware `M106 P3` would drive the part fan instead, so set `activate_air_filtration`
to 0 if you use these filaments there.

## PrusaSlicer

`profiles/prusaslicer/K1C-NG-PrusaSlicer-config-bundle.ini` is a standard PrusaSlicer config
bundle: `[print:...]`, `[filament:...]`, `[printer:...]` sections plus a `[presets]` section
that selects **K1C-NG 0.4 nozzle**, **K1C-NG 0.20mm Standard** and **K1C-NG PLA** on import.
Import with **File > Import > Import Config Bundle...**.

Printer preset: Klipper flavor, bed shape `0x0,220x0,220x220,0x220`, max height 250 mm, maximum
layer height 0.28 mm, 0.4 mm nozzle, machine limits 600 mm/s (E 100, Z 10), 20000 mm/s^2
(extruding/travel, X, Y), 300 mm/s^2 Z, 5000 E/travel-retract, jerk X/Y 5 mm/s, retraction
0.8 mm @ 40 mm/s, Z-hop 0.4 mm, wipe 70 %, relative E distances, thumbnails 96x96/32x32/300x300
PNG, `remaining_times` on (M73). `autoemit_temperature_commands = 0` stops PrusaSlicer from
adding its own heating commands; the start G-code is exactly

```gcode
START_PRINT EXTRUDER_TEMP=[first_layer_temperature] BED_TEMP=[first_layer_bed_temperature]
```

and the end G-code is `END_PRINT`. `pause_print_gcode` and `color_change_gcode` use `PAUSE`
(with an explanatory comment instead of `M600`), and `machine_limits_usage = time_estimate_only`
leaves the Klipper limits to the printer configuration. The layer G-code carries a commented
`;TIMELAPSE_TAKE_FRAME` line.

Print presets:

| | 0.16 mm Fine | 0.20 mm Standard | 0.28 mm Draft |
|---|---|---|---|
| Layers (first layer) | 0.16 (0.20) mm | 0.20 (0.20) mm | 0.28 (0.24) mm |
| Perimeters / external / infill / solid / top / first layer widths | 0.42 / 0.40 / 0.42 / 0.40 / 0.40 / 0.50 | 0.45 / 0.42 / 0.42 / 0.42 / 0.42 / 0.50 | 0.48 / 0.45 / 0.48 / 0.45 / 0.45 / 0.54 |
| Solid layers top / bottom | 5 / 5 | 4 / 4 | 4 / 3 |
| Perimeter / external / infill / solid mm/s | 150 / 150 / 150 / 150 | 150 / 150 / 150 / 150 | 95 / 105 / 95 / 95 |
| Top solid / gap fill mm/s | 100 / 100 | 100 / 100 | 85 / 90 |
| First layer / travel mm/s | 50 / 500 | 50 / 500 | 45 / 500 |
| Acceleration default / perim / top / first / infill | 8000 / 3000 / 2000 / 1000 / 8000 | same | same |

Common: 50 % grid infill, 2 perimeters, 0.8 mm top/bottom minimum thickness (0.84 mm for the
0.28 mm draft), monotonic top/bottom fill, 30 % infill overlap, 2 skirts at 2 mm, no brim by
default, supports off, wipe tower off, `gcode_label_objects = 1`, dynamic overhang speeds
15/25/35/60 mm/s, bridge 35 mm/s, classic perimeter generator, aligned seam.

Filament presets: the material table above, plus PrusaSlicer's cooling model mapped from the
Cura values: `fan_below_layer_time` = the Cura layer time at which the fan reaches full speed
(15 s PLA, 20 s PETG, 30 s ABS, 35 s ASA, 20 s TPU), `slowdown_below_layer_time` = the Cura
minimum layer time (10/15/20/20/15 s) and `min_print_speed` = the Cura minimum speed
(20 mm/s PLA, 15 mm/s others); `disable_fan_first_layers` is 1 for PLA/TPU, 2 for PETG and 3
for ABS/ASA. The filament presets are standalone (they inherit from nothing) and list
`compatible_printers = "K1C-NG 0.4 nozzle"`.

ABS and ASA start the exhaust fan from `start_filament_gcode` with `M106 P3 S77` (30 % on the
rear/chamber fan `fan1`, which is where K1C-NG routes `P3`); `END_PRINT` turns it off. Remove
that line when using these filaments on stock Creality firmware, where `P3` would drive the
part fan. PrusaSlicer's bundle has no pressure-advance setting: the printer's configured
`pressure_advance` (0.04 from the stock `[extruder]` section) applies, so TPU uses 0.04 instead
of 0.02 unless you add `SET_PRESSURE_ADVANCE ADVANCE=0.02` to the TPU filament's start G-code.

## Materials and quality tiers beyond the baseline

All non-PLA profiles and the extra PLA layer heights are the proven PLA recipe with only the
settings each material or layer height needs:

- Geometry: 0.20 mm / 0.42 mm lines / 4 + 4 shells / 50 % grid stays for PETG, ABS, ASA and
  TPU, and the TPU speeds are 45/40 mm/s with a 0.5 mm retraction at 25 mm/s. PLA 0.16 Fine uses
  0.40/0.42 mm lines, 5 + 5 shells and 220 C; PLA 0.28 Draft uses 0.45/0.48 mm lines, 4 + 3
  shells, 0.24 mm first layer and 230 C.
- Flow: `max_flow` per material (PLA 14, PETG 10, ABS 11, ASA 10, TPU 4.5 mm3/s) is enforced by
  the filament in OrcaSlicer and PrusaSlicer; the Cura speeds are set per material so that
  width x layer height x speed x flow stays inside the same limit. The validator's conservative
  bound (widest line x layer x fastest extrusion speed x flow) is at most 13.7 mm3/s for the
  PLA profiles against 14 mm3/s, 8.6 / 9.4 / 8.6 mm3/s for Cura PETG / ABS / ASA against
  10 / 11 / 10 mm3/s and 4.05 mm3/s for TPU against 4.5 mm3/s; the OrcaSlicer and PrusaSlicer
  filaments carry the same limits and the slicer slows moves down when needed.
- Temperatures stay inside the K1C limits: ABS/ASA use a 100 C first layer on a 95 C bed (the
  bed is rated to 100 C), nozzle at 250-255 C.
- Cooling is reduced for PETG/ABS/ASA (30-60 %, 10-30 %, 10-30 %) and ABS/ASA get a 5 mm brim
  in Cura and outer-only auto brim in OrcaSlicer. There is no chamber heater, so ABS/ASA in the
  passive enclosure may still warp on large parts; use a brim and keep the door closed.
- ABS/ASA on K1C-NG run the rear fan as an exhaust/filter fan at reduced speed (OrcaSlicer air
  filtration, PrusaSlicer `M106 P3 S77`). In Cura no `M106 P3` is emitted; the rear fan is not
  used automatically by the Cura ABS/ASA profiles.

Values for PETG, ABS, ASA and TPU, and the 0.16/0.28 mm PLA profiles, are starting points
derived from the proven PLA recipe and standard material data; tune flow, temperatures and
cooling for your spool. They have not been printed on K1C-NG yet.

## Macros, pauses, filament changes and object exclusion

- Only the stock macros are used: `START_PRINT EXTRUDER_TEMP=... BED_TEMP=...` and `END_PRINT`
  (plus `PAUSE` for pauses/filament changes). Nothing in the profiles requires a K1C-NG-only
  macro, so they also run on stock Creality firmware except where noted (`M106 P3` air
  filtration, which stock firmware maps to the part fan).
- `M600` is not available. Do not enable "filament change" commands that emit `M600`. For a
  manual colour change, use a pause (the profiles' change-filament G-code is `PAUSE`), swap the
  filament by hand, purge and resume. The K1C has a filament runout sensor in its stock
  configuration (`[filament_switch_sensor filament_sensor]`, `pause_on_runout: true`), which
  pauses through Klipper rather than `M600`; reload and resume if it triggers.
- `PRTOUCH_READY` and `T0` exist as shims on K1C-NG, and `EXCLUDE_OBJECT_RESET` maps to
  `EXCLUDE_OBJECT RESET=1`; the profiles do not depend on them.
- ORCA and PrusaSlicer profiles enable object labelling. With `[exclude_object]` configured,
  Moonraker/Mainsail can exclude objects; `START_PRINT` uses adaptive bed mesh when the object
  list is already known, otherwise it probes the whole 5..215 mm mesh.
- Optional layer stats: `SET_PRINT_STATS_INFO TOTAL_LAYER=<n>` (and `CURRENT_LAYER=`) are
  understood by Klipper/Kalico; the profiles leave them out and rely on Mainsail's G-code
  metadata instead. Add them to the layer G-code if you want the layer counter from the
  slicer.
- Pressure advance: Cura sets `SET_PRESSURE_ADVANCE ADVANCE=0.04` in its start G-code (the
  proven value), OrcaSlicer sets it from the filament profile (0.04; TPU 0.02), and
  PrusaSlicer leaves the printer's configured 0.04 in place.

## Uploading to the printer (Moonraker, Mainsail, OrcaSlicer, PrusaSlicer)

- Moonraker listens on port 7125, Mainsail is served at `http://<printer-ip>/`. The printer
  answers to the host name `K1C-NG` where mDNS resolves it (`http://K1C-NG:7125`).
- Mainsail: open `http://<printer-ip>/` and upload the G-code file from the Jobs/Files page.
- OrcaSlicer: add a Physical Printer with host type **Octo/Klipper** (some builds call it
  Moonraker/Klipper) and host `http://<printer-ip>:7125` (an API key is only needed if you
  changed the trusted clients in `moonraker.conf`); upload to `gcodes/` or `cache/`.
- PrusaSlicer: add a Physical Printer with host type **Klipper (via Moonraker)** and host
  `<printer-ip>` (port 7125); Moonraker's file manager also accepts OctoPrint-compatible
  uploads because `[octoprint_compat]` is enabled. Use `<printer-ip>` for your printer's
  address; no real addresses belong in profile files.
- Cura has no built-in Moonraker connection: save the G-code and upload it in Mainsail, or use
  a third-party Moonraker/OctoPrint connection plugin.

## Getting the profiles on and off the printer

The image installs the whole tree read-only under `/usr/share/k1c-ng/slicer-profiles/`
(`cura/`, `orcaslicer/`, `prusaslicer/`, `tools/`, `README.md`):

```sh
scp -r root@<printer-ip>:/usr/share/k1c-ng/slicer-profiles ./k1c-ng-profiles
```

From there: `python3 k1c-ng-profiles/tools/install_cura_profiles.py --cura-config-dir ...` on the
workstation, or import the OrcaSlicer/PrusaSlicer files as described above. The root filesystem
is read-only, so the files cannot be edited on the printer (put changes in a fork and rebuild,
or copy them to `/usr/data`).

## Home Assistant / Moonraker MQTT (opt-in, example)

Moonraker in K1C-NG is built with `python3-paho-mqtt`, so MQTT is available, but it is **off by
default**: nothing is published until a `[mqtt]` section is added to
`/usr/data/k1os/printer_data/config/moonraker.conf` and Moonraker is restarted. Keep broker
credentials out of shared files (Moonraker supports Jinja2 templates from its `[secrets]`
section, or a `password:` in the local, uncommitted `moonraker.conf`).

```ini
# /usr/data/k1os/printer_data/config/moonraker.conf  (append; opt-in)
[mqtt]
address: <broker-host>
port: 1883
instance_name: K1C-NG
# Read-only telemetry: do not let anyone on the broker send printer commands.
enable_moonraker_api: False
status_objects:
  webhooks
  print_stats=state,filename,print_duration,total_duration,filament_used
  virtual_sdcard=progress,is_active
  extruder=temperature,target
  heater_bed=temperature,target
  # add temperature_sensor chamber=temperature only if that object exists in your printer.cfg
status_interval: 1
```

Restart Moonraker afterwards (`sudo systemctl restart moonraker` over SSH, or Mainsail >
Services). Moonraker publishes the combined state to `K1C-NG/klipper/status` as
`{"eventtime": ..., "status": {...}}` once per `status_interval`. A minimal Home Assistant MQTT
sensor (the MQTT integration has to be set up in Home Assistant; this is an example, not a
tested configuration):

```yaml
# Home Assistant configuration.yaml
mqtt:
  sensor:
    - name: "K1C-NG nozzle"
      state_topic: "K1C-NG/klipper/status"
      value_template: "{{ value_json.status.extruder.temperature }}"
      unit_of_measurement: "°C"
      device_class: temperature
    - name: "K1C-NG bed"
      state_topic: "K1C-NG/klipper/status"
      value_template: "{{ value_json.status.heater_bed.temperature }}"
      unit_of_measurement: "°C"
      device_class: temperature
```

Leaving `enable_moonraker_api` at its default `True` would let any client on the broker send
JSON-RPC requests to Moonraker; keep it `False` unless you want two-way control and secure the
broker accordingly.

## Validation and tests

`profiles/tools/validate_profiles.py` uses only the Python standard library and is run by the
`k1c-ng-slicer-profiles` recipe at build time:

```sh
python3 profiles/tools/validate_profiles.py
python3 profiles/tools/validate_profiles.py --cura-resources "/path/to/Cura/share/cura/resources"
```

It checks, among other things:

- Cura: definition/extruder/variant structure and keys, 220 x 220 x 250 mm, origin front-left,
  limits, proven start G-code (`M140 S0`, `M104 S0`, `START_PRINT`, `SET_PRESSURE_ADVANCE
  ADVANCE=0.04`) and `END_PRINT`, placeholder expansion to `EXTRUDER_TEMP=225 BED_TEMP=55`;
  every `.curaprofile` as a two-container zip with the Cura 5.14 container metadata; every
  temperature, bed temperature, speed, acceleration, retraction, cooling, flow and flow-based
  peak volumetric rate inside the K1C limits; the field-tested PLA 0.20 values and container
  layout; with `--cura-resources`, that every key exists in the installed Cura's
  `fdmprinter.def.json`.
- OrcaSlicer: every JSON is an importable user preset (envelope, single-value arrays, no
  system-only keys), parents exist in OrcaSlicer 2.3.1/main, machine limits and geometry,
  placeholder expansion, Klipper-flavor start G-code, each process and filament against the
  material table and the K1C limits, PLA 0.20 mapping of the proven baseline, and the zip
  (flat names, entry count, byte-identical to the JSON files, no `bundle_structure.json`).
- PrusaSlicer: strict INI syntax, section set, `[presets]` cross-references, printer geometry
  and limits, placeholder expansion, forbidden commands, every print/filament value against the
  material table and limits, PLA 0.20 mapping, ABS/ASA exhaust-fan line.
- All shipped files (including the `.curaprofile` and Orca zip contents): no Windows/macOS/Linux
  user paths, private names, private IPv4 addresses or MAC addresses.

## Caveats and open points

- **Not yet printed on K1C-NG.** The baseline is field-proven on stock K1C/K1 SE and the
  K1C-NG config keeps the same kinematics, limits and stock macros, but run a small supervised
  test (first-layer/benchy) before long prints, especially PETG/ABS/ASA/TPU and the 0.16/0.28 mm
  layers.
- **Cura compatibility:** the files are written for Cura 5.14.1 (`setting_version = 27`,
  inheriting `creality_base`). Other Cura 5.x versions should read the definition (unknown
  profile keys are ignored) but were not tested; Cura 4.x is not supported.
- **OrcaSlicer compatibility:** preset format and keys were checked against OrcaSlicer v2.3.1
  and current `main` sources (every setting key exists in 2.3.1); the presets were not sliced in
  the application. They require the Creality K1C machine/process presets and the Orca filament
  library generics that ship with OrcaSlicer 2.3+. OrcaSlicer's Klipper flavor relies on
  `START_PRINT` for all heating.
- **PrusaSlicer compatibility:** the bundle uses PrusaSlicer 2.6+ INI keys and the Klipper
  flavor (custom G-code placeholders `[first_layer_temperature]`, `[first_layer_bed_temperature]`);
  it was validated by a parser, not imported into PrusaSlicer. `M600` is unavailable, and
  PrusaSlicer's bundle has no pressure-advance key (printer default 0.04 applies; TPU is 0.04
  unless you add `SET_PRESSURE_ADVANCE ADVANCE=0.02` to its start G-code).
- **K1 SE:** the Cura baseline was reported to work on a K1 SE too; the profiles keep the same
  geometry and macros. Other K1/K1C variants are untested.
- **ABS/ASA** use the full rated bed temperature for the first layer (100 C) and no chamber
  heater; warping on large parts is possible. The air-filtration/exhaust fan behaviour depends
  on K1C-NG's `M106 P3` routing to `fan1`; on stock firmware remove the PRT `M106 P3 S77` line
  and keep OrcaSlicer's `activate_air_filtration` off.
- **No `M600`**: pauses and colour changes use `PAUSE`; the runout sensor (if present in your
  `printer.cfg`) pauses through Klipper.
- **Release and updater naming:** these profiles are part of the image under
  `/usr/share/k1c-ng/slicer-profiles/`. Publishing them as standalone downloads or attaching
  them to releases is outside this change; the in-UI updater's release asset naming is tracked
  separately in `TODO.md`.
