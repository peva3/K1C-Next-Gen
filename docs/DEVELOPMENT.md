# Development

K1C-NG is developed in this repository as a set of source recipes plus a reproducible local rootfs assembly workflow. There is no dependency on external build services or GitHub Actions: releases are built locally and published with `gh`.

## Repository layout

| Path | Contents |
|---|---|
| `meta-creality-k1/conf/` | Distro (`k1os.conf`) and machine (`creality-k1.conf`) configuration, including the pinned Linux version and K1C-NG branding |
| `meta-creality-k1/recipes-kernel/linux/` | `linux-x2000_7.4.bb` (beta Linux 7.4.0 from `peva3/datel-linux` `feat/linux-7.4`, upstream PR #48), `linux-x2000_7.3.bb` (stable Linux 7.3.11 from `datel-os/datel-linux`) and `files/k1c-extra.cfg` (USB CDC-NCM) |
| `meta-creality-k1/recipes-core/` | `k1os-base` (slots, trial boot, datadir setup, updater, webcam seeding, health), `k1c-ng-branding`, `k1os-buzzer`, `k1os-powerloss`, `k1os-chamber`, `k1os-diagnostics`, `k1os-safety` |
| `meta-creality-k1/recipes-printer/` | `kalico`/`zklippy` metadata and Klipper conversion, `moonraker`, `mainsail`, `datel-ui` recipe (installs `k1cng-ui`), `k1os-camera`, `k1os-stream`, `k1os-helix`, `moonraker-timelapse`, MCU firmware recipe |
| `tools/` | `assemble-rootfs.py`, `rebrand-rootfs.py`, `rootfs-overlay.py` + `rootfs-features.manifest`, `flash-slot2.sh`, `usbboot/`, `publish-site.sh`, release/test helpers |
| `profiles/` | Creality K1C Cura 5.14 profile and installer helper |
| `site/` | Project website source published to GitHub Pages |
| `docs/` | User and developer documentation |

Recipes record third-party source URLs, commits and licenses so a from-source Yocto build remains reproducible where the necessary sources are available. The current K1C-NG image is assembled with the local rootfs workflow below because the complete Yocto image needs the closed-source/private zklippy and touch-UI build trees; their GPL source archives are attached to K1C-NG releases.

## Kernel

- **Version:** Linux 7.4.0 beta (machine prefers `7.4%`), pinned by `SRCREV` (`95538ea176a8a68d3da8393433638deba92ad6ab`) in `linux-x2000_7.4.bb` from `peva3/datel-linux` branch `feat/linux-7.4` (upstream pull request #48; the tree is a clean merge of `datel-os/datel-linux` main at 7.3.11 and upstream v7.4). The configuration matches `k1_defconfig` plus `k1c-extra.cfg` (`CONFIG_USB_NET_CDC_NCM=m`, `CONFIG_USB_NET_CDCETHER=m`). The stable `linux-x2000_7.3.bb` recipe remains in the tree.
- **K1 SE panel support:** included upstream in `datel-os/datel-linux` (PR #42 adds the GC9503CV init sequence, reset timing and 480×800 mode recovered from the stock K1 SE panel module, selected at runtime from `lcm_id=1`; PR #43 logs the panel and unknown `lcm_id` values). `lcm_id=3` keeps the original ST7701 K1/K1C path and the DTB is unchanged. K1 SE has not yet been hardware-tested on Linux 7.4.
- **Configuration gates:** `linux-x2000_7.3.bb` fails the build if options the image depends on are missing (SquashFS XZ, brcmfmac, built-in regulatory.db, USB video class, K1OS Helix, zram, LRU gen, scheduling stats, GPIO/I2C chardev, LEDs, pstore/ramoops, PM, watchdog, panic pretimeout governor) and verifies the CPU clock assignment (`assigned-clock-rates = <912000000>`) that avoids the X2000 FPU marginality at 1200 MHz. See [DIAGNOSTICS.md](DIAGNOSTICS.md#cpu-clock-and-floating-point).
- **Build toolchain:** the kernel is cross-compiled with `mipsel-linux-gnu-gcc` 12.4 (Ubuntu 24.04) and the exact config used for the release; the resulting `uzImage.bin` is the `xImage` asset. Kernel builds run in the local QEMU build environment and can be reproduced from the recipe pin and `k1c-extra.cfg`.
- **Module ABI:** modules in `/usr/lib/modules/<kernel release>` are built from the same tree/config; keep kernel and rootfs modules paired when changing either.

## Local rootfs workflow

The release rootfs is built from a verified base K1C-NG 1.6.3 rootfs (SquashFS) in three steps:

```sh
# 1. (once, or when kernel/modules change) pair the base rootfs with the kernel and modules
python tools/assemble-rootfs.py \
  --rootfs-in base-1.6.3-rootfs.squashfs \
  --modules k1-linux-<version>-modules.tar.gz \
  --kernel xImage-k1c-nextgen-<version> \
  --kernel-version <version> \
  --output k1c-nextgen-<version>-rootfs.squashfs --sqfstar sqfstar

# 2. stamp DISTRO_VERSION/CODENAME and K1C-NG branding from this repo
python tools/rebrand-rootfs.py \
  --rootfs-in k1c-nextgen-<version>-rootfs.squashfs \
  --output build/k1c-ng-rebrand.squashfs \
  --tar-out build/rebrand.tar --sqfstar sqfstar --repo .

# 3. overlay all feature recipes, configs, patches and shared files
python tools/rootfs-overlay.py \
  --rootfs-in build/k1c-ng-rebrand.squashfs \
  --output build/k1c-ng-vX.Y.Z-rootfs.squashfs \
  --tar-out build/overlay.tar --sqfstar sqfstar \
  --repo . --manifest tools/rootfs-features.manifest
```

`tools/rootfs-overlay.py` reads `tools/rootfs-features.manifest` and supports `file`, `tree`, `dir`, `symlink` and `patch` entries. It preserves existing rootfs ownership/mode/mtime/symlinks, normalizes CRLF text files to LF, and applies the Moonraker `file_manager.py` upload patch with GNU `patch`. `sqfstar` (squashfs-tools with xz) and `patch` must be on `PATH`.

### Feature integration points

- **Image install list:** `meta-creality-k1/recipes-core/images/k1-image.bb` installs `k1os-base`, `k1c-ng-branding`, `zklippy`, `moonraker`, `mainsail`, `datel-ui`, `nginx`, camera/timelapse/stream packages and the new `k1os-*` feature recipes.
- **Klipper configuration:** `meta-creality-k1/recipes-printer/kalico/files/k1os_kalico.cfg` is the default fragment; it includes `/usr/share/k1os/{powerloss,chamber,diagnostics,safety}*.cfg` via wildcards so an older slot without a file still starts. `k1os-kalico-config` adds the same includes to existing printers' `/usr/data/k1os/printer_data/config/k1os_kalico.cfg` and idempotently patches chamber hooks (`_KCHAMBER_START`, `_KCHAMBER_BEFORE_PRINT`) into `CX_ROUGH_G28` / `CX_PRINT_DRAW_ONE_LINE`. Never use digits in macro names invoked from G-code (Klipper splits command names at digits).
- **Moonraker components:** Python components live in `/usr/share/moonraker/moonraker/components/` (`k1os_powerloss.py`, `k1os_chamber.py`, `k1os_diagnostics.py`, `k1os_diag_core.py`, `k1os_safety.py`, existing `k1os_*`). Each ships a config fragment in `/etc/k1os/moonraker.d/k1os-*.conf`; `k1os-datadir-setup` appends missing sections to `/usr/data/k1os/printer_data/config/moonraker.conf` once. Klipper macros call remote methods via `action_call_remote_method("k1os_...")` and print responses with `RESPOND TYPE=echo`.
- **nginx:** `meta-creality-k1/recipes-printer/mainsail/files/mainsail.nginx` raises proxy read/send timeouts to 600 s for `/server/...` and `/upload/` so large uploads do not 504.
- **Moonraker uploads:** `meta-creality-k1/recipes-printer/moonraker/files/0003-file_manager-do-not-block-upload-on-metadata.patch` makes `_finish_gcode_upload` wait at most 2 s for metadata; slow Cura object preprocessing continues in the background and rewrites the G-code atomically.
- **Host tests:** each feature recipe carries Python/shell tests under `files/`; run them on the build host before release. `profiles/tools/install_cura_profiles.py --help` installs the single Cura K1C profile into a Cura user configuration directory.

## Feature architecture notes

- **Power-loss recovery** (`k1os-powerloss`): checkpoints active print state every 10 s under `/usr/data/k1os/powerloss/`, detects incomplete prints at boot, generates a safe resumed G-code stream in the gcodes directory on `POWERLOSS_RESUME`, and keeps `auto_resume: false`. Tests cover layer selection, E rebasing, corrupt/missing files and cleanup.
- **Chamber profiles** (`k1os-chamber`): default disabled; opt-in state in `/usr/data/k1os/chamber.env`; uses `SET_TEMPERATURE_FAN_TARGET` on `chamber_fan`, MATERIAL profile selection at print start, bounded temperature waits (Moonraker monitor plus Klipper delayed timer) and passive K1C limits. K1 SE lacks chamber hardware and is unaffected.
- **Diagnostics** (`k1os-diagnostics`): stdlib-only CSV parser/analyzer with SVG output, bed-mesh report and load-cell status; analysis runs in Moonraker's worker thread so it does not block the event loop. Zklippy lacks Python extras, `axis_twist_compensation`, `skew_correction`, `BED_MESH_CHECK` and `save_variables`; only supported features are used.
- **Safety** (`k1os-safety`): 1 s polling of chamber/MCU/heater/sensor/MCU serial data; overshoot detection ignores heater-off cool-down (power at/below `overshoot_min_power` and temperature not rising by `overshoot_min_rise`) while still catching a stuck-on heater; critical actions are opt-in (`critical_action: none` by default, warnings only); `heaters_off`/`emergency_stop` are configurable and dry-run supported.
- **Slicer profile:** one Cura 5.14 Creality K1C definition and PLA 0.20 profile in `profiles/` (not installed on the printer); it does not override pressure advance.

## Image internals

- **Root filesystem:** read-only SquashFS; `/usr/data` is the shared writable ext4 partition `mmcblk0p10`; K1C-NG stores everything under `/usr/data/k1os`. `/var`, `/tmp` and `/run` are volatile.
- **Display:** `k1cng-ui` (built from the `datel-ui` recipe and installed as `/usr/bin/k1cng-ui`) runs on `/dev/fb0` with evdev touch input; `/usr/libexec/k1cng-ui/k1cng-ui-vt` manages the console. K1C/K1 SE panel selection is in the kernel driver from `lcm_id`.
- **Camera/video:** `k1os-camera` serves MJPEG/snapshots/WebRTC using Helix hardware JPEG/H.264; `k1os-stream` adds Twitch overlay; `k1os-helix` renders timelapses.
- **Klipper host:** `zklippy` (native Zig port of Kalico) runs as `klipper.service` with memory locking; MCU firmware is updated on cold boot by `k1os-mcu-update`; `k1os-kalico-config` converts the stock Creality config once and always refreshes includes/tare format.
- **Boot slots:** `k1os-slot` manages `mmcblk0p1` (`ota:kernel` = slot 1 p5/p7, `ota:kernel2` = slot 2 p6/p8), `/usr/data/k1os/boot-keep` and trial/keep/switch/release. Never write the running slot; `k1os-update` zeroes the inactive slot's first blocks before writing and restores them last after read-back verification.

## Licensing and provenance

K1C-NG code is MIT. Kernel, Kalico/zklippy, touch UI and other components retain their own licenses; see [LICENSES.md](LICENSES.md). When changing recipes that reference third-party source repositories, keep the recorded commit and license intact and keep the corresponding source archives available with releases.
