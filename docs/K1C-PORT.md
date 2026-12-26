# K1C Next Gen: K1C port notes and probe findings

Status: **upgraded and rebranded (2026-12-26).** The K1C now boots
**K1C-NG OS (Linux 7.3.10)** from kept slot 1 (`p5`/`p7`); stock 1.3.5.22 is
preserved as the fallback in slot 2 (`p6`/`p8`). This document preserves the
original K1 vs K1C probe findings, the safety/debug/recovery plan, and the
completed upgrade/rebrand record. See the Upgrade result section below and
[TODO.md](../TODO.md).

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
  the first kernel test can use the K1 DTS/compatible strings. **Confirmed by
  the successful 7.3.10 boot on the K1C** (2026-12-26).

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
   p10 remain unbacked up; p10 holds stock user data and is large. p5/p7 were
   overwritten on the first test and their stock backups are kept (old stock
   slot 1 was 4.4.94 kernel + rootfs 1.3.3.46).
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

GitHub Actions workflows were used to build and check the exact recipe pin
with Ubuntu's `mipsel-linux-gnu-gcc` and the same config gates as
`linux-x2000_7.3.bb`, then **removed from the fork** (no Actions spend). The
downloaded artifacts are kept locally.

- Run `51980061074` (commit `87764f5`) succeeded in 7m33s with 0 compiler
  warnings: initial 7.3.10 `uzImage.bin` (SHA-256 `17ae80f7...`) and modules
  without CDC-NCM.
- Run `51983055428` added `k1c-extra.cfg` (`CONFIG_USB_NET_CDC_NCM=m`,
  `CONFIG_USB_NET_CDCETHER=m`) and succeeded with all recipe config gates:
  - `xImage-k1c-nextgen-7.3.10` / `uzImage.bin`: 5,349,152 bytes, U-Boot
    header magic `0x27051956`, load/entry `0x80f00000`, image name
    `Linux-7.3.10`, payload 5,349,088 bytes, SHA-256
    `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b`.
  - modules in `lib/modules/7.3.10/`: `mii`, `usbnet`, `cdc_ether`, `cdc_ncm`,
    `r8153_ecm`, `ax88179_178a`, `brcmutil`, `brcmfmac`, `brcmfmac-bca`,
    `brcmfmac-wcc`, `brcmfmac-cyw`.
  - kernel config SHA-256
    `590121ba9cfb27207a4c148c0980491420e2bf1e4418f882b39aa33dfee1c10e`.

The upstream image job in that workflow failed its own self-check because the
old `/boot/xImage-6.18.66` was still in the release rootfs; the kernel job and
artifacts were good, and the local rootfs assembly handles removing old kernel
and modules explicitly.

## Upgrade result (2026-12-26)

### Installed system

- **Slot 1 (`p5`/`p7`), kept**: K1C-NG OS 1.6.3 (helix) on Linux 7.3.10.
  - p5 kernel: `xImage-k1c-nextgen-7.3.10`, SHA-256 `77030236...`, padded MD5
    `9771eb8160eaab8ceba85117969f6929`.
  - p7 rootfs: `k1c-ng-7.3.10-rootfs.squashfs`, 52,436,992 bytes, SHA-256
    `16baf44cccf3d9537bbb3afd8efd66bbc5334801940f3fa2faffd889b83ba5a4`,
    padded MD5 `1c27f40015f56973a94607e2ffcd1a8e`.
  - p1 marker `ota:kernel`; `k1os-slot status`: running/next `ota:kernel`,
    `keep: yes`.
- **Slot 2 (`p6`/`p8`)**: stock 1.3.5.22, kernel 4.4.94 untouched as fallback;
  trial-boot fallback was verified before keep (reboot returned to stock slot
  2, marker `ota:kernel2`).
- Local image build: Datel OS v1.6.3 release rootfs (SHA-256 `ab338173...`) +
  7.3.10 kernel/modules via `tools/assemble-rootfs.py`, then rebranded via
  `tools/rebrand-rootfs.py` before flashing slot 1 from stock slot 2. An
  earlier un-rebranded 7.3.10 image also passed 23/23 checks.

### Evidence

- SSH up ~26-41 s after reboot; `uname -a`: `Linux K1C-NG 7.3.10 #1 SMP PREEMPT
  Thu Jan 1 00:00:00 UTC 1970 mips GNU/Linux` (hostname is now `K1C-NG`), root
  `/dev/mmcblk0p7`; 2 CPUs at 912 MHz, ~106-112 MiB available, zram swap.
