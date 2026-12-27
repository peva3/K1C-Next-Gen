# K1C-NG v1.7.2

Display and first-boot fix release for **K1C-NG** on the Creality K1C and
Creality K1 SE (2023 generation, mainboard `CR4CU220812S12`, Ingenic X2000).
Includes everything from v1.7.1; the K1C (`lcm_id=3`, ST7701) display path is
unchanged.

## Changes

- **K1 SE display support (headless fix).** The K1 SE uses a **GC9503CV
  480×800 panel** and reports `lcm_id=1`, while earlier kernels only drove
  the K1/K1C ST7701 panel (`lcm_id=3`). The kernel now selects the GC9503CV
  panel setup at probe time from the `lcm_id=` kernel command line:
  - init sequence and reset/power timing recovered from Creality's stock
    `lcd_gc9503cv_ue_480_800.ko` module;
  - 50 Hz / 23.22 MHz, 480x800, 540x860 total, active-low HSYNC and
    active-high VSYNC, RGB565 16-bit bus, matching the stock module's
    `lcdc_data`;
  - same DTB and board compatible; `lcm_id=3` (K1/K1C) still uses the
    existing ST7701 path unchanged.
  Tested on our K1 SE: the kernel reports the GC9503 mode, the connector is
  connected/enabled, the backlight is on, the framebuffer contains the
  rendered K1C-NG UI, and `k1cng-ui` reaches ready. See
  [K1SE-PORT.md](K1SE-PORT.md).
- **Fresh-install Moonraker seeding fix.** `k1os-seed-webcam` now handles a
  missing `mainsail/general` database entry on a brand-new Moonraker install
  (HTTP 404) by creating it with the `K1C-NG` printer name instead of
  leaving `k1os-seed-webcam.service` failed.
- **Safety console prefix.** `k1os_safety` console messages now say `K1C-NG:`
  rather than the legacy prefix; new messages say `K1C-NG:`.
- **Branding cleanup.** Remaining legacy brand strings in code/configs/docs were changed to `K1C-NG` where user-visible; upstream source/licence attribution
  and old-default migration match strings remain.
- Includes the v1.7.1 hotfixes: `_KCHAMBER` macro names (avoiding the
  `Unknown command:"_K1"` parse error) and the `LOAD_CELL_ZERO` macro plus
  per-printer load-cell tare workflow.

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.2-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.2-rootfs.squashfs` | 52,637,696 B | `a4f2de7508673275a4ad39791ed02ba37f7a06e32ef8e1a30c9bdedb9f644f4f` |
| `SHA256SUMS` | - | checksums of the kernel and rootfs (used by the in-UI updater) |
| `k1c-ng-v1.7.2-release.zip` | 57,989,411 B | `77f09c08aa125fc74b3c27a02f15dc92b30e68105ff1e20581bfcb769d174807` — images, `SHA256SUMS`, install notes, `flash-slot2.sh` and USB recovery tool |

The rootfs reports `K1C-NG 1.7.2 (helix)`, `VERSION_ID=1.7.2`,
`BUILD_ID=20261226`. The kernel is Linux 7.3.10, built with the same
configuration/ABI as v1.7.1 (only the built-in panel driver changed); the
image is slightly smaller due to compression changes. Verify with
`sha256sum -c SHA256SUMS` (or `shasum -a 256 -c SHA256SUMS`).

## Updating

Existing K1C-NG installations can update from **Settings > System update**
on the touchscreen or Mainsail, or over SSH with `k1os-update install
<xImage> <rootfs.squashfs>`. The updater finds this release and downloads
`k1c-ng-v1.7.2-xImage`, `k1c-ng-v1.7.2-rootfs.squashfs` and `SHA256SUMS`.
The update writes the inactive slot and starts as a trial; run
`k1os-slot keep` after checking it. A power cycle before keep returns to the
previous slot.

K1 SE owners running v1.7.0/v1.7.1 (headless) can update the same way; after
rebooting into v1.7.2 the touchscreen should come up. K1C owners on v1.7.1
get the K1 SE kernel support, the fresh-install Moonraker seed fix and the
branding/safety prefix cleanup; the K1C panel path is unchanged.

On a fresh install, if first homing aborts with a large load-cell force before
probing, run `LOAD_CELL_ZERO` with the bed empty (or `LOAD_CELL_CALIBRATE`
with a known weight). Stock install, backups, limitations and recovery are
described in `README-INSTALL.md` in the release zip, and in `docs/INSTALL.md`,
`docs/KALICO.md`, `docs/FEATURES.md`, `docs/K1SE-PORT.md` and
`docs/LIMITATIONS.md`.

K1C-NG code is MIT; the rootfs includes GPL components from K1C-NG 1.6.3
(GPL source archives are attached to K1C-NG releases from v1.7.4 onward); no bootloader,
RTOS or `mmcblk0p9` content is included.
