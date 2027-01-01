# K1C-NG feature guide (2026-12-26)

New capabilities added on top of K1C-NG 1.6.3 and the Linux 7.3.10 upgrade.
Each package has a fuller README in its recipe directory and under
`/usr/share/doc/<package>/` on the printer. All are Moonraker components plus
Klipper macros and small stdlib-only command-line tools; none requires extra
hardware or GitHub Actions.

## Power-loss recovery and resume (`k1os-powerloss`)

Checkpointing is opt-in (`enabled: false` by default until eMMC write load and
resume are measured on real prints). When enabled, Moonraker's `k1os_powerloss`
component saves a small checkpoint (about 1-2 KB, fsynced every 10 s when state
changes) under `/usr/data/k1os/powerloss/`. On the next boot with an incomplete
checkpoint it plays the attention beep and announces the interrupted file,
layer and progress. It never moves the printer by itself (`auto_resume:
false`).

Mainsail macros / console:

- `POWERLOSS_STATUS` - saved print, layer and progress
- `POWERLOSS_RESUME` - heat, lift Z and home X/Y only, restore the saved Z
  without probing, optionally load the saved `default` mesh, prime and continue
  from the next complete layer
- `POWERLOSS_DISCARD` - clear the checkpoint without resuming
- `POWERLOSS_ENABLE` / `POWERLOSS_DISABLE` - session toggle
- `POWERLOSS_CHECKPOINT` - save now

SSH: `k1os-powerloss status|resume|discard|enable|disable|checkpoint` (also
`--json` and `discard --offline`).

