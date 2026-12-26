# K1C-NG v1.7.4

Safety-supervisor fix for **K1C-NG** on the Creality K1C and Creality K1 SE
(S12 board, Ingenic X2000). Includes everything from v1.7.3 (non-blocking
large uploads, K1 SE GC9503CV display support, v1.7.2/v1.7.1 fixes, power-loss
recovery, chamber profiles, diagnostics, safety and slicer profiles). The
kernel is unchanged from v1.7.2/v1.7.3.

## Changes

- **Fixed false-positive heater overshoot during `START_PRINT` cool-down.**
  The `k1os_safety` supervisor treated the intentional 225 C -> 140 C nozzle
  cool-down used for probing as a critical overshoot (+85 C above the 140 C
  target). Its queued `TURN_OFF_HEATERS` then ran when the print started, so
  the nozzle fell below `min_extrude_temp` and Klipper stopped the print with
  `Extrude below minimum temp`. The same false positive also happened on the
  K1C. This was a safety-supervisor bug, not printer hardware or a K1 SE
  difference.
  - New settings `overshoot_min_power` (default `0.05`) and
    `overshoot_min_rise` (default `1.0` C). When a heater is commanded off
    (`power <= overshoot_min_power`) and its temperature is not rising at
    least `overshoot_min_rise` above its recent low, an above-target reading
    is treated as normal cooling and never triggers an overshoot alert or
    action.
  - A heater that stays powered or continues rising while commanded off still
    reaches warning/critical after the existing 3 s hold, preserving stuck-on
    heater detection. Existing chamber/MCU/heater limits are unchanged.
  - Updated the `k1os-safety` CLI, `[k1os_safety]` defaults, documentation and
    regression tests (**603 checks passed**).
- Includes the v1.7.3 changes: Moonraker answers large uploads as soon as the
  file is saved (metadata/object processing continues in the background), and
  nginx allows 600 s for API/`/upload/` requests. K1 SE `lcm_id=1` GC9503CV
  panel support and all earlier feature packages are included.

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.4-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.4-rootfs.squashfs` | 52,637,696 B | `45ae1dfec3529c00ec49a16f79e6c1c41fca3a1b1061aaa57b0bb9e0dc28a03f` |
| `SHA256SUMS` | 183 B | checksums of the kernel and rootfs |
| `k1c-ng-v1.7.4-release.zip` | 58,008,323 B | `43b05df4955475a3abf8fcb3a06ccc60ca2692c6a67a86ed63459bcf5ecef4c4` |

The rootfs reports `K1C-NG 1.7.4 (helix)`. The kernel is the v1.7.2/v1.7.3
kernel (Linux 7.3.10 with the GC9503/ST7701 `lcm_id` selection). Verify with
`sha256sum -c SHA256SUMS` (or `shasum -a 256 -c SHA256SUMS`).

## Updating

Existing K1C-NG installations can update from **Settings > System update**
on the touchscreen or Mainsail, or over SSH with `k1os-update install
<xImage> <rootfs.squashfs>`. The update writes the inactive slot and starts as
a trial; run `k1os-slot keep` after checking it. A power cycle before keep
returns to the previous slot. After updating, make sure any temporary
`safety.env` override (`critical_action=none`) is removed or reset to
`heaters_off` (`k1os-safety unset critical_action`) so the fixed supervisor
is active.

Stock install, backups, limitations and recovery are described in
`README-INSTALL.md` in the release zip, and in `docs/INSTALL.md`,
`docs/KALICO.md`, `docs/FEATURES.md`, `docs/K1SE-PORT.md` and
`docs/LIMITATIONS.md`.

K1C-NG code is MIT; the rootfs includes GPL components from K1C-NG 1.6.3
(sources published with the upstream Datel OS v1.6.3 release); no bootloader,
RTOS or `mmcblk0p9` content is included.
