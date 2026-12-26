# K1 SE compatibility and K1C-NG install report

Date: 2026-12-26

We probed a second printer, a **Creality K1 SE** (`K1 SE;CR4CU220812S12`),
read-only first, then installed K1C-NG v1.7.1 into the inactive slot after
verifying compatibility and backing up the stock eMMC.

## Verdict

- **Core platform: compatible.** The K1 SE runs K1C-NG v1.7.1 (Linux 7.3.10)
  from kept slot 1; Klipper, Moonraker, Wi-Fi, camera, all three MCUs, G28
  homing and headless operation work. Stock 1.3.5.22 remains intact in slot 2
  as fallback.
- **Display/touchscreen: not compatible with the current image.** The K1 SE
  uses a **GC9503CV panel (`lcm_id=1`)**, while K1C-NG's kernel/device tree
  only supports the **ST7701 (`lcm_id=3`)** panel of the K1/K1C. The kernel
  has no GC9503 driver or `lcm_id=1` panel node, so the touchscreen is expected
  to stay dark/blank and unusable. Treat the K1 SE as a **headless** K1C-NG
  printer (Mainsail, SSH, OrcaSlicer/Moonraker) until support for that panel is
  added.

## Hardware comparison (K1C vs K1 SE)

| Area | K1 SE result | Compatibility |
|---|---|---|
| SoC / RAM | Ingenic X2000, 2x XBurst II V2, 214,048 kB RAM (same as K1C) | works |
| Mainboard | `CR4CU220812S12` (S12) | works |
| Stock DTB | 27,553 B SHA-256 `2abe042e85edd466e3a1368e4d61cac62e2e4645a70e6bc11d35579dc777da00` — byte-identical to K1C and `hardware/k1-stock.dtb` | works (`creality,k1`, `ingenic,x2000`) |
| Stock OS / kernel | 1.3.5.22, kernel `4.4.94 #62` (same BSP build as K1C) | works |
| Partitions | Same layout: p1/p2 1 MiB, p3/p4 4 MiB, p5/p6 8 MiB, p7/p8 300 MiB, p9 100 MiB, p10 `/usr/data`; stock booted slot 2 | works |
| Display | GC9503CV `lcd_gc9503cv_ue_480_800`, `lcm_id=1`; backlight/power pins differ | **incompatible: no driver in current kernel/DTS** |
| Touch | Goodix GT911 on i2c4 0x14 (same controller; no usable display) | controller present |
| Wi-Fi | AP6212A / CYW43438 SDIO (`wlan0`), 2.4 GHz | works |
| Ethernet | No USB Ethernet dongle present; Wi-Fi only | N/A on this unit (kernel has `cdc_ncm` for RTL8156) |
| Camera | Same CCX2F3299 UVC camera; snapshots live | works |
| Chamber / fans | Open frame: chamber thermistor, `chamber_fan`, `fan1`, `fan2` absent from stock config; part fan + hotend/mainboard fan present | chamber feature off/unavailable safely; safety reports chamber absent |
| MCUs | Same three MCUs/ports/baud: main `gd32f303xe` ttyS7, nozzle `gd32f303xb` ttyS1, leveling `gd32e230x8` ttyS9; firmware `mcu0_224_000`, `noz0_228_000`, `bed0_223_000` after K1C-NG update | works |
| ADXL345 / load cells | Present; same load-cell/ADXL hardware as K1C | works |
| USB storage | A user USB stick was present and left untouched | N/A |

## Stock config finding and staging

The stock Klipper configuration had been modified with community Helper Script
additions (KAMP, improved shapers, `[virtual_pins]`, custom `START_PRINT`).
Those use `virtual_pins`, `gcode_shell_command`, and
`calibrate_shaper_config`, none of which zklippy supports, so copying that
config as-is would break Klipper.