The resume file is generated beside the original G-code as
`k1os_powerloss_resume_<stem>_<hash>.gcode`. The original file must still be
present and unchanged; resume is manual by default and experimental. It
restarts at a layer boundary (exact byte/layer for the next complete layer
when layer stats exist, otherwise the containing layer's start), restores
heating, safe X/Y-only homing, fans, absolute/relative XYZ/E, feedrate and M220/M221. It does
not replay the start block, object-exclusion state, skew/thermal tweaks or
multi-extruder E tracking. Read `meta-creality-k1/recipes-core/k1os-powerloss/README.md`
before relying on it for an expensive print. **Hardware check:** live dummy
G-code (no motion/heat) created a checkpoint, marked complete on finish, and
`POWERLOSS_DISCARD`/`POWERLOSS_STATUS` worked; a real power cut and resume
motion have not been tested.

### Load-cell zero on a new printer

A fresh install no longer seeds another printer's load-cell tare: the
conversion writes `.k1os-tare-pending`, and `k1os-boot-fix` measures this
printer's unloaded readings with `LOAD_CELL_CALIBRATE TARE=true SAVE=true`
once Klipper/Moonraker are ready, saves `reference_tare_counts` and clears the
marker before the first homing. If the service could not run (for example a
print was active) the marker remains and it retries on the next boot; the bed
must be empty. Printers converted by an older release keep their existing tare;
if homing stops with `current absolute force of ...g exceeds
force_safety_limit (+/-2000.0g) before probing!`, run `LOAD_CELL_CALIBRATE TARE=true SAVE=true` then `SAVE_CONFIG` in
Mainsail with the bed empty and printer idle. For accurate force/trigger
calibration use `LOAD_CELL_CALIBRATE` with a known weight (see `KALICO.md`).

## Opt-in chamber/material profiles (`k1os-chamber`)

Default **disabled** for every printer, so K1 SE and open-frame machines do
nothing. When enabled, `chamber_fan` is controlled through the existing
`temperature_fan` target (`SET_TEMPERATURE_FAN_TARGET`), never by fighting
`fan1`. Profiles: PLA, PETG, TPU, ABS, ASA, PA, PC with honest passive K1C
limits (no active chamber heater: roughly 40-50 C is realistic for ABS/ASA at
bed 100 C).

Mainsail macros: `CHAMBER_STATUS`, `CHAMBER_ENABLE [PROFILE=]`,
`CHAMBER_DISABLE`, `CHAMBER_PROFILE NAME=|MATERIAL=`, `CHAMBER_PREPARE`,
`CHAMBER_VENT [TARGET=]`, `CHAMBER_HEAT_SOAK [TARGET=] [TIMEOUT=]`.
SSH: `k1os-chamber status|profiles|profile|enable|disable|vent|help`.
State lives in `/usr/data/k1os/chamber.env`.

When enabled, `_KCHAMBER_START` (inside `CX_ROUGH_G28`) applies the profile
fan policy and selects the profile when the slicer passes
`START_PRINT ... MATERIAL=<material>`; `_KCHAMBER_BEFORE_PRINT` (inside
`CX_PRINT_DRAW_ONE_LINE`) performs the bounded heat-soak wait, bounded on the
Klipper side by a `delayed_gcode` timer as well as by the Moonraker monitor.
`k1os-kalico-config` adds hooks only to unmodified stock macros and leaves
edited macros alone. Hooks are guarded by macro existence so an older slot
sharing `/usr/data` is unaffected. **Hardware check:** default
reported off, `CHAMBER_STATUS` worked, `CHAMBER_ENABLE PROFILE=PLA` changed
`chamber_fan` target 35 -> 30 C and `CHAMBER_DISABLE` restored 35 C; actual
heat-soak/printing is covered by unit tests only.

## Mechanical and vibration diagnostics (`k1os-diagnostics`)

- `DIAG_STATUS` / `DIAG_MESH` macros and `k1os-diag status|mesh` report
  Klipper state, MCU versions/temp, TMC status, input shaper, ADXL presence,
  load-cell probe and bed mesh statistics (range, deviation, high spots,
  profile match), replacing `BED_MESH_CHECK`.
- `k1os-diag analyze <csv...>` / `k1os-diag resonance --axis X --axis Y --yes`
  analyse Klipper resonance CSVs, compare X/Y peaks, suggest rough shaper
  frequencies and write text/JSON/SVG reports under
  `/usr/data/k1os/diagnostics/` (copy with `scp`; the private `k1os` tree is
  not served by nginx). `--calibrate` wraps `SHAPER_CALIBRATE`.
- `resonance` moves the toolhead and refuses without `--yes`, while printing,
  not homed, or when the ADXL345 is missing. It has not been run as a motion
  test on the printer yet; the CSV analyser and mesh/status checks were tested
  on the host and the printer. Reports use only the Python standard library.
- zklippy limitations verified in the binary: `axis_twist_compensation is not
  ported`, and `skew_correction`, `BED_MESH_CHECK`, `save_variables`,
  `gcode_shell_command` and Python Shake&Tune-style extras are unavailable.
  `SHAPER_CALIBRATE` and `TEST_RESONANCES` do work.

## Slicer profile

`profiles/` in the repository holds one Cura 5.14 profile for the Creality K1C:
the printer definition **Creality K1C**, the 0.4 mm nozzle variant, **K1C PLA
0.20 Standard** and an optional installer script. The profile calls the stock
`START_PRINT` / `END_PRINT` macros and does not override pressure advance. It is
not installed on the printer. The settings were field-tested on stock K1C
firmware (and tried on a K1 SE) and sliced in Cura 5.14.1, but have not yet
been printed on K1C-NG. OrcaSlicer and PrusaSlicer presets were removed because
they were never sliced or printed. See [SLICER-PROFILES.md](SLICER-PROFILES.md).

## Safety supervisor (`k1os-safety`)

Runs by default inside Moonraker, polling every second and logging to
`/usr/data/k1os/log/safety.log` (rotated) and the journal. It monitors the
out-of-box sensors only:

- chamber temperature (warn 60 C, critical 70 C; skipped when the sensor is
  absent, e.g. K1 SE), main MCU temperature (warn 75 C, critical 85 C);
- heater overshoot (+15 C warn / +25 C critical sustained 3 s); when the
  heater is commanded off (`power <= 0.05`) and the temperature has not risen
  by at least 1 C above its recent low or is falling, the hold timers reset,
  so the normal `START_PRINT` target drop (225 C -> 140 C for probing) does
  not trigger it while a heater stuck on and still rising is caught;
- heater stuck/undershoot warning (target high, power >= 90 %, no rise);
- bad/missing temperature sensor faults (3 s);
- Klipper disconnect warning after 20 s;
- low-confidence MCU serial error counters.

Warnings log, optionally beep and print a console message. By default the
supervisor only monitors and warns (`critical_action: none`), so a false
critical cannot cancel a print; automatic actions are opt-in after checking
the thresholds over real prints, including ABS. When enabled, `heaters_off`
runs `TURN_OFF_HEATERS` once per episode and waits `heaters_off_fallback_seconds`
(default 3 s) for the queued G-code; if it has not finished and heaters are
still on (or Klipper cannot be queried), the supervisor calls Klippy's direct
`emergency_stop` webhook instead of waiting behind a long macro.
`emergency_stop` is the other opt-in action; `dry_run` logs and announces the
configured action without sending G-code. Overrides persist in
`/usr/data/k1os/safety.env`.
Macros: `SAFETY_STATUS`, `SAFETY_ACK`, `SAFETY_ENABLE`, `SAFETY_DISABLE`,
`FAN_STATUS`, `FAN_HEALTH`. SSH: `k1os-safety status|fans|ack|enable|disable|config|set|unset`.
The 1 Hz poll can miss very fast transients and cannot act if Moonraker/Klipper
is down; check thresholds and use `dry_run` before enabling actions.
**Hardware check:** normal idle supervision, status/JSON, macros, log and CLI
were exercised with no false alerts; forced critical actions were unit-tested,
not triggered on the printer.

### Fan tachometer status (item 7)

Direct fan RPM feedback is **not** possible on the current open firmware and
closed zklippy binary: stock Creality used a proprietary `fan_feedback` host
extra and `fancheck` MCU commands on nozzle MCU `PB4` and main MCU `PC6`; the
open MCU firmware has only generic pulse counters and zklippy has no host
support for either. `FAN_STATUS`/`FAN_HEALTH` report commanded fan outputs and
state this limitation honestly; no RPM is invented. Details, evidence and
future options (port pulse-counter/FanTachometer to zklippy, MCU autonomous
watchdog, external tach hardware) are in [FAN-FEEDBACK.md](FAN-FEEDBACK.md).

## Filament runout sensors

Both printers have two filament switches: `filament_sensor` (mainboard `PC15`) and `filament_sensor_2` (nozzle MCU `PA10`). `k1os-kalico-config` adds `debounce_delay: 1.0` to both when no value is set, preserving user values, so brief electrical glitches do not fire `runout event detected` and pause a healthy print. Both sensors use `pause_on_runout: true` by default (the nozzle sensor pauses on real runout). If the mainboard switch keeps false-triggering, disable only its pause/runout action (`pause_on_runout: false`, remove `runout_gcode`) and leave `filament_sensor_2` active; check/replace the PC15 wiring. See [KALICO.md](KALICO.md#what-the-configuration-conversion-does) and [INSTALL.md](INSTALL.md#first-start-checklist-and-known-first-boot-fixes).

## Building and testing the image locally

The feature rootfs is built from the K1C-NG base rootfs with
`tools/rootfs-overlay.py` and `tools/rootfs-features.manifest` (after
`assemble-rootfs.py` and `rebrand-rootfs.py`), preserving rootfs metadata and
normalizing CRLF from Windows checkouts. Before flashing, the features were
tested on the printer by bind-mounting a staging copy over the package
directories, running the real config-update scripts and restarting
Moonraker/Klipper/nginx; the original configs were then restored.

The final feature image was then written into the inactive slot 2 with
`k1os-update install` while kept slot 1 ran K1C-NG, booted as a trial, checked
(root `/dev/mmcblk0p8`, systemd running with 0 failed units, Moonraker
components and Klipper macros loaded, CLI status/JSON, nginx profiles route,
chamber default-off), kept with `k1os-slot keep`, and confirmed persistent
after a reboot. The image was `k1c-ng-features-7.3.10-rootfs.squashfs`
(52,228,096 bytes, SHA-256
`b87fc32375c57bdc8b68c380d58d3530079fbc68ebd9a31a677496a58932201b`) with the
same Linux 7.3.10 kernel; the previous K1C-NG image in slot 1 remains the
fallback. The full Yocto recipes exist for every package, but a from-source
Yocto build still needs the private zklippy/k1cng-ui build trees.