- `systemctl is-system-running` = `running`, 0 failed units; Klipper
  (Kalico/zklippy `zklippy-gb4d6d495`), Moonraker, `k1cng-ui`, `k1os-camera`,
  nginx, Wi-Fi and zram active.
- Both networks came up automatically: Ethernet RTL8156 via `cdc_ncm` as
  `enu1u2c2`, Wi-Fi via `brcmfmac` as `wlan0`.
- All three MCUs flashed once by `k1os-mcu-update` and are up to date on later
  boots: main `mcu0_224_000` (921600 baud), nozzle `noz0_228_000` and
  bed/leveling `bed0_223_000` (230400 baud). Klipper reports `bytes_invalid=0`.
- K1C stock Klipper config conversion ran once (backup in
  `/usr/data/k1os/printer_data/config.creality-*`) and preserved K1C values
  (`rotation_distance: 40` X/Y, 8 Z, 6.9 extruder).
- Camera captures changing ~64 KiB snapshots; Mainsail serves the page; the
  touchscreen UI connects to Moonraker (`k1cng-ui.log`).
- `tools/release-test-checks.py 1.6.3 7 ota:kernel2` on the final trial boot:
  **CHECKS 23 passed, 0 failed**.
- `k1os-slot keep` applied; a further reboot stayed on kept slot 1 with
  Klipper ready and all core services active.

### K1C-NG rebrand

The OS and web UI were renamed from Datel OS to **K1C-NG**:

- distro `DISTRO_NAME`/hostname `K1C-NG`, `HOME_URL`
  `https://github.com/peva3/K1C-Next-Gen`; `/etc/os-release` shows
  `NAME="K1C-NG"`, `PRETTY_NAME="K1C-NG 1.6.3 (helix)"`.
- branding package `recipes-core/k1c-ng-branding`: SSH MOTD, prompt, issue,
  `/usr/lib/k1c-ng/*`, `/usr/share/k1c-ng/theme/*`, `/etc/profile.d/k1c-ng.sh`.
- Mainsail theme files replaced (and existing `.theme` migrated on first boot
  if it still had the old shipped logo); printer name in Moonraker DB is
  `K1C-NG` via new `seed_name` step and marker `name-seeded-k1c-ng`.
- touch UI binary/service/script renamed to `k1cng-ui` (`/usr/bin/k1cng-ui`,
  `/usr/libexec/k1cng-ui/k1cng-ui-vt`, `k1cng-ui.service`); its embedded
  visible strings were patched in place from Datel OS to K1C-NG and lowercase
  identifiers to `k1cng-ui`. `k1os-camera` overlay string and `k1os-metrics`
  (`k1cng_*` Prometheus names, `k1cng_os_info`) updated too.
- all user-visible `Datel OS` service descriptions, Klipper/Moonraker console
  messages, macro descriptions and config comments updated; upstream license
  comments/source URLs preserved where required. Migration-only match strings
  for `Datel`/`Datel OS` remain in `datadir-setup` and `seed-webcam` so old
  shipped defaults can be detected, and internal `k1os` identifiers/data paths
  were kept for compatibility.
- in-UI updater now checks `peva3/K1C-Next-Gen` for `k1c-ng-{tag}-*` assets;
  no release exists there yet, so update checks report a GitHub error until one
  is published.

## Remaining checks / limitations

- No print has been run. K1C Klipper config, motion/probe parameters and open
  MCU firmware (`noz0_228_000`/`bed0_223_000`/`mcu0_224_000`) communicate
  cleanly, but validate controlled motion/heat/probe behavior before printing.
- Physical recovery readiness is still to be drilled: mask-ROM BOOT+RESET
  (`a108:eaef`) with `tools/usbboot/usbboot.py`, and serial J1 UART capture at
  115200 (ttyS2).
- 7.3.10 upstream known issues to watch across boots: USB controller soft
  reset hang (~1/45 boots; would affect camera/Ethernet on that boot), CPU
  capped at 912 MHz, no CPU hotplug/suspend, 2-4 spurious interrupts per boot.
- Full from-source Yocto build still requires access to the private
  `zklippy`/`k1-datel-ui` repositories; current image is assembled from the
  Datel OS 1.6.3 release rootfs plus our kernel/modules and rebrand.
- p9/p10 were not backed up; p10 is large user data. Stock OTA images remain
  on `/usr/data/creality/upgrade`.
- GitHub Actions were removed from the fork to avoid billing; future builds
  must be local or elsewhere.
