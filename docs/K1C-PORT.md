# K1C Next Gen: K1C port notes and probe findings

Status: **probe and kernel-bump phase; nothing has been written to the K1C
eMMC by this fork yet.** This document records what differs between the
reference Creality K1 (Datel OS) and our K1C, what carries over unchanged, and
how we will debug or recover if a test kernel does not boot.

## Executive summary

- The K1C's stock live device tree (`/sys/firmware/fdt`, 27,553 bytes,
  SHA-256 `2abe042e85edd466e3a1368e4d61cac62e2e4645a70e6bc11d35579dc777da00`)
  is **byte-for-byte identical** to Datel OS's reference K1 stock DTB
  (`hardware/k1-stock.dtb`). The mainboard is reported as
  `CR4CU220812S12` (S12), the same board revision as the reference K1.
- Live pinmux, GPIO use, vendor module parameters, I2C/USB/display/touch/Wi-Fi
  devices, and peripheral addresses match the K1 reference. The only live
  GPIO differences are the K1C's GT911/tlsc6x touch reset and interrupt lines
  (PA0/PA3) showing up as claimed GPIOs and one MSC clock level.
- The differences found so far are **model configuration and userspace**, not
  SoC/mainboard/device-tree hardware:
  - the running stock firmware is 1.3.5.22 and currently runs from **slot 2**
    (`mmcblk0p8`, marker `ota:kernel2`) rather than slot 1;
  - Klipper's K1C config (`printer.cfg` v2.0.6) differs from K1's v1.0.27 in
    extruder/X/Y rotation distance (40 vs 72), motion/limit and probing
    parameters, touch-probe/nozzle-clear coordinates, fan/Qmode macro details,
    and toolhead MCU firmware versions. The mainboard MCU reports board
    `CR4CU220812S12`; all three MCUs use the same UARTs and 230400 baud on the
    K1C stock config;
  - the stock Klipper config set includes dedicated `K1C_CR4CU220812S12*`
    directories alongside the K1, K1 SE, and K1 Max configs.
- Therefore the K1 kernel port is a strong starting point for the K1C, and
  the first kernel test can use the K1 DTS/compatible strings. This is a
  hypothesis from probe evidence, not yet a boot result on K1C.

## Probe method and artifacts

All probes on the K1C were read-only:

- parsed `/proc/cpuinfo`, `/proc/iomem`, `/proc/interrupts`,
  `/proc/modules`, `/proc/cmdline`, `/proc/device-tree`, `/sys/firmware/fdt`,
  `/sys/kernel/debug/gpio`, `pinctrl-pinmux`, `pinctrl-pinconf`, module
  parameters under `/sys/module/*/parameters`, `i2cdetect`, network/USB/SDIO
  sysfs, framebuffer and LED/backlight sysfs, and the stock OTA/config files;
- inspected raw eMMC partitions with `dd if=/dev/mmcblk0pN` (no writes):
  p1 marker reads `ota:kernel2`; p5 and p6 both begin with U-Boot image magic
  `27 05 19 56` and contain `Linux-4.4.94`; p7 and p8 both begin with
  SquashFS magic `hsqs`;
- compared against the upstream Datel OS reference files under `hardware/`
  and the upstream datasheet/notes in `docs/HARDWARE.md` and
  `docs/BOOTLOADER.md`.

Sensitive identifiers (serial numbers, MAC addresses, local network addresses,
full probe logs) are intentionally not committed here. Raw private probe
artifacts are kept outside the public repository; the sanitized comparison
summary is below.

## K1 vs K1C comparison

### Identical / carried over from K1

