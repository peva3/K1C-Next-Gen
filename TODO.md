# K1C Next Gen TODO

Fork of [Datel OS](https://github.com/datel-os/datel-os) for the Creality K1C.
Current milestone: **probe the working K1C, make the fork track Linux 7.3.10,
and document K1C differences + debug/recovery before touching the eMMC.**

Last updated: 2026-12-26

## Status snapshot

- Fork: `peva3/K1C-Next-Gen` (public fork of `datel-os/datel-os`).
- Working printer: K1C (2023), board `CR4CU220812S12`, stock firmware 1.3.5.22,
  kernel `4.4.94`, **currently booting slot 2 (`mmcblk0p8`, p1 marker
  `ota:kernel2`)**. No eMMC writes attempted yet.
- Key finding: K1C stock FDT is byte-identical to Datel's K1 reference DTB
  (`hardware/k1-stock.dtb`); pinmux, GPIO consumers, vendor module params, and
  SoC peripherals match the K1. K1C differences found so far are model config
  and userspace (K1C Klipper config/MCU firmware versions, board data, slot 2
  running).
- Kernel bump in fork: recipe moved from `linux-x2000_6.18.bb` (6.18.66) to
  `linux-x2000_7.3.bb` (7.3.10, `datel-os/k1-linux`
  SRCREV `259bd3bf660f5e5d85326658b4ecf74f28131b31`); machine prefers `7.3%`.
  GitHub Actions kernel CI is green: `uzImage.bin` + modules build with every
  Datel OS recipe config gate satisfied (run 51980061074, 7m33s, 0 warnings).

## Phase 0 - Fork and repo setup

- [x] Fork `datel-os/datel-os` to public `peva3/K1C-Next-Gen`.
- [x] Clone fork locally as `K1C Next Gen`; configure local git author.
- [x] Add K1C probe report (`docs/K1C-PORT.md`) and this TODO.
- [x] Start notes on recovery/debug plan in K1C-PORT.md.
- [x] Push initial fork commits and confirm GitHub Actions pass (kernel CI run
      51980061074 green; only K1C Next Gen's kernel workflow runs on this fork).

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
- [ ] Record p5/p7 (old stock slot) version/contents before any overwrite.
- [ ] Capture clean early-boot dmesg (without cdc_ncm spam) for the record.
- [ ] Store sanitized probe summary/artifacts in repo (no serial/MAC/IP/private
      paths); keep raw logs local/private.
- [ ] Check live stock services/overlay state that affect restore expectations
      (camera/mjpg/Moonraker/USB Ethernet changes live in p9/p10; Datel uses
      `/usr/data/k1os` only).

## Phase 2 - Backups and recovery readiness (MUST finish before first write)

- [x] Write a local-only backup script for this slot-2 K1C: back up p1..p8
      (p1,p2,p3,p4,p5,p6,p7,p8; optionally p9 and p10 selectively) over SSH
      using the working Ethernet/Wi-Fi address; verify MD5 per partition.
- [x] Run the backup and store copies safely off-printer; record hashes
      privately. Backups p1..p8 completed (624 MiB total, ~5 MiB/s over the
      working Ethernet link) in the private workdir `backups/k1c-stock-2026-12-26/`.
- [x] Verify eMMC backup size and MD5: every partition matched the printer's
      `md5sum`; running slot 2 (p6/p8) untouched. Note: p9/p10 not backed up
      yet (stock overlay/user data; p10 is mostly large user data).
- [ ] Confirm mask-ROM recovery path: locate BOOT+RESET micro-USB procedure for
      K1C S12, verify `a108:eaef` enumeration from a computer, and test
      `uboot`/`usbboot` tooling readiness without writing the eMMC.
- [ ] Document exact p1 marker swap command/fallback: current `ota:kernel2` ->
      slot 2 stock; `ota:kernel` -> slot 1 test. Keep both directions.
- [ ] Serial console plan: USB-UART 3.3 V on J1 (GND/RX/TX), 115200 8N1,
      capture SPL/U-Boot/kernel logs; verify access before flashing if possible.
- [ ] Document what to do for each failure: no serial output, U-Boot prompt,
      kernel panic, systemd start but no network, display dead, MCU shutdown.
- [ ] Keep stock slot 2 untouched on the first test flash; target slot 1
      (`SLOT=1`, p5/p7) and use trial boot carefully.
- [ ] Decide whether to try the open bootloader later (not needed first; stock
      SPL has no boot counter).

## Phase 3 - Fork kernel upgrade to Linux 7.3.10 (current focus)

- [x] Compare upstream `datel-os/k1-linux` main 7.3.10 against pinned 6.18.66:
      DTS identical; k1_defconfig diff small (DRM_FBDEV_OVERALLOC=200, logo
      options, BOOTPARAM_SOFTLOCKUP_PANIC=1).
- [x] Move recipe to `meta-creality-k1/recipes-kernel/linux/linux-x2000_7.3.bb`;
      set `LINUX_VERSION = "7.3.10"`, `SRCREV =
      259bd3bf660f5e5d85326658b4ecf74f28131b31`.
- [x] Set machine `PREFERRED_VERSION_linux-x2000 = "7.3%"`.
- [x] Verify `COPYING` md5 still matches `LIC_FILES_CHKSUM`
      (`6bc538ed5bd9a7fc9398086aedcd7e46`).
- [x] Update active docs (`README.md`, `docs/DEVELOPMENT.md`,
      `docs/LICENSES.md`, `docs/README.md`, release note template) to 7.3.
- [x] Add GitHub Actions kernel-build CI: checkout fork, clone/pin
      `datel-os/k1-linux` at 7.3.10, install `gcc-mipsel-linux-gnu` + build
      deps, compile `k1_defconfig` `uzImage.bin modules`; verify recipe's config
      gates and `assigned-clock-rates = <912000000>;`, upload xImage/modules as
      CI artifact (not bootable alone; matching rootfs modules needed).
- [x] Run CI and record result: run `51980061074` on commit `87764f5`,
      **success** in 7m33s, compiler `mipsel-linux-gnu-gcc (Ubuntu
      12.4.0-2ubuntu1~24.04) 12.4.0`, 0 compiler warnings, 0 errors.
      - `uzImage.bin` 5,349,152 bytes, U-Boot header magic `0x27051956`, load
        and entry `0x80f00000`, image name `Linux-7.3.10`, size 5,349,088,
        SHA-256 `17ae80f7dde2245fec068976f736e7ddcaddc0b1247ec3a6d9743c7e58c24f96`.
      - modules archive `k1-linux-7.3.10-modules.tar.gz` 238,774 bytes, SHA-256
        `66663e8584fb8b5ffc2d053456891e6b7ddc671f8d75cbdd7bbfad380fb259c9`;
        contains `mii.ko`, `usbnet.ko`, `ax88179_178a.ko`, `brcmutil.ko`,
        `brcmfmac.ko`, `brcmfmac-bca.ko`, `brcmfmac-wcc.ko`, `brcmfmac-cyw.ko`
        under `lib/modules/7.3.10/` (note: `cdc_ncm.ko` is not enabled in the
        K1 defconfig yet; add it later for our RTL8156 adapter).
      - `.config`: `# Linux/mips 7.3.10 Kernel Configuration`,
        `CONFIG_LOCALVERSION=""`, `CONFIG_BRCMFMAC=m`,
        `CONFIG_EXTRA_FIRMWARE`/`_DIR` present.
- [x] Verify recipe's config requirements against 7.3 Kconfig output
      (`MACH_INGENIC_SOC`, `X2000_CREALITY_K1`, `BUILTIN_DTB`, `SQUASHFS_XZ`,
      `BRCMFMAC=m`, `EXTRA_FIRMWARE`, `USB_VIDEO_CLASS`, `K1OS_HELIX`, `ZRAM`,
      `LRU_GEN`, `LRU_GEN_ENABLED`, `SCHEDSTATS`, `GPIO_CDEV`, `I2C_CHARDEV`,
      `LEDS_GPIO`, `PSTORE_RAM`, `PM`, `JZ4740_WDT`, `WATCHDOG_SYSFS`,
      `WATCHDOG_PRETIMEOUT_DEFAULT_GOV_PANIC`) and regulatory.db built-in path:
      all gates passed in CI. Local artifact copy downloaded to the private
      workdir (`k1c-kernel-ci/`).
- [ ] Check Datel OS userspace compatibility with 7.3.10:
      - [ ] `cfg80211`/`brcmfmac` module names/paths and WiFi firmware loading
            (`regulatory.db`, `roamoff=1`).
      - [ ] USB video class + dwc2 isochronous camera behavior.
      - [ ] DRM/fbdev/panel/backlight/touch, Helix codec, UARTs, watchdog,
            pstore/ramoops, zram, GPIO/I2C chardev.
      - [ ] Any 7.3 Kconfig rename/removal affecting Datel recipes/checks.
- [ ] Determine how to produce a testable 7.3 image/rootfs without private
      `datel-os/k1-zklippy` / `datel-os/k1-datel-ui` repos:
      - [ ] Option A: build kernel + modules and pair with an available Datel
            rootfs for smoke boot (module ABI mismatch must be handled).
      - [ ] Option B: build a minimal diagnostic rootfs/initramfs for kernel
            boot validation first (serial/network), then port userland later.
      - [ ] Do not claim a full installable image until this is solved.
- [ ] Bump `DISTRO_VERSION`/notes only when a real image exists.

## Phase 4 - K1C userland/toolhead port (later, after kernel boots)

- [ ] Decide machine naming/compatibles: keep `creality,k1` or add K1C alias
      once DTS confirms no delta.
- [ ] Carry/branch K1C Klipper config defaults (`K1C_CR4CU220812S12*`) into
      Datel's stock-config conversion path; compare converted config against
      stock K1C differences (rotation_distance 40, motion/probe/Qmode values).
- [ ] Review K1C MCU firmware compatibility (nozzle V1.2.0, leveling V1.1.0,
      main S12) with Datel's open MCU firmware; cold-start update behavior.
- [ ] Verify touch (Goodix GT911 + extra tlsc6x node), panel `lcm_id=3`,
      backlight, LEDs/buzzer, fan/PWM behavior on K1C.
- [ ] Verify K1C Ethernet USB chipset support (CDC-NCM, and later driver
      modules) under 7.3; keep the generic runtime approach from the
      `k1c-usb-ethernet` project in mind. Note `k1_defconfig` currently leaves
      `CONFIG_USB_NET_CDC_NCM` unset; enable it (+ its dependencies) and other
      needed USB net modules for our RTL8156 adapter and future adapters.
- [ ] Verify Wi-Fi MAC/regulatory/firmware behavior and 2.4 GHz link.
- [ ] Do not run a print until motion/config differences are reconciled and
      reviewed.

## Phase 5 - Testing, debug and release

- [ ] Smoke boot slot 1 as a trial with stock slot 2 untouched; capture serial,
      pstore, journal, network/Moonraker, camera, display.
- [ ] Trial-boot fallback test: power cycle before keep returns to stock slot 2.
- [ ] Keep (`k1os-slot keep`) only after checks pass; document exact state.
- [ ] Recovery drill: test mask-ROM marker swap path before relying on it.
- [ ] Publish status/notes in repo and report to user with evidence.
- [ ] Update this TODO after every milestone.

## Open risks / questions

- Stock K1C boots from slot 2, while upstream Datel OS docs assume slot 1;
  all flash/recovery commands must be adapted and double-checked.
- Stock SPL has no boot counter; a kernel hang before systemd needs mask-ROM
  USB recovery (USB cable + second computer).
- K1C MCU firmware versions and Klipper config differ from K1; kernel boot
  success is not print-readiness.
- Full Datel OS image build needs private `zklippy` and `datel-ui` sources;
  until access or an alternative is arranged, kernel validation must use CI
  kernel build + a diagnostic/test rootfs or existing rootfs pairing.
- 7.3.10 upstream known issues (from k1-linux README): USB controller soft
  reset hangs ~1/45 boots, CPU capped at 912 MHz (FP errors above), no CPU
  hotplug/suspend, 2-4 spurious interrupts per boot. Verify whether any affect
  K1C.
