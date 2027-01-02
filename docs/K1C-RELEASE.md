# K1C-NG release build record

K1C-NG is released from **[peva3/K1C-Next-Gen](https://github.com/peva3/K1C-Next-Gen)**. There are no GitHub Actions workflows in this repository; releases are built locally and published manually with `gh`. For the general release policy and asset naming, see [RELEASE.md](RELEASE.md).

## Beta release v1.8.0-beta1 (Linux 7.4.0)

As of **v1.8.0-beta1** (Linux 7.4.0, pre-release), the assets are listed in
[RELEASE-NOTES-v1.8.0-beta1.md](RELEASE-NOTES-v1.8.0-beta1.md). The kernel is
the Linux 7.4.0 merge of `datel-os/datel-linux` main (7.3.11 + K1 support) and
v7.4, pinned in `linux-x2000_7.4.bb` at `peva3/datel-linux` branch
`feat/linux-7.4` commit `95538ea176a8a68d3da8393433638deba92ad6ab` (upstream
pull request #48). Validated on a K1C; K1 SE was not tested on 7.4 yet.
The previous stable release v1.7.7 remains available in the other slot and on
GitHub. The kernel recipe change adds no layer patches; `linux-x2000_7.3.bb`
stays as the stable 7.3.11 recipe.

## Current stable release

As of **v1.7.7** (Linux 7.3.10):

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.7-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.7-rootfs.squashfs` | 52,170,752 B | `ab4d15c9e5dd89403381af41f1058d5cf6fddbb4c3cb33710399c0debc5623ab` |
| `SHA256SUMS` | 183 B | `3e794197fa016d12a42e2e15c090bf359250e6cec1c44c6be43344f712955be8` |
| `k1c-ng-v1.7.7-release.zip` | 57,524,098 B | `05388f8a238e26807555b0120c462d545e38b37eff89f79fadda4d003fd6a06e` |

The v1.7.7 rootfs reports `K1C-NG 1.7.7 (helix)` and carries the review-fix
backport (warnings-only safety default and target-lowering fix, opt-in
powerloss with safe resume, chamber material selection/soak timer, diagnostics
worker-thread analysis, atomic Moonraker metadata rewrite, fsck bitmask/mount
ordering, usbboot re-enumeration, Cura-only repository profiles and corrected
CFS/FPU/fan docs). The kernel is unchanged from
v1.7.2/v1.7.3/v1.7.5/v1.7.6 and supports K1C (`lcm_id=3`, ST7701) and
K1 SE (`lcm_id=1`, GC9503CV) at runtime. Release URL:
<https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.7>. GPL source
archives are attached as `k1c-ng-v1.7.7-zklippy-src.tar.gz` and
`k1c-ng-v1.7.7-k1cng-ui-src.tar.gz` (same contents/hashes as v1.7.5/v1.7.6).
Static/rootfs verification passed; hardware trial boot was pending when built
because both printers were offline.

## What goes into a release

- `k1c-ng-vX.Y.Z-xImage` — kernel image for the inactive slot (`p5`/`p6`). Built from the recipe pin (v1.8.0-beta1 uses the beta Linux 7.4.0 kernel from `peva3/datel-linux` `feat/linux-7.4`; stable v1.7.7 uses Linux 7.3.10/7.3.11) plus `k1c-extra.cfg`; module ABI matches the modules in the rootfs.
- `k1c-ng-vX.Y.Z-rootfs.squashfs` — K1C-NG root filesystem with Klipper/Kalico (`zklippy`), open MCU firmware payload, Mainsail/Moonraker, `k1cng-ui`, camera/stream/Helix, profiles and the `k1os-*` features. Read-only SquashFS for `p7`/`p8`; the shared writable data lives on `p10`.
- `SHA256SUMS` — checksums for the updater (`k1os_update` downloads these names).
- `k1c-ng-vX.Y.Z-release.zip` — xImage, rootfs, `SHA256SUMS`, `README-INSTALL.md`, `tools/flash-slot2.sh`, `tools/usbboot/README.md`, `tools/usbboot/usbboot.py`.
- Source archives for the GPL-3.0 binaries whose build trees are private: `k1c-ng-vX.Y.Z-zklippy-src.tar.gz` and `k1c-ng-vX.Y.Z-k1cng-ui-src.tar.gz` (roll forward the same archives on patch releases where the binaries are unchanged).

Never include the stock bootloader (SPL/U-Boot), RTOS `zero.bin`, or anything for `mmcblk0p9` in a release.

## Local rootfs build (no Yocto environment required)

The base for the current image series is a verified K1C-NG 1.6.3 rootfs SquashFS (`ab3381734c35398fc33ded854df75d9e8a255c1af97a8764537e04b4061d5eee` for `base-1.6.3-rootfs.squashfs`) plus the kernel and modules built from the recipe pin. The v1.8.0-beta1 images use Linux 7.4.0 beta (`95538ea176a8a68d3da8393433638deba92ad6ab` on `feat/linux-7.4`, upstream PR #48); the stable v1.7.7 images use Linux 7.3.10, and `linux-x2000_7.3.bb` keeps Linux 7.3.11 from `datel-os/datel-linux` (`2e1c37fb4c78e48bca26937a3c99505066d2051b`, K1 SE panel included upstream).

```sh
# 1. Replace the base 6.18.66 kernel/modules with the recipe-pin kernel and modules
python tools/assemble-rootfs.py \
  --rootfs-in base-1.6.3-rootfs.squashfs \
  --modules k1-linux-7.3.10-modules.tar.gz \
  --kernel xImage-k1c-nextgen-7.3.10 \
  --kernel-version 7.3.10 \
  --output k1c-nextgen-7.3.10-rootfs.squashfs \
  --sqfstar sqfstar

# 2. Stamp DISTRO_VERSION/CODENAME and K1C-NG branding
python tools/rebrand-rootfs.py \
  --rootfs-in k1c-nextgen-7.3.10-rootfs.squashfs \
  --output release-build/k1c-ng-rebrand.squashfs \
  --tar-out release-build/rebrand.tar \
  --sqfstar sqfstar --repo .

# 3. Overlay all feature recipes, docs, configs, nginx/Moonraker/Klipper files and patches
python tools/rootfs-overlay.py \
  --rootfs-in release-build/k1c-ng-rebrand.squashfs \
  --output release-build/k1c-ng-vX.Y.Z-rootfs.squashfs \
  --tar-out release-build/overlay.tar \
  --sqfstar sqfstar --repo . --manifest tools/rootfs-features.manifest
```

`sqfstar` (from squashfs-tools with xz support) and GNU `patch` must be in `PATH`. `rootfs-overlay.py` applies the Moonraker `file_manager.py` patch from `tools/rootfs-features.manifest`, adds the feature files, fixes CRLF text files and preserves rootfs metadata; its result is checked with PySquashfsImage (`/usr/lib/os-release`, `/etc/issue`, safety/CLI files, nginx timeout values, patched Moonraker file, profiles).

## Package and verify

```sh
mkdir -p release-vX.Y.Z
cp image/k1c-ng-vX.Y.Z-xImage release-vX.Y.Z/
cp release-build/k1c-ng-vX.Y.Z-rootfs.squashfs release-vX.Y.Z/
cp release-vX.Y.Z/README-INSTALL.md release-vX.Y.Z/
cp -r tools/flash-slot2.sh tools/usbboot release-vX.Y.Z/tools/  # mkdir -p tools first
( cd release-vX.Y.Z && sha256sum k1c-ng-vX.Y.Z-xImage k1c-ng-vX.Y.Z-rootfs.squashfs > SHA256SUMS )
```

Create `k1c-ng-vX.Y.Z-release.zip` containing those two images, `SHA256SUMS`, `README-INSTALL.md`, and `tools/` (`flash-slot2.sh`, `usbboot/README.md`, `usbboot/usbboot.py`). Ensure scripts are executable in the zip; verify `zipfile.ZipFile(...).testzip()` returns `None` and each extracted file matches the release directory. Fill `docs/RELEASE-NOTES-vX.Y.Z.md` with sizes/hashes, update README version references and `DISTRO_VERSION`, commit/push, tag `vX.Y.Z`, then publish with `gh release create` as described in [RELEASE.md](RELEASE.md).

## Flash and keep procedure (trial boot discipline)

1. Check the running slot with `grep -o 'root=/dev/mmcblk0p[0-9]*' /proc/cmdline`; never write it. K1C-NG machines often run slot 2 and update into slot 1, or vice versa.
2. On an existing kept K1C-NG system, install with `k1os-update install <xImage> <rootfs.squashfs>` (or the in-UI updater); it writes the inactive slot, zeroes first blocks while writing, verifies read-back, switches the boot marker and reboots into a trial. On stock use `tools/flash-slot2.sh` with `SLOT=1`/`SLOT=2`, `IDLE=1`, `--write` then `--switch`.
3. After reboot verify: `os-release` version, `root=/dev/mmcblk0pX`, `k1os-slot status` shows trial (`next` = other slot), systemd `running` with `0 failed`, UI/Klipper/Moonraker/nginx/camera active, display mode (K1C ST7701 `21522` kHz, K1 SE GC9503 `23220` kHz), `/dev/video0/1`, Klipper ready/standby, and upload through nginx returns HTTP 201.
4. Run `k1os-slot keep`, reboot once more, and re-verify the kept slot. The previous system stays in the other slot as A/B fallback.
5. Clean temporary update files from `/usr/data/k1os/update/`.

## Version history and diagnostics captured during releases

- **v1.7.0 / v1.7.1** — Linux 7.3.10 kernel and K1C-NG feature image; v1.7.1 fixed chamber macro names (`_KCHAMBER`, because Klipper splits command names at digits) and added `LOAD_CELL_ZERO`/per-printer load-cell tare.
- **v1.7.2** — added K1 SE GC9503CV panel support and the Moonraker fresh-install `mainsail/general` seeding fix; K1C and K1 SE both verified on kept slot.
- **v1.7.3** — nginx 600 s API/upload timeouts and non-blocking Moonraker upload metadata; large Cura uploads now return 201 quickly while object processing completes in the background.
- **v1.8.0-beta1** — Linux 7.4.0 beta kernel (K1/K1C/K1 SE support merged from datel-linux main onto v7.4): K1C boot, display, touch, camera, USB Ethernet, eMMC, watchdog, 912 MHz FPU stress (263,348 rounds, 0 errors), G28/mesh/heat/extrude/full START_PRINT test print, chamber profiles, Klipper restart and repeated trial/kept reboots verified; 7.3.10 A/B comparison showed no new kernel warnings and comparable boot time, network, camera and eMMC results. K1 SE not yet hardware-tested on 7.4; 7.4 is non-LTS and the kernel tree is based on the v7.4 tag rather than 7.4.y.
- **v1.7.7** ? review-fix backport: safety warnings-only default and target-lowering cool-down fix; opt-in power-loss recovery with X/Y-only home and saved Z; chamber `MATERIAL=` selection/soak timer/exact-stock hooks; diagnostics worker-thread analysis and fixture/docs cleanup; Moonraker upload metadata atomic rewrite (rootfs patch split for `metadata.py`); fsck bitmask/mount ordering; `usbboot.py` re-enumeration; repository-only Cura K1C PLA 0.20 profile; trimmed CFS/FPU/fan docs; merged MCU recovery refinements. Static/rootfs verification passed; hardware trial pending (printers offline).
- **v1.7.6** ? deep-sweep reliability release: Tornado `_ABNF` error-response compatibility, upload-and-start waits for Cura metadata, safety `heaters_off` escalates to direct emergency stop when queued, first-boot load-cell zero and warm-reboot MCU recovery via `k1os-boot-fix`, `/usr/data` pre-mount `e2fsck -p`, Tornado IPv6 family filtering and Moonlight announcements off, DNS stub resolver, diagnostics saved shaper/mesh/load-cell fallbacks, updater waits while calibration/macros hold the G-code queue. K1C and K1 SE both trial+kept verified (K1 SE updated after its print finished).
- **v1.7.5** — safety overshoot detection now ignores heater-off cool-down (power ≤ `overshoot_min_power` and not rising by `overshoot_min_rise`) while still catching a stuck-on heater; fixed the false `TURN_OFF_HEATERS` during `START_PRINT` probing cool-down.
- **Release checks:** use `tools/release-test-checks.py` on a trial boot and a manual kept-boot check (systemd, Klipper/Moonraker state, MCU invalid/retransmit, G-code commands, camera snapshots, display mode, nginx upload). See [K1SE-PORT.md](K1SE-PORT.md) and [K1C-PORT.md](K1C-PORT.md) for hardware-specific verification evidence.