| Area | Probe result |
|---|---|
| SoC and RAM | Ingenic X2000 (`ingenic,x2000`), 2x XBurst II, 214,048 kB Linux RAM, same `mem=` layout |
| Stock DTB | `/sys/firmware/fdt` SHA-256 equals `hardware/k1-stock.dtb` exactly |
| Boot args | `console=ttyS2,115200n8`, `mem=256M@0x0 mem=0M@0x30000000`, `lcm_id=3`, `init=/linuxrc`, `root=/dev/mmcblk0p8 ... squashfs ro` |
| Board revision | p2 device data reports board `CR4CU220812S12` (S12), same as reference K1 S12 |
| Pinmux/GPIO | active pinmux lines match; same panel/backlight/Wi-Fi/SDIO/I2C/audio consumers; K1C additionally claims touch GPIOs PA0/PA3 |
| Display/touch | ST7701 9-bit SPI panel with `lcm_id=3`; Goodix GT911 at i2c4 0x14 (K1C also loads tlsc6x driver for 0x2e); same reset/IRQ and backlight pins/params |
| Wi-Fi/BT | AP6212A / CYW43438-class SDIO Wi-Fi on msc1, same vendor driver/params; same firmware blob family on stock |
| Camera/USB | USB hub + UVC camera behind the same dwc2 OTG controller; same addresses and consumer topology |
| Storage | 8 GB eMMC `mmcblk0` with same partition layout: p1 marker, p2 device data, p3/p4 RTOS, p5/p6 8 MiB kernel slots, p7/p8 300 MiB rootfs slots, p9 overlay, p10 `/usr/data` |
| eMMC contents | p5 and p6 both hold stock 4.4.94 `xImage`-style U-Boot kernels; p7 and p8 both hold SquashFS stock root filesystems; p9 is stock ext4 overlay; p10 is ext4 `/usr/data` |
| Devices/addresses | X2000 platform addresses match: CGU 0x10000000, OST 0x12000000, INTC 0x12300000, MSC 0x13450000, OTG 0x13500000, Helix 0x13200000, PWM 0x134c0000, etc. |
| Klipper MCU hosts | main MCU on ttyS7, nozzle on ttyS1, leveling on ttyS9, all 230400 baud; stock K1C config uses `[mcu rpi]` host MCU and `bl24c16f` on rpi i2c.2 |
| Datel OS kernel compatibility | K1 7.3.10 uses the same board compatible `creality,k1`, `ingenic,x2000`; no K1C-specific DTS change is indicated by the probe |

### K1C-specific differences found

| Area | K1 reference (upstream Datel OS) | Our K1C |
|---|---|---|
| Running stock slot | slot 1 normally (`ota:kernel1`); first Datel install targets slot 2 | **slot 2** (`ota:kernel2`, root `p8`); first Datel test must target slot 1 (`p5`/`p7`) |
| Stock firmware | 1.3.x (reference tested 1.3.3.46 etc.) | 1.3.5.22 (previous OTA image 1.3.3.46 is also on `/usr/data/creality/upgrade`) |
| Board data | S11/S12 reference; one printer verified | S12 (`CR4CU220812S12`), matches reference S12 |
| Klipper `printer.cfg` | K1 v1.0.27: X/Y/extruder `rotation_distance: 72` | K1C v2.0.6: X/Y/extruder `rotation_distance: 40` |
| Klipper motion | K1 values: X homing 36, Y max 226, max_velocity 800, max_z_velocity 20, SGTHRS 65 | K1C: X homing 30, Y max 227, max_velocity 600, max_z_velocity 10, SGTHRS 75 |
| Klipper probe/macros | K1 values | K1C adds/changes: `noz_ex_com` 0.06 vs 0.05, `tilt_corr_dis` 0, `tri_min_hold` 2500 vs 2000, clear-nozzle coordinates/quick-clear, Qmode saves/restores fans and whitespace edits |
| MCU firmware versions | K1: nozzle V1.0.0, leveling V1.0.0 | K1C: nozzle V1.2.0, leveling V1.1.0, main board reports S12 |
| Stock Klipper config set | K1 configs | includes `K1C_CR4CU220812S12`, `K1C_CR4CU220812S12_1`, `K1C_CR4CU220812S12_noz0_200_G30` alongside K1/K1 SE/K1 Max |
| Panel/touch GPIO ownership | K1 module set | K1C additionally loads/claims GT911 reset PA0 and IRQ PA3; same ST7701 `lcm_id=3` |
| `/etc/ota_info` | `ota_board_name=CR4CU220812S11` (package name) | same `CR4CU220812S11` OTA package name; p2 board is S12 |

