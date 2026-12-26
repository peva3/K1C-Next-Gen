# K1C-NG v1.7.1

Bug-fix release for **K1C-NG v1.7.0** on the Creality K1C (2023,
CR4CU220812S12, Ingenic X2000). Kernel and feature set are unchanged from
1.7.0; both known first-print issues are fixed.

## Fixes

- **First print stopped with `Unknown command:"_K1"`** — the internal
  chamber hook macros added in 1.7.0 were named `_K1OS_CHAMBER_*`; Klipper
  splits command names at the first digit, so calling the hook was parsed as
  `_K1`. The internal macros are now named `_KCHAMBER_START`,
  `_KCHAMBER_BEFORE_PRINT`, `_KCHAMBER_SOAK_BEGIN`, `_KCHAMBER_SOAK_END` and
  the state holder `_KCHAMBER` (no digits). `k1os-kalico-config` also renames
  the old hook names in an existing `/usr/data/k1os/printer_data/config/k1os_kalico.cfg`
  when upgrading from 1.7.0. The chamber feature remains disabled by default,
  so this does not change default print behaviour.
- **Load Cell Probe Error: `current absolute force of ...g exceeds
  force_safety_limit` before probing** — the seeded `[load_cell_probe]`
  `reference_tare_counts` from the reference K1 does not match a K1C's unloaded
  raw HX711 readings (on our K1C the force read about 19,500 g and homing
  aborted). Added the `LOAD_CELL_ZERO` macro (with the bed empty and printer
  idle) which measures this printer's unloaded readings, saves
  `reference_tare_counts` via `SAVE_CONFIG`, and restarts Klipper. Existing
  printer configs keep their own calibration; on a new printer run
  `LOAD_CELL_ZERO` once or use `LOAD_CELL_CALIBRATE` with a known weight for
  full force calibration. `docs/KALICO.md` and `docs/FEATURES.md` explain both.
- **Stale interrupted-print prompt after the failed attempt** is avoided by
  running `POWERLOSS_DISCARD` (or `k1os-powerloss discard --offline`) before
  retrying; power-loss recovery itself is unchanged.

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.1-xImage` | 5,349,152 B | `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b` |
| `k1c-ng-v1.7.1-rootfs.squashfs` | 52637696 B | `97a82b1f664841f7dcd3828576502534a822d5f8cb0231bf1e57836fc6d1856e` |
| `SHA256SUMS` | — | checksums of the kernel and rootfs (used by the in-UI updater) |
| `k1c-ng-v1.7.1-release.zip` | 57989902 B | `d5c19909454db2665b10323165aa83d3c19967d7b65576915e5938a7d04ca571` — images, `SHA256SUMS`, install notes, `flash-slot2.sh` and USB recovery tool |

The rootfs reports `K1C-NG 1.7.1 (helix)`, `VERSION_ID=1.7.1`,
`BUILD_ID=20261226`. The kernel is Linux 7.3.10 (unchanged from 1.7.0).
SHA-256 values for the rootfs and zip are filled in before publishing; verify
with `sha256sum -c SHA256SUMS` (or `shasum -a 256 -c SHA256SUMS`).

## Updating

Existing K1C-NG 1.7.0 installations can update from **Settings > System
update** in Mainsail/the touchscreen (the updater finds this release) or over
SSH with `k1os-update install <xImage> <rootfs.squashfs>`. The update writes
the inactive slot and starts as a trial; run `k1os-slot keep` after checking.
Users upgrading from 1.7.0 should run `LOAD_CELL_ZERO` once with the bed empty
if their K1C still has the seeded K1 tare; this release keeps existing
per-printer calibration in `printer.cfg`.

Stock install, limitations, backups and recovery are unchanged from
[v1.7.0](https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.0); see
`README.md`, `docs/KALICO.md`, `docs/FEATURES.md`, `docs/K1C-RELEASE.md` and
`docs/LIMITATIONS.md`. K1C-NG code is MIT; rootfs includes GPL components from
Datel OS 1.6.3 (sources with the upstream v1.6.3 release); no bootloader, RTOS
or `mmcblk0p9` content is included.
