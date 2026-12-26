# K1C Next Gen TODO

Fork of [Datel OS](https://github.com/datel-os/datel-os) for the Creality K1C.
Current milestone: **K1C running K1C-NG OS on Linux 7.3.10 from kept slot 1,
with stock 1.3.5.22 untouched in slot 2, and the OS/web UI rebranded to K1C-NG.**

Last updated: 2026-12-26

## Status snapshot

- Fork: `peva3/K1C-Next-Gen` (public fork of `datel-os/datel-os`).
- Printer: K1C (2023), board `CR4CU220812S12`, X2000, stock fallback 1.3.5.22.
  **Now running K1C-NG OS 1.6.3 (helix) with Linux 7.3.10 from slot 1**
  (`p5`/`p7`), kept (`k1os-slot keep`, p1 marker `ota:kernel`, root
  `/dev/mmcblk0p7`). Stock 1.3.5.22 remains untouched in slot 2 (`p6`/`p8`).
- Key hardware finding: K1C stock FDT is byte-identical to Datel's K1 reference
  DTB (`hardware/k1-stock.dtb`); pinmux, GPIO consumers, vendor module params,
  and SoC peripherals match the K1. K1C differences are model config and
  userspace (Klipper config, MCU firmware versions, board data, slot 2
  booting).
- Kernel bump: recipe moved from `linux-x2000_6.18.bb` (6.18.66) to
  `linux-x2000_7.3.bb` (7.3.10, `datel-os/k1-linux` SRCREV
  `259bd3bf660f5e5d85326658b4ecf74f28131b31`); machine prefers `7.3%`.
  Added `k1c-extra.cfg` enabling `CONFIG_USB_NET_CDC_NCM=m` (and
  `CONFIG_USB_NET_CDCETHER=m`) for the K1C Ethernet adapter.
- GitHub Actions workflows were removed from the fork on request (no Actions
  spend); the successful kernel build artifact was downloaded before removal
  and is kept in the private workdir.
- Branding: OS, prompt/MOTD, systemd descriptions, Klipper/Mainsail messages,
  Mainsail theme/printer name, touchscreen binary and shipped userland now say
  **K1C-NG** (see branding section below).

## Phase 0 - Fork and repo setup

- [x] Fork `datel-os/datel-os` to public `peva3/K1C-Next-Gen`.
- [x] Clone fork locally as `K1C Next Gen`; configure local git author.
- [x] Add K1C probe report (`docs/K1C-PORT.md`) and this TODO.
- [x] Start notes on recovery/debug plan in K1C-PORT.md.
- [x] Confirmed kernel CI green before removing workflows (runs `51980061074`
      and `51983055428`); deleted `.github/workflows/kernel-7.3.yml` and
      `.github/workflows/release.yml` in commit `0379bec`; no workflows remain.

## Phase 1 - K1C probe and inventory (read-only)

- [x] Record stock identity: firmware 1.3.5.22, kernel 4.4.94, board S12,
      RAM 214,048 kB, X2000, cmdline, `lcm_id=3`.
- [x] Save/compare `/sys/firmware/fdt` against `hardware/k1-stock.dtb`
      (identical SHA-256).
- [x] Compare pinmux, GPIO, module parameters, platform devices, I2C/USB/SDIO,
      framebuffer/backlight/LEDs/touch, MCU UARTs against upstream `hardware/`.
- [x] Compare K1 vs K1C stock Klipper configs (`printer.cfg`, params, MCU
      firmware versions, config directory variants).
- [x] Check eMMC partition layout and current slot: p1 marker `ota:kernel2`,
      p5/p6 both stock 4.4.94 kernels, p7/p8 both SquashFS, p9 overlay, p10
      `/usr/data`; stock OTA images 1.3.3.46 and 1.3.5.22 present.
- [x] Recorded old stock slot 1 contents before overwrite: p5 kernel 4.4.94;
      p7 rootfs `/etc/ota_info` version 1.3.3.46 (backed up).
- [ ] Capture clean early-boot dmesg (without cdc_ncm spam) for the record.
- [x] Store sanitized probe summary/artifacts in repo (no serial/MAC/IP/private
      paths); keep raw logs local/private.
- [ ] Check live stock services/overlay state that affect restore expectations
      (camera/MJPEG/Moonraker/USB Ethernet changes live in p9/p10; K1C-NG uses
      `/usr/data/k1os` only).

## Phase 2 - Backups and recovery readiness

- [x] Write/run local-only backup script for this slot-2 K1C: backed up p1..p8
      (624 MiB total) over Ethernet; MD5 matched the printer for every
      partition. Copies kept off-printer (private workdir; not committed).
- [x] Backups include both stock slots: p5/p6 kernels, p7/p8 rootfs, p1..p4
      metadata/RTOS partitions. p9/p10 were not backed up (p10 is large user
      data).
- [x] Added `tools/usbboot/usbboot.py` (marker swap/inspection/recovery helper
      port; selftest and marker logic tested against backup p1). **Physical
      mask-ROM BOOT+RESET enumeration (`a108:eaef`) has not been tested yet.**
- [x] Document exact p1 marker meanings and slot swap/fallback: `ota:kernel2`
      -> slot 2 stock; `ota:kernel` -> slot 1 K1C-NG. The `k1os-slot` tool and
      provided flash script handle this; stock slot 2 remains the fallback.
- [ ] Serial console: USB-UART 3.3 V on J1 (GND/RX/TX), 115200 8N1, ttyS2;
      verify physical access/capture before relying on it.
- [x] Failure/recovery documentation added in `docs/K1C-PORT.md`.
- [x] Keep stock slot 2 untouched on first flash; targeted slot 1 (`SLOT=1`,
      p5/p7) and used trial boot. Verified trial fallback: rebooting before
      keep returned to stock slot 2 (kernel 4.4.94, root p8, marker
      `ota:kernel2`).
- [ ] Decide whether to try the open bootloader later (not needed for this
      upgrade; stock SPL has no boot counter).

## Phase 3 - Kernel 7.3.10 and testable rootfs

- [x] Compare upstream `datel-os/k1-linux` main 7.3.10 against pinned 6.18.66:
      DTS identical; `k1_defconfig` diff small (DRM_FBDEV_OVERALLOC=200, logo
      options, BOOTPARAM_SOFTLOCKUP_PANIC=1).
- [x] Move recipe to `meta-creality-k1/recipes-kernel/linux/linux-x2000_7.3.bb`;
      set `LINUX_VERSION = "7.3.10"`, `SRCREV =
      259bd3bf660f5e5d85326658b4ecf74f28131b31`.
- [x] Set machine `PREFERRED_VERSION_linux-x2000 = "7.3%"`.
- [x] Verify `COPYING` md5 still matches `LIC_FILES_CHKSUM`.
- [x] Update active docs (`README.md`, `docs/DEVELOPMENT.md`,
      `docs/LICENSES.md`, `docs/README.md`, release note template) to 7.3.
- [x] Build 7.3.10 kernel with CI (run `51980061074` and `51983055428`):
      compiler `mipsel-linux-gnu-gcc` 12.4.0, 0 warnings, 0 errors, all recipe
      config gates passed, plus `CONFIG_USB_NET_CDC_NCM=m` and
      `CONFIG_USB_NET_CDCETHER=m`. Modules include `mii`, `usbnet`,
      `cdc_ether`, `cdc_ncm`, `r8153_ecm`, `ax88179_178a`, `brcmutil`,
      `brcmfmac`, `brcmfmac-bca`, `brcmfmac-wcc`, `brcmfmac-cyw`.
- [x] Solved local testable rootfs without private `zklippy`/`datel-ui` repos:
      Datel OS 1.6.3 release rootfs + Linux 7.3.10 modules/kernel assembled
      locally with PySquashfsImage + `sqfstar` (`tools/assemble-rootfs.py`),
      then rebranded with `tools/rebrand-rootfs.py`. Full Yocto build still
      needs private repos for a from-source image.
- [x] Booted 7.3.10 on K1C, verified userspace compatibility:
      - `cfg80211`/`brcmfmac` loads, Wi-Fi stays up (BCM43430/1, wl0
        7.45.98.118); `regulatory.db` built in.
      - USB video class + dwc2 camera streams MJPEG snapshots (two frames
        captured, live changing); WebRTC path present.
      - DRM/fbdev panel/backlight/touch initialized (`/dev/fb0`,
        `ingenic-x2000-dpu`, input event devices); k1cng-ui connects to
        Moonraker and displays.
      - Helix codec, UARTs, watchdog, pstore/ramoops, zram, GPIO/I2C chardev,
        Klipper/Moonraker systemd services all healthy; 0 failed units.
      - Ethernet RTL8156 uses `cdc_ncm` automatically (interface `enu1u2c2`).

## Phase 4 - Upgrade and rebrand results (completed 2026-12-26)

### Flashed image (slot 1, kept)

| Item | Value |
|---|---|
| Kernel | `xImage-k1c-nextgen-7.3.10`, 5,349,152 B, SHA-256 `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b` |
| Kernel on eMMC | p5 padded MD5 `9771eb8160eaab8ceba85117969f6929`; U-Boot `Linux-7.3.10`, load/entry `0x80f00000` |
| Rootfs (final K1C-NG) | `k1c-ng-7.3.10-rootfs.squashfs`, 52,436,992 B, SHA-256 `16baf44cccf3d9537bbb3afd8efd66bbc5334801940f3fa2faffd889b83ba5a4`, padded MD5 `1c27f40015f56973a94607e2ffcd1a8e` |
| Rootfs base | Datel OS v1.6.3 release rootfs SHA-256 `ab3381734c35398fc33ded854df75d9e8a255c1af97a8764537e04b4061d5eee` + 7.3.10 modules + K1C-NG rebrand |
| Kernel config | SHA-256 `590121ba9cfb27207a4c148c0980491420e2bf1e4418f882b39aa33dfee1c10e` |
| Stock fallback | slot 2 p6/p8 untouched (1.3.5.22, kernel 4.4.94) |

An earlier un-rebranded 7.3.10 rootfs (`k1c-nextgen-7.3.10-rootfs.squashfs`,
SHA-256 `e4bf3fbd58f53010749dffae7cb2ee5d595764a42510c4ed75b6f37b7410fdcc`)
was also flashed and passed 23/23 checks before the K1C-NG rebuild replaced it.

### Boot and sanity evidence

- Trial boot of slot 1 succeeded (~26-41 s to SSH): kernel `7.3.10 #1 SMP
  PREEMPT Thu Jan 1 00:00:00 UTC 1970 mips GNU/Linux`, root `/dev/mmcblk0p7`,
  CPU 912 MHz, 2 CPUs, ~106-112 MiB available memory, zram swap.
- `systemd` state `running`, 0 failed units; active: `k1cng-ui`, `klipper`,
  `moonraker`, `k1os-camera`, `nginx`, `k1os-wifi`, `k1os-zram-swap`, etc.
- MCU update ran and flashed all three MCUs successfully to open firmware:
  main `mcu0_224_000` (921600 baud), nozzle `noz0_228_000` and bed/leveling
  `bed0_223_000` (230400 baud); boot log reports all three up to date after
  cold/warm reboots.
- Klipper (Kalico/zklippy `zklippy-gb4d6d495`) ready with `bytes_invalid=0`;
  print state standby; K1C config conversion preserved `rotation_distance: 40`
  for X/Y, 8 for Z, 6.9 for extruder; K1C-specific motion/probe/macros kept.
- Camera snapshots ~64 KiB and changing; Mainsail served; `k1os-camera`
  active; metrics component loaded.
- Upstream `tools/release-test-checks.py 1.6.3 7 ota:kernel2`: **23 passed,
  0 failed** on the final trial boot (slot, os-release, trial, systemd,
  kernel untainted, memory, Klipper/Moonraker, 3 MCUs, G-code checks, clean
  klippy log, mlock, camera frames, Mainsail).
- Trial fallback verified before keep: reboot without keep returned to stock
  slot 2 (`4.4.94`, root p8, marker `ota:kernel2`).
- `k1os-slot keep` applied; reboot confirmed persistent kept slot 1
  (`running: ota:kernel`, `next: ota:kernel`, `keep: yes`, marker
  `ota:kernel`) with Klipper ready and all core units active.

### K1C-NG rebranding

- Distro/machine: `DISTRO_NAME = "K1C-NG"`, hostname `K1C-NG`,
  `HOME_URL = "https://github.com/peva3/K1C-Next-Gen"`.
- Branding package renamed to `recipes-core/k1c-ng-branding`; installs
  `/usr/lib/k1c-ng/{prompt.sh,motd/10-k1c-ng,motd/20-k1c-ng}`,
  `/etc/profile.d/k1c-ng.sh`, `/usr/share/k1c-ng/theme/` with new K1C-NG logo
  and favicons. MOTD, prompt, `/etc/issue*`, `/etc/os-release` all show
  K1C-NG; SSH banner/hostname verified.
- Touchscreen binary/unit/script renamed to `/usr/bin/k1cng-ui`,
  `/usr/libexec/k1cng-ui/k1cng-ui-vt`, `k1cng-ui.service`; embedded
  "Datel OS" strings patched in place to "K1C-NG" (same-length binary patch)
  and lower-case `datel-ui` identifiers to `k1cng-ui`; unit active and
  connected to Moonraker (`k1cng-ui.log`), old unit inactive.
- `k1os-camera` overlay string and `k1os-metrics` metric prefix/help updated:
  Prometheus metrics are now `k1cng_*` (`k1cng_os_info`). `metrics.zig` source
  updated to match, tests updated.
- All k1os systemd unit/timer descriptions, Klipper macro/console messages,
  Moonraker component messages/descriptions, cfg descriptions, twitch example,
  sshd/moonraker config comments updated to K1C-NG where user-visible.
- Mainsail: theme files at `/usr/share/k1c-ng/theme` and the existing
  `/usr/data/k1os/printer_data/config/.theme` updated (old shipped Datel
  theme detected and replaced); printer name in Mainsail DB migrated from
  `Datel` to `K1C-NG` via new `seed_name` step and
  `k1os-seed-webcam.service` condition/marker `name-seeded-k1c-ng`.
- Tool result: `k1os-update` / `k1os_update` now target
  `peva3/K1C-Next-Gen` and `k1c-ng-{tag}-{xImage,rootfs.squashfs}` assets;
  no release with those assets is published yet, so in-UI update checks show
  a GitHub error until a release is created.
- Internal/technical names intentionally kept for compatibility: `k1os`
  paths/services/data dir `/usr/data/k1os`, `k1os/ui` config path, upstream
  Datel source/license URLs and git repos, and migration match strings
  (`Datel OS` / `Datel`) in `datadir-setup`/`seed-webcam` used to detect old
  defaults. `tools/release.sh`/site still describe upstream release flow and
  need adapting when publishing K1C-NG releases.

## Phase 5 - Remaining work / follow-ups

- [ ] Publish a K1C-NG release (and adapt `tools/release.sh`/docs) so the
      in-UI updater has `k1c-ng-{tag}-xImage` and `-rootfs.squashfs` assets.
- [ ] Do not run a print until motion/config differences are reviewed; run
      controlled motion/heat/probe checks first. K1C config conversion and all
      three open MCU firmwares are working, but no print has been attempted.
- [ ] Test physical mask-ROM recovery flow (BOOT+RESET, `a108:eaef` on PC,
      `tools/usbboot/usbboot.py` marker swap) and serial J1 console access.
- [ ] Capture a clean early-boot dmesg and review for 7.3.10 known issues
      (USB controller soft reset hangs ~1/45 boots, CPU capped 912 MHz, no CPU
      hotplug/suspend, 2-4 spurious interrupts per boot). Monitor boot
      reliability over several cold/warm boots.
- [ ] Back up p9/p10 selectively if needed for stock restore expectations.
- [ ] Optionally carry K1C Klipper config defaults directly in the image /
      conversion path rather than relying on stock config seeding.
- [ ] Review generated docs/site branding for K1C-NG where appropriate while
      preserving upstream attribution.
- [x] Research X2000 floating-point errors at 1200 MHz: documented that this
      is a hardware timing/voltage/thermal marginality of the XBurst2 FPU on a
      fixed 0.9 V rail, reproduced on our K1C (1 wrong result in 34,174 warm
      two-thread rounds at 1200 MHz; clock restored and verified at 912 MHz),
      cross-checked stock K1C/Kalico and NebulaOS X2000 data, and added
      `docs/FPU-CLOCK-RESEARCH.md`. No safe software-only 1200 MHz workaround
      found; keep 912 MHz (or consider 864 MHz for extra margin).
- [ ] Update this TODO after every milestone.

## Open risks / questions

- Stock K1C originally booted from slot 2; this printer has now been migrated
  to kept slot 1 with stock slot 2 as fallback. Never overwrite the running
  slot; stock SPL has no boot counter, so a pre-systemd hang still requires
  mask-ROM USB recovery (not physically tested yet).
- K1C MCU firmware versions and Klipper config differ from K1; kernel boot and
  communication are verified, print-readiness is not.
- Full from-source Yocto image build still needs private `zklippy` /
  `k1-datel-ui` repos; current image is a locally assembled/rebranded rootfs
  based on the Datel OS 1.6.3 release plus Linux 7.3.10 kernel/modules.
- 7.3.10 upstream known issues (from k1-linux README): USB controller soft
  reset hangs ~1/45 boots, CPU capped at 912 MHz (FP errors above), no CPU
  hotplug/suspend, 2-4 spurious interrupts per boot. Verify whether any affect
  K1C over time.
- GitHub Actions removed from fork; do not re-add workflows if avoiding
  Actions charges.