The K1C's stock rootfs and userland are Creality's Buildroot 2020.02.1 system
with the K1C Klipper configs; Datel OS's userland will need a K1C config
seed/copy path when it starts handling the MCU firmware and printer config in
a later phase. That is deliberately not part of the first kernel-only step.

## Why slot 2 matters for the first flash

Upstream Datel OS's `tools/flash-slot2.sh` and docs assume stock runs from
slot 1, so the first install goes to slot 2. Our printer reports
`/proc/cmdline` `root=/dev/mmcblk0p8` and p1 marker `ota:kernel2`, so slot 2
is the **running** stock system. To test Datel OS on this K1C we must instead
write its kernel and rootfs into **slot 1** (`p5` and `p7`), then point the
marker at `ota:kernel`. Never write the running slot (`p6`/`p8` here until we
actually boot slot 1, after which slot 2 becomes the stock fallback).

Both stock slots currently contain stock software: p5/p7 look like the older
stock slot and p6/p8 are the running 1.3.5.22. That means overwriting p5/p7
removes the old stock copy, but the running 1.3.5.22 stays intact in p6/p8 as
the fallback. Back up all of p1..p8 before any write; the stock OTA images for
1.3.3.46 and 1.3.5.22 are also present on `/usr/data/creality/upgrade`.

## Safety and recovery plan (do not skip)

1. **Back up eMMC before any write.** On this printer running slot 2, capture
   at least p1..p8 (≈624 MB total; p1/p2 are tiny, p3/p4 4 MB each, p5/p6 8 MB
   each, p7/p8 300 MB each). Optionally capture p9 and p10 later; p10 is large
   (most is user data) and can be backed up selectively. Read over SSH with
   `dd if=/dev/mmcblk0pN bs=1M` and verify MD5 against `md5sum` on the printer.
   Datel's upstream backup list assumes slot 1; our slot-2 list is p1,p2,p3,
   p4,p5,p6,p7,p8 (and p9/p10 if desired).
   **Status: p1..p8 backup is complete (2026-12-26), read over the working
   Ethernet link and MD5-verified against the printer. The copies are kept
   off-printer in the private workdir, not in this public repository.** p9 and
   p10 remain unbacked up; p10 holds stock user data and is large. Keep p5/p7
   backups too because we will overwrite them on the first test.
2. **First test writes only slot 1 (p5/p7)**, leaving stock 1.3.5.22 in slot 2
   (p6/p8). Keep the marker-swap command ready to switch p1 between
   `ota:kernel` (slot 1) and `ota:kernel2` (slot 2).
3. **Trial boot protects from systemd onward.** With stock SPL there is no
   boot counter. Datel OS's trial service writes the fallback marker back to
   slot 2 before mounting filesystems; if the kernel/rootfs fails after the
   first services start (or after a power cycle), stock slot 2 should boot
   again. A kernel that hangs before the first service **will not** fall back
   by itself — that is the exact case the USB mask-ROM path is for.
4. **USB mask-ROM recovery (the "dead printer" insurance).** On the K1C
   mainboard there is a micro-USB port and BOOT/RESET buttons on the top edge.
   Holding BOOT while connecting/resetting exposes the Ingenic mask-ROM USB
   device (`a108:eaef`). Use the Ingenic USB boot tool (`tools/usbboot` here,
   upstream repo `ballaswag/ingenic-usbboot`, or the Datel OS tool) from a
   computer to load U-Boot over USB and swap the p1 marker (`--swap-ota` /
   equivalent), or read/write partitions. This was used once on an S12 board
   to recover from a bad first 6.18 kernel. Keep a second computer and USB
   cable ready, and test that the mask-ROM USB device enumerates before
   flashing anything.
