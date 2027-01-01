# Kalico and the MCU firmware

K1C-NG prints with zklippy, Kalico's host ported to one Zig binary, and loads open firmware into all three MCUs. Kalico's own Python host, Creality's Klipper and the stock MCU firmware are not part of the image.

## Components

| Part | Source | Notes |
|---|---|---|
| Host | zklippy (GPL source archive attached to releases; build tree private), branch `main` | zklippy: Kalico's host ported to Zig module by module, with the same G-code, the same messages to the MCUs and the same Moonraker API, in one binary instead of Python. Built by the image with `-Dk1 -Doptimize=ReleaseFast` |
| Kalico | [pellcorp/kalico](https://github.com/pellcorp/kalico), branch `nov2026` | Kalico with the K1 additions: strain gauge probe (`load_cell_probe`, `hx711s`), MCU bootloader entry. zklippy is its port; the image takes Kalico's example configs and docs from it (`kalico-common`), not its Python host |
| MCU firmware | pinned open MCU firmware tree recorded in `meta-creality-k1/recipes-printer/k1-mcu-firmware/k1-mcu-firmware_git.bb`, branch `feat/nov2026`: pellcorp's `nov2026` plus twelve commits | Creality's GD32 port, built with the `gcc-arm-none-eabi` toolchain from meta-arm, with the header the Creality bootloader expects. The MCU firmware tree puts the scheduler back to upstream (a timer that is already late shuts the MCU down; Creality's port moved it 2 µs ahead and carried on), drops the port's debug counters and links with GCC 13 |
| Flashing | `k1os-mcu-update` (own) | Talks to the Creality serial bootloader on all three ports at once right after boot, writes a firmware only when the version differs, then starts the application |
| Configuration | `k1os-kalico-config` (own) | Converts the stock `printer.cfg` once on the first start, backup next to it as `config.creality-<date>` |

MCUs: mainboard GD32F303xE (`/dev/ttyS7`, 921600 baud since the firmware of version 223: `/usr/share/k1os/mcu_baud.cfg`, included from printer.cfg by k1os-kalico-config, overrides the stock 230400 and gives zklippy 230400 as `fallback_baud` for an older firmware that runs until the next power-on), nozzle GD32F303xB (`/dev/ttyS1`), bed leveling GD32E230x8 (`/dev/ttyS9`), both at 230400 baud. Why 921600: with phase correction a print needs 20-25 KB/s to the main MCU, more than 230400 baud (23 KB/s) carries; 921600 is exact on both ends (the X2000 divides 24 MHz by 26, the GD32F303 60 MHz by 65).

Firmware updates happen only on a cold start: the bootloader waits about 15 s after power-on, and a running Klipper cannot be sent into it. After a plain reboot the MCUs keep the firmware they have and `k1os-mcu-update` logs them as skipped; it knows a reboot by the kernel's line about the SoC's last reset (`reset status RSR=… power-on` after a power-on; a restart and the watchdog read differently) and then probes each port for about 2 s instead of 20 s, so the boot does not wait for bootloaders that cannot answer. The bed MCU keeps streaming sensor frames after the host is gone, so its port is never quiet; the probe takes only a plausible version string as a bootloader answer.

## The host: zklippy

`klipper.service` runs `/usr/share/klipper/zklippy` with `printer.cfg`, `klippy.log` and Moonraker's socket, as Kalico's host was run. It runs as a real-time task (`SCHED_FIFO` 20), above every other process and below the kernel's interrupt threads, locks its memory at start (`zklippy: memory locked (mlockall)` in `klippy.log`) and reads the G-code a megabyte ahead in a thread of its own, so that writes to the eMMC do not stall it. zklippy reports `/usr/share/klipper` as `klipper_path`: Moonraker serves Klipper's example configs and docs from there, as with Kalico.

Kalico's Python host is not in the image. The way back to it is the other slot or version 0.7.0.

## What the configuration conversion does

- Removes `prtouch_v2`, `custom_macro`, `fan_feedback` and Creality's EEPROM module `bl24c16f` with `[mcu rpi]`, the Linux host MCU that only the EEPROM used. K1C-NG runs no host MCU.
- Switches the Z endstop to `probe:z_virtual_endstop`.
- Adds `debounce_delay: 1.0` to the two stock filament switches (`filament_sensor` on mainboard `PC15` and `filament_sensor_2` on nozzle MCU `PA10`) when no `debounce_delay` is set. A short electrical glitch on `PC15` otherwise fires `Filament Sensor filament_sensor: runout event detected` while filament is loaded and pauses the print (sometimes at 0% during `START_PRINT`). Existing user values are preserved. If `PC15` keeps false-triggering for more than a second, set `pause_on_runout: false` and remove `runout_gcode` for `filament_sensor` while keeping `filament_sensor_2` active, and inspect/replace the switch wiring.
- Includes `k1os_kalico.cfg` with the probe, the mesh, replacements for Creality's commands (`CX_PRINT_LEVELING_CALIBRATION`, `CX_PRINT_DRAW_ONE_LINE`, `PRTOUCH_READY`, …), the timelapse macros and the Twitch macros.
- Seeds the `SAVE_CONFIG` block with values measured on one K1 unless stock already has them: `[load_cell_probe]` counts_per_gram 116.7 (no reference tare) and `[input_shaper]` X ei 42.2 Hz, Y mzv 53.2 Hz. A fresh conversion writes `.k1os-tare-pending`; `k1os-boot-fix` then measures this printer's unloaded load cells with `LOAD_CELL_CALIBRATE TARE=true SAVE=true` once Klipper/Moonraker are ready and saves `reference_tare_counts` before the first homing. Existing printers keep their saved tare.
- On every start, rewrites a load cell tare saved as one number into one value per strain gauge, which Kalico `nov2026` requires (`reference_tare_counts has 1 values, expected 4` otherwise). The sum is divided evenly, so the total stays the same; `LOAD_CELL_CALIBRATE` replaces the shares with measured ones. The file from before the change is kept as `printer.cfg.single-tare`. An image with the older Kalico cannot read the new form: before switching back to one, copy that file over `printer.cfg`.

## Calibration

1. **Load cell:** a fresh v1.7.6+ install is zeroed automatically by `k1os-boot-fix` before its first homing (check with `LOAD_CELL_READ`; the bed must be empty). A printer converted by an older release may still carry the reference-K1 tare; if homing stops with `current absolute force ... exceeds force_safety_limit before probing`, run `LOAD_CELL_CALIBRATE TARE=true SAVE=true` then `SAVE_CONFIG` in Mainsail with the bed empty and printer idle: that measures this printer's unloaded readings, saves `reference_tare_counts` and restarts Klipper. For accurate force/trigger calibration, run `LOAD_CELL_DIAGNOSTIC`, then `LOAD_CELL_CALIBRATE` with a weight of about 6 kg: `TARE`, `CALIBRATE GRAMS=6000`, `ACCEPT`, `SAVE_CONFIG`. The values live in the `#*#` block of `printer.cfg`, not in `k1os_kalico.cfg`.
2. **Probe and mesh:** `G28`, `PROBE_ACCURACY`, set the probe `z_offset`, `BED_MESH_CALIBRATE`. The probe runs at 3 mm/s, the same as the Z homing speed, so homing and the mesh share one reference.
3. **Input shaper:** `SHAPER_CALIBRATE AXIS=X` and `AXIS=Y` work on the printer: zklippy has Kalico's frequency analysis without numpy, so the fit runs in the host's memory. Save the result with `SAVE_CONFIG` (or the Calibrate page). For raw data and graphs, record and analyze instead:

```
G28
TEST_RESONANCES AXIS=X OUTPUT=raw_data NAME=my_x
TEST_RESONANCES AXIS=Y OUTPUT=raw_data NAME=my_y
```

```bash
# on the printer: analyze the CSVs in /tmp, write text/JSON/SVG reports
k1os-diag analyze /tmp/*.csv --output /usr/data/k1os/diagnostics
# or from a computer: copy the CSVs and use tools/shaper-fit.sh
```

`k1os-diag` also provides `status`, `mesh` and (with explicit `--yes`) a
`resonance` runner that performs the sweeps and graphs. Generated reports
(text, JSON and SVG) are written under `/usr/data/k1os/diagnostics/` on the
printer (copy them with `scp`; the private `k1os` data tree is not served by
nginx). `DIAG_STATUS` and
`DIAG_MESH` in Mainsail print a summary without moving the printer. The
`axis_twist_compensation`, `skew_correction`, `BED_MESH_CHECK`, `save_variables`
and Python-extra modules are not available in zklippy; `k1os-diag mesh` covers
the mesh checks.

4. **Phase correction:** after the input shaper, with the printer idle: `G28`, then `PHASE_CORRECTION_CALIBRATE`. It moves X and Y one motor at a time at about ten speeds between 36 and 324 mm/s (motor speed) around the centre at Z10 and records the toolhead's accelerometer: about 12 minutes. It ends with a summary per motor ("in-run estimate -97 %": the measured error before and after) and saves `phase_correction/profile.json` next to `printer.cfg`; the correction is on from then on. `PHASE_CORRECTION_STATUS` shows the tables, `PHASE_CORRECTION_DISABLE` / `_ENABLE` switch them, `PHASE_CORRECTION_CLEAR` forgets them. A change of a driver's run current or microsteps turns it off until the next calibration. With the correction on, zklippy needs about twice the CPU in a print (about a quarter of one core on the K1).

## Fans

| Name | Function |
|---|---|
| `fan0` | Part cooling (nozzle board) |
| `fan1` | Chamber fan with the filter (rear) |
| `fan2` | Auxiliary side fan |
| mainboard fan | Pin PB2 of the main MCU, in `[multi_pin heater_fans]` together with the hotend fan: it runs while the nozzle is above 40 °C |

`M106 P<n>` maps 1:1, so OrcaSlicer's auxiliary fan `P2` is right; the exhaust `P3` is routed to `fan1`. The `output_pin` sliders in Mainsail send raw PWM: `fan1` spins from about 50/255, `fan2` from about 180/255.

### Fan speed

There is none in current K1C-NG images: K1C-NG knows what a fan was told to do, not whether it turns. **A hotend or mainboard fan that stops is not noticed by itself**, and `rpm` in the status of `heater_fan hotend_fan` is always empty.

The wiring is there. Creality's configuration names two tachometer inputs, the same on the K1, K1C, K1 SE and K1 Max:

| Fan | Tachometer input |
|---|---|
| hotend fan | `nozzle_mcu:PB4` |
| mainboard fan | `PC6` of the main MCU |

Stock reads them with its own module `fan_feedback` and the MCU commands `config_fancheck` and `query_fancheck`; neither zklippy nor the open MCU firmware has those. The MCU firmware does have Klipper's pulse counter (`CONFIG_WANT_PULSE_COUNTER=y` on all three boards), so what is missing is the host's half: `pulse_counter` and the fan tachometer in zklippy. One `heater_fan` switches both fans and has room for one tachometer, so the mainboard fan would need a section of its own as well. None of this has been tried on a printer.

Do not add these to `printer.cfg`:

- `tachometer_pin`: zklippy refuses it in any fan section ("is not supported") and Klipper does not start.
- `[fan_feedback]` from stock: zklippy has no such module. The conversion of a stock configuration removes it.

## Known behaviour

- Steps go out three seconds ahead. Kalico `nov2026` generates steps only 0.45 to 0.70 s ahead of the MCU's clock; a stall of its main thread longer than that ends the print with `MCU shutdown: Timer too close`, and on the K1's two slow CPUs stalls of 0.6 to 2.1 s were recorded. K1C-NG patches it to plan 4 s of moves and send steps 3.00 to 3.25 s ahead. A pause, a cancel or a change of the speed factor therefore takes effect about two seconds later than on stock Kalico; `M112` stops at once.
- The bed strain gauges measure only on demand. Kalico `nov2026` reads the four HX711 at 80 samples per second around the clock, which on the K1 was more than half of the 13.8 % of a CPU that an idle Klipper used. K1C-NG patches it to measure during a tare, a probe, a homing move, a calibration or while an API client reads `load_cell/dump_force`, and for 5 s after; idle Klipper then uses 3.3 %. The first tare after a pause takes 2 s longer (the gauges warm up), the timestamps of the samples are anchored at the first sample after a start (they were 29 ms late otherwise, 0.09 mm at the probing speed), and `printer.load_cell_probe.force_g` and the other force values exist only while the sensor measures; `LOAD_CELL_READ` works at any time.
- A connect leaves Klipper's count of invalid bytes at zero. On every connect Kalico `nov2026` holds the port at 115200 baud for 150 ms (a sequence that takes an AVR programmer out of its mode), and a microcontroller that was not reset, as after a reboot of the host, goes on sending its reports at 230400 baud meanwhile. What arrived just before the rate went back stayed in the buffer, and the session skipped it together with the report after it: `bytes_invalid` of the main MCU read 14 to 21 after about one connect in forty, and after one in four on a host as busy as during a boot. K1C-NG patches Kalico to read the port until the line is quiet before the session starts: 0 of 400 connects had such bytes then. A connect takes 3.5 ms longer.
- After a warm restart from stock into K1C-NG the main MCU can stay in shutdown and Kalico reports "Can not update MCU 'mcu' config as it is shutdown". Since v1.7.6 `k1os-boot-fix` detects that specific boot error and sends `FIRMWARE_RESTART` automatically (up to two attempts); other Klipper errors are left alone. It does not happen on a normal start or between two K1C-NG slots.
- Going back to stock: stock reflashes its own MCU firmware on the next cold start.
- Licensing: Kalico and the firmware are GPL-3.0. The pellcorp/creality repository (installer, configuration fragments, `mcu_util.py`) has no license, so nothing is taken from it; the flasher and the configuration conversion are K1C-NG's own.
