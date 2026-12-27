# K1C-NG v1.7.5

Filament runout sensor reliability fix for **K1C-NG** on the Creality K1C and
Creality K1 SE. Includes everything from v1.7.4 (safety overshoot cool-down
fix, non-blocking uploads, K1 SE GC9503CV display support, v1.7.1 load-cell and
chamber hotfixes). The kernel is unchanged from v1.7.2/v1.7.3/v1.7.4.

## Changes

- **False filament-runout pauses fixed / filtered.** The mainboard `PC15`
  filament switch (`filament_sensor`) can glitch briefly while filament is
  loaded. Klipper's `filament_switch_sensor` defaults to no debounce
  (`debounce_delay: 0`), so a short pulse fires `runout event detected` and
  pauses the print — either mid-print or at 0% during `START_PRINT`.
  - `k1os-kalico-config` now adds `debounce_delay: 1.0` to both stock sensors
    (`filament_sensor` and `filament_sensor_2`) when converting a new config or
    upgrading an existing printer configuration. Existing user values are
    preserved (for example a custom `0.5`).
  - The workaround for a switch that keeps false-triggering for more than a
    second is documented in `docs/INSTALL.md`, `docs/KALICO.md` and
    `docs/FEATURES.md`: disable only the mainboard sensor's pause/runout
    action (`pause_on_runout: false` and remove `runout_gcode`) while keeping
    `filament_sensor_2` (nozzle MCU `PA10`) active, and inspect or replace the
    PC15 switch/wiring.
- Includes all v1.7.4 changes: safety supervisor ignores heater-off cool-down
  during probing; v1.7.3 nginx/Moonraker non-blocking uploads; v1.7.2 K1 SE
  display support and fresh-install Moonraker seeding; v1.7.1 chamber macro and
  load-cell tare hotfixes.

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.5-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.5-rootfs.squashfs` | 52,228,096 B | `0e058c990a6440e635f42ffc17b3364f6720f968de2169d6eeca7cc2cc0926dd` |
| `SHA256SUMS` | 183 B | `c41d2dde3e5c7da0ca0ec9e93a26fb0d2a97f32fdfd011c7c314fd2af39c634b` |
| `k1c-ng-v1.7.5-release.zip` | 57,598,030 B | `22a5630a867de590d396587d3693ebcc3d2b93ee251ee372778400e05a7e499b` |
| `k1c-ng-v1.7.5-zklippy-src.tar.gz` | 2,460,445 B | `53363b432ea364a0a7677d231802bd2ae11b294426007e4c5cdabc59e0604f05` |
| `k1c-ng-v1.7.5-k1cng-ui-src.tar.gz` | 611,450 B | `d3931231b56334c168f93eb83d6a812634926c6fa897b83d91bcf68aac57b7b6` |

The rootfs reports `K1C-NG 1.7.5 (helix)` and `BUILD_ID=20261227`. The kernel
is the unchanged Linux 7.3.10 K1C/K1 SE image (`lcm_id=3` ST7701 and
`lcm_id=1` GC9503CV). Verify with `sha256sum -c SHA256SUMS`.

## Updating

Existing K1C-NG installations can update from **Settings > System update** on
the touchscreen or Mainsail, or over SSH with `k1os-update install
<xImage> <rootfs.squashfs>`. The update writes the inactive slot and starts as
a trial; run `k1os-slot keep` after checking it. A power cycle before keep
returns to the previous slot. After the first boot on v1.7.5, existing
`printer.cfg` files gain `debounce_delay: 1.0` on both filament switches via
`k1os-kalico-config` without overriding values already present.

Stock install, backups, limitations and recovery are described in
`README-INSTALL.md` in the release zip, and in `docs/INSTALL.md`,
`docs/KALICO.md`, `docs/FEATURES.md`, `docs/K1SE-PORT.md` and
`docs/LIMITATIONS.md`.

K1C-NG code is MIT; the rootfs includes GPL components from the 1.6.3 base
image, with GPL source archives `k1c-ng-v1.7.5-zklippy-src.tar.gz` and
`k1c-ng-v1.7.5-k1cng-ui-src.tar.gz` attached to this release. No bootloader,
RTOS or `mmcblk0p9` content is included.