5. **Serial console.** The mainboard's J1 header exposes UART2 at 115200
   (`console=ttyS2,115200n8` on kernel command line; PD30/PD31 on the SoC,
   board supplies 3.3 V; use a USB-UART adapter at 3.3 V). Connect GND/RX/TX
   (do not connect VCC unless sure) to see SPL/U-Boot/kernel logs and early
   boot failures. Even if network and display are dead, serial tells us where
   it stopped. Kernel `CONFIG_CMDLINE` also includes `earlycon`.
6. **Keep debug logs readable.** `CONFIG_PSTORE_RAM` is built in (ramoops)
   and Datel OS keeps a kernel log across restart; `docs/DIAGNOSTICS.md`
   describes the watchdog, journal across reboot, health line and flight
   recorder. Also note our stock USB Ethernet `cdc_ncm` module floods dmesg;
   on stock, filter it or grab early dmesg right after boot. On a test kernel
   use serial/pstore/network logs instead.
7. **Do not rely on the open bootloader yet.** Upstream has an open U-Boot
   branch with a boot counter, but it is not installed on our K1C and is only
   tested on one printer. Keep the stock SPL untouched for now.
8. **First boot expectations.** The Datel OS rootfs for 7.3.10 must carry
   matching kernel modules (`brcmfmac` etc.) and regulatory.db built in. After
   a cold start (MCU firmware reflashes only on cold start; verify K1C MCU
   firmware behavior separately), Datel's stock-config conversion/K1C tools
   are a later milestone; for a kernel-only smoke test, serial/netboot or a
   rootfs with K1C-compatible configs is needed before declaring success.

## Kernel 7.3.10 build check (CI)

GitHub Actions workflow `.github/workflows/kernel-7.3.yml` builds the exact
recipe pin with Ubuntu's `mipsel-linux-gnu-gcc` and applies the same config
gates as `linux-x2000_7.3.bb`. Run `51980061074` (commit `87764f5`) succeeded
in 7m33s with 0 compiler warnings:

- `uzImage.bin`: 5,349,152 bytes, U-Boot header magic `0x27051956`, load and
  entry `0x80f00000`, image name `Linux-7.3.10`, payload 5,349,088 bytes,
  SHA-256 `17ae80f7dde2245fec068976f736e7ddcaddc0b1247ec3a6d9743c7e58c24f96`;
- modules in `lib/modules/7.3.10/`: `mii`, `usbnet`, `ax88179_178a`,
  `brcmutil`, `brcmfmac`, `brcmfmac-bca`, `brcmfmac-wcc`, `brcmfmac-cyw`
  (archive SHA-256 `66663e8584fb8b5ffc2d053456891e6b7ddc671f8d75cbdd7bbfad380fb259c9`).
  `cdc_ncm` is not in the current K1 defconfig and must be enabled later for
  CDC-NCM Ethernet adapters such as our RTL8156.

This proves the kernel tree compiles and satisfies Datel OS's configuration
requirements; it is not a booted image or a full rootfs. The CI artifacts are
kept in the private workdir for inspection only.

## What is still unknown / next checks

- No K1C-specific DTS delta was found, but the K1 DTS has only been booted on
  K1 hardware by upstream. First test kernel must be treated as a trial.
- K1C panel `lcm_id=3` matches upstream's supported panel; touch/extra
  tlsc6x node and any K1C touch differences remain to verify.
- K1C MCU firmware versions differ (nozzle V1.2.0, leveling V1.1.0) and
  rotation distances differ; do not run a print on a test image until the
  K1/K1C config differences above are reconciled and reviewed.
- Ethernet/camera services currently running on stock live in stock's
  `/overlay` (p9) and `/usr/data`; Datel OS does not mount p9 and writes only
  under `/usr/data/k1os`, so stock-only modifications are not carried into a
  test image.
- Check p5/p7 stock versions and record before overwriting; we have p1..p8
  backups planned.