Before the K1C-NG first boot, the clean official Creality
`K1_SE_CR4CU220812S12` config set plus the printer's measured
`SAVE_CONFIG [input_shaper]` values (ei 71.6 Hz X/Y) was staged in
`/usr/data/k1os/printer_data/config/`; the stock config tree was backed up and
left untouched for fallback. The K1C-NG converter then produced a config that
preserved the K1 SE values: `rotation_distance` X/Y 40, Z 8, extruder 6.9;
X/Y/Z max 229/227/255; CoreXY; max velocity 600; max Z velocity 10; nozzle
max 320 °C; bed max 115 °C; chamber/fan1/fan2 absent; `START_PRINT` active.

## Backup, install and verification

- Stock eMMC p1..p8 backed up read-only over SSH before any write; every
  partition's size and MD5 matched the printer (private off-printer copy, not
  committed). Stock p6/p8 (slot 2) were re-verified byte-identical to the
  backup after installation.
- Published **v1.7.1** assets verified by SHA-256
  (`k1c-ng-v1.7.1-xImage` SHA-256
  `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b`;
  `k1c-ng-v1.7.1-rootfs.squashfs` SHA-256
  `97a82b1f664841f7dcd3828576502534a822d5f8cb0231bf1e57836fc6d1856e`).
- Stock ran slot 2, so **slot 1** (`p5`/`p7`) was written with
  `tools/flash-slot2.sh` (`SLOT=1`, `IDLE=1`), read-back verified, and booted
  as a trial. All three MCUs were flashed to the K1C-NG open firmware on the
  first boot; a subsequent boot reported them up to date.
- Load-cell tare: the v1.7.1 seed values from the reference K1 read
  **25,279.9 g** of fake force on this K1 SE (far above the 2000 g safety
  limit). With the bed confirmed empty, `LOAD_CELL_ZERO` saved
  `reference_tare_counts = -169480, -130497, -285001, -676823` (read-back
  **-0.1 g**, and **6.3 g** after the kept reboot). Controlled `G28` homing
  succeeded on both the trial and kept boots (`homed_axes: xyz`), with all MCUs
  at `bytes_invalid=0`.
- Fresh-install bug found: `k1os-seed-webcam.service` failed on a brand-new
  Moonraker database because `seed_name` queried the missing
  `mainsail/general` key and timed out on a 404. Cameras were registered, but
  systemd reported one failed unit. Creating
  `mainsail/general={"printername":"K1C-NG"}` and restarting the service
  cleared it; this needs a proper fix in `k1os-seed-webcam` for future fresh
  installs.
- Final state: slot 1 kept (`p5`/`p7`, marker `ota:kernel`, `keep: yes`),
  persistent after reboot; OS `K1C-NG 1.7.1 (helix)`, Linux 7.3.10; systemd
  running with 0 failed units; `release-test-checks.py` **23/23 passed** on
  both trial and kept boots (after the seed-webcam workaround); Klipper ready
  in standby, 0 invalid bytes on all MCUs, Klipper log clean on the final boot;
  camera snapshots live; Mainsail served; Wi-Fi up; `DIAG_STATUS`,
  `SAFETY_STATUS` (chamber absent), `CHAMBER_STATUS` (off), `POWERLOSS_STATUS`
  and `FAN_STATUS` respond correctly; `/usr/data` has ~4.5 GB free.

## Caveats

- The K1 SE physical screen and touchscreen UI are expected to be dark/unusable;
  this was not physically observed over SSH, but the kernel has no GC9503
  (`lcm_id=1`) support. Headless operation is verified.
- No print, heating, bed mesh, resonance motion, power-loss resume or safety
  cutout test was run on the K1 SE; only G28 homing and ambient/idle sanity
  checks.
- Stock fallback slot 2 was verified byte-identical to backup but not booted.
- No USB Ethernet dongle was attached; Wi-Fi only on this K1 SE.
- To return the K1 SE to stock: `k1os-slot release` on K1C-NG, then reboot (or
  use the USB mask-ROM marker swap if a future trial slot hangs before systemd).
  Stock reflashes its own MCU firmware on a cold start.
