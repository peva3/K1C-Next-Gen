# K1C-NG v1.7.7

Reliability, safety and feature-correction release for **K1C-NG** on the
Creality K1C and Creality K1 SE. It backports the maintainer review fixes from
the upstream Datel OS pull requests and aligns the source tree, docs and rootfs
with the corrected implementations. The kernel is unchanged from
v1.7.2/v1.7.3/v1.7.5/v1.7.6 (Linux 7.3.10, K1C ST7701 `lcm_id=3` and K1 SE
GC9503CV `lcm_id=1`).

## Changes

- **Safety supervisor defaults to warnings/alerts only.** `critical_action`
  now defaults to `none` in the code, CLI and config, so thresholds can be
  validated over real prints (including ABS) before enabling automatic
  actions. `heaters_off` and `emergency_stop` remain opt-in.
- **No false critical when lowering a target.** The overshoot check resets its
  hold timers when the temperature turns down after a target is lowered
  (`START_PRINT` probing cool-down), while a heater stuck on with power
  commanded off still climbs and is caught.
- **Power-loss recovery is opt-in and safer.** `enabled` defaults to `false`.
  Resume uses a safe lift, X/Y-only homing and the saved Z instead of `G28`/
  `G28 Z`; atomic checkpoint writes use unique temp files and `close()` waits
  for in-flight saves.
- **Chamber profiles.** `START_PRINT ... MATERIAL=<material>` selects a
  profile through `k1os_chamber_print_start`; a Klipper `delayed_gcode` timer
  bounds the soak; only exact stock macro bodies are hooked so user-edited
  macros stay untouched. The legacy `_K1OS_CHAMBER` rename is removed and
  stale compiled files are not shipped.
- **Diagnostics.** Analysis and report writing run in Moonraker's worker
  thread instead of blocking the event loop. `LOAD_CELL_ZERO` and the
  axis-twist example are removed; the CSV test fixture is generated at test
  time. Docs still say to use `LOAD_CELL_CALIBRATE TARE=true SAVE=true` plus
  `SAVE_CONFIG` when tare is needed.
- **Moonraker uploads.** Upload-only requests still return after at most 2 s
  of metadata work; upload-and-start waits for metadata completion. Object
  processing writes atomically in the original G-code directory.
- **Data filesystem check.** `k1os-fsck-data` handles bitmask exit codes,
  runs before `usr-data.mount` and `shutdown.target`, and has
  `TimeoutStartSec=infinity`; the mount uses `Wants=`/`After=`.
- **USB recovery.** `usbboot.py` reopens the USB device after U-Boot
  re-enumeration when a follow-up MMC operation is requested; licensing
  header and usage notes updated.
- **Slicer profiles.** Repository-only Cura PLA 0.20 profile for the Creality
  K1C (definition/variant/extruder/installer); OrcaSlicer and PrusaSlicer
  presets, the compiled zip and the image recipe/install are removed. The
  profile was printed only on stock K1C/K1 SE firmware, not yet on K1C-NG.
- **Docs and licensing.** Trimmed CFS scope (`docs/CFS-SUPPORT.md`), corrected
  FPU clock evidence in `docs/DIAGNOSTICS.md` (K1C and NebulaOS data, likely
  silicon/board timing margin), split fan-feedback doc, updated GPL source
  archive notes and removed stale references to removed features.
- **MCU warm-reboot recovery.** Carries the merged upstream improvements:
  MCU name captured from the shutdown error, 15 s settle, stale-error
  suppression and `shutdown_mcu()` handling.

## Verification status

The rootfs was built locally from the verified K1C-NG 1.6.3 base plus Linux
7.3.10 and statically checked (version/issue, safety defaults, powerloss
opt-in, patched Moonraker `file_manager.py` and `metadata.py`, fsck unit,
nginx, docs/files). Host feature tests passed. **This release has not been
trial-booted on the printers yet** because both printers were powered off
when it was prepared. Keep the previous slot as the A/B fallback and run a
trial install before relying on it.

## Download

| Asset | Size | SHA-256 |
|---|---:|---|
| `k1c-ng-v1.7.7-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.7-rootfs.squashfs` | 52,170,752 B | `ab4d15c9e5dd89403381af41f1058d5cf6fddbb4c3cb33710399c0debc5623ab` |
| `SHA256SUMS` | 183 B | `3e794197fa016d12a42e2e15c090bf359250e6cec1c44c6be43344f712955be8` |
| `k1c-ng-v1.7.7-release.zip` | 57,524,098 B | `05388f8a238e26807555b0120c462d545e38b37eff89f79fadda4d003fd6a06e` |
| `k1c-ng-v1.7.7-zklippy-src.tar.gz` | 2,460,445 B | `53363b432ea364a0a7677d231802bd2ae11b294426007e4c5cdabc59e0604f05` |
| `k1c-ng-v1.7.7-k1cng-ui-src.tar.gz` | 611,450 B | `d3931231b56334c168f93eb83d6a812634926c6fa897b83d91bcf68aac57b7b6` |

The rootfs reports `K1C-NG 1.7.7 (helix)` and `BUILD_ID=20270101`. Verify
with `sha256sum -c SHA256SUMS`. GPL source archives are rolled forward from
v1.7.5/v1.7.6 because the `zklippy` and `k1cng-ui` binaries are unchanged.

## Updating

Update from **Settings > System update**, Mainsail, or over SSH with
`k1os-update install <xImage> <rootfs.squashfs>`. The update writes the
inactive slot and starts as a trial; run `k1os-slot keep` after checking it.
On the first v1.7.7 boot with `/usr/data` from an older install, the pre-mount
`e2fsck -p` may repair the journal-less data partition and take a few seconds.

K1C-NG code is MIT; the rootfs includes GPL components, with source archives
`k1c-ng-v1.7.7-zklippy-src.tar.gz` and `k1c-ng-v1.7.7-k1cng-ui-src.tar.gz`
attached to this release. No bootloader, RTOS or `mmcblk0p9` content is
included.
