# K1 SE compatibility and K1C-NG install report

Date: 2026-12-26

We probed a second printer, a **Creality K1 SE** (`K1 SE;CR4CU220812S12`),
read-only first, then installed K1C-NG v1.7.1 into the inactive slot after
verifying compatibility and backing up the stock eMMC. v1.7.2 adds the
GC9503CV display driver and is installed on the K1 SE as well; see the
verification section below.

## Verdict

- **Core platform: compatible.** The K1 SE runs K1C-NG (Linux 7.3.10) with
  Klipper, Moonraker, Wi-Fi, camera, all three MCUs, G28 homing and the
  touchscreen UI working. Stock 1.3.5.22 stays in slot 2 as the original
  fallback until an A/B update uses that slot.
- **Display/touchscreen: supported from v1.7.2.** The K1 SE uses a
  **GC9503CV 480x800 panel (`lcm_id=1`)**; the v1.7.2 kernel detects
  `lcm_id=1` on the kernel command line and selects the GC9503CV init
  sequence, reset/power timing, 23.22 MHz / 540x860 mode and active-low HSYNC
  flags recovered from Creality's stock `lcd_gc9503cv_ue_480_800.ko` module.
  K1/K1C `lcm_id=3` keeps the ST7701 path unchanged. On our K1 SE the kernel
  reports the GC9503 mode, `k1cng-ui` reaches `ready`, the framebuffer contains
  the rendered UI and the backlight is on. Earlier v1.7.1 images were
  headless on K1 SE.

## Hardware comparison (K1C vs K1 SE)

| Area | K1 SE result | Compatibility |
|---|---|---|
| SoC / RAM | Ingenic X2000, 2x XBurst II V2, 214,048 kB RAM (same as K1C) | works |
| Mainboard | `CR4CU220812S12` (S12) | works |
| Stock DTB | 27,553 B SHA-256 `2abe042e85edd466e3a1368e4d61cac62e2e4645a70e6bc11d35579dc777da00` — byte-identical to K1C and `hardware/k1-stock.dtb` | works (`creality,k1`, `ingenic,x2000`) |
| Stock OS / kernel | 1.3.5.22, kernel `4.4.94 #62` (same BSP build as K1C) | works |
| Partitions | Same layout: p1/p2 1 MiB, p3/p4 4 MiB, p5/p6 8 MiB, p7/p8 300 MiB, p9 100 MiB, p10 `/usr/data`; stock booted slot 2 | works |
| Display | GC9503CV `lcd_gc9503cv_ue_480_800`, `lcm_id=1`; same 3-wire 9-bit SPI GPIOs CS PA02/SCL PC27/SDA PC28, reset PB29, panel power PC21, backlight PC22 | works from v1.7.2 kernel patch (`lcm_id=1` GC9503CV mode/init; tested on our K1 SE) |
| Touch | Goodix GT911 on i2c4 0x14 (same controller as K1C) | event devices present; taps not yet tested |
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
- Fresh-install bug found and fixed: `k1os-seed-webcam.service` failed on a
  brand-new Moonraker database because `seed_name` queried the missing
  `mainsail/general` key and treated the 404 as a failure. `k1os-seed-webcam`
  now treats only that 404 as an empty general record, creates the key with
  `printername = K1C-NG`, and v1.7.2 includes the fix (the workaround on this
  K1 SE was creating `mainsail/general={"printername":"K1C-NG"}` and
  restarting the service).
- Final state: slot 1 kept (`p5`/`p7`, marker `ota:kernel`, `keep: yes`),
  persistent after reboot; OS `K1C-NG 1.7.1 (helix)`, Linux 7.3.10; systemd
  running with 0 failed units; `release-test-checks.py` **23/23 passed** on
  both trial and kept boots (after the seed-webcam workaround); Klipper ready
  in standby, 0 invalid bytes on all MCUs, Klipper log clean on the final boot;
  camera snapshots live; Mainsail served; Wi-Fi up; `DIAG_STATUS`,
  `SAFETY_STATUS` (chamber absent), `CHAMBER_STATUS` (off), `POWERLOSS_STATUS`
  and `FAN_STATUS` respond correctly; `/usr/data` has ~4.5 GB free.

## v1.7.2 display verification

- Kernel change: `0001-drm-panel-sitronix-st7701-add-K1-SE-GC9503CV-panel.patch`
  adds the GC9503CV descriptor (init list from the stock module, reset
  sequence, 480x800 mode at 50 Hz / 23.22 MHz) and selects it at probe time
  when `lcm_id=1` is on the kernel command line. The built kernel is
  Linux 7.3.10 with the same config/ABI as the CI kernel
  (`k1c-ng-v1.7.2-xImage`, SHA-256
  `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e`).
- The new kernel was written into the K1 SE's inactive slot 2 with the v1.7.1
  rootfs as a trial (while kept slot 1 stayed as fallback) and kept after
  verification:
  - `/sys/kernel/debug/dri/0/state` reports
    `mode: "480x800": 50 23220 480 500 520 540 800 820 840 860 0x48 0x6`,
    matching the GC9503CV `lcdc_data` (not the ST7701 21522 kHz/510/844 mode),
    and connector `DPI-1` connected/enabled;
  - `/dev/fb0` and both input event devices exist; backlight brightness is 1;
  - `k1cng-ui` reaches `subscribing -> ready` against Moonraker; the
    framebuffer contains the rendered first-start/trial UI (480x800, 218
    distinct colours sampled) rather than a blank screen;
  - systemd running with 0 failed units, Klipper ready, Moonraker active,
    camera active, all three MCUs communicating.
- v1.7.1's original K1 SE slot 2 stock fallback was overwritten by this
  update; the verified stock p1..p8 backup remains off-printer. The final
  v1.7.2 rootfs was then installed into slot 1 (`p5`/`p7`), trial-booted,
  kept, and rebooted: the K1 SE now runs v1.7.2 from kept slot 1 while slot 2
  keeps the earlier GC9503-test kernel + v1.7.1 rootfs as A/B fallback.
- With v1.7.2 booted, the touchscreen sends G-code: the on-screen
  self-check started `G28`, `BED_MESH_CALIBRATE` and `SHAPER_CALIBRATE` through
  `k1cng-ui`, confirming the GC9503 display and GT911 touch input are usable.
- On one v1.7.2 boot the USB camera enumerated (`a108:2231`, `CCX2F3299`) but
  `uvcvideo` timed out during its probe control (`error -5`), leaving no
  `/dev/video*`. After the self-check finished and the K1 SE was rebooted,
  `/dev/video0` and `/dev/video1` returned, two snapshots were 74,816 and
  75,043 bytes with different hashes, and the G-code/state checks passed. This
  matches the known intermittent dwc2/USB startup issue rather than the
  display change; retest/reboot if the camera does not enumerate on a boot.

## Caveats

- No print or power-loss resume was run on the K1 SE; the touchscreen
  self-check (`G28`, 25-point bed mesh, `SHAPER_CALIBRATE`, extruder PID) was
  started from the GC9503 display, and idle sanity checks passed.
- K1 SE has no enclosure: no chamber thermistor/fan1/fan2/chamber heater; the
  chamber feature stays disabled and safety skips the absent sensor.
- No USB Ethernet dongle is present on this K1 SE; Wi-Fi only.
- The GC9503 display and GT911 touch input are verified by the on-screen
  self-check driving G-code and by the user visually confirming on the
  physical K1 SE that the panel and touch screen work fully; the other five
  stock panel types remain untested.
- To return the K1 SE to stock: restore the p6/p8 backup or use USB mask-ROM
  recovery; stock reflashes its own MCU firmware on a cold start.
