# K1C-NG v1.7.3

Upload reliability fix for **K1C-NG** on the Creality K1C and Creality K1 SE
(S12 board, Ingenic X2000). Includes everything from v1.7.2, including K1 SE
GC9503CV display support, the v1.7.1 hotfixes, power-loss recovery, chamber
profiles, diagnostics, safety and slicer profiles. The kernel is unchanged
from v1.7.2.

## Changes

- **Large G-code upload no longer times out in Mainsail.** On the 32-bit
  X2000, Moonraker's optional Cura object processing can take over two minutes
  for a 37 MB Cura G-code (about 142 s on our K1 SE). The upload handler used
  to wait for all metadata processing before answering the HTTP request, while
  nginx timed out at its 60 s default and Mainsail reported "failed to
  upload", even though the file had already been saved. Now:
  - nginx allows up to 600 s for `/server/...` API and `/upload/` requests
    (previously 60 s);
  - Moonraker answers the upload as soon as the file is saved, waiting at most
    2 s for metadata extraction; slow Cura object processing continues in the
    background and updates metadata when finished.
  - Verified on the K1 SE: a 37.1 MB unprocessed Cura G-code uploaded through
    nginx returned **HTTP 201 in 9.8 s** (including transfer over Wi-Fi)
    instead of a 504 timeout; metadata/object processing continued in the
    background and completed normally. The uploaded file was intact and the
    object processing/mesh UI updates afterwards. Existing uploaded files were
    not affected.
- Includes the K1C-NG 1.7.2 changes: K1 SE GC9503CV `lcm_id=1` display support
  (ST7701 `lcm_id=3` on K1/K1C unchanged), the fresh-install Moonraker
  `mainsail/general` seeding fix, the `K1C-NG:` safety console prefix,
  remaining legacy branding string cleanup, and the v1.7.1 hotfixes
  (`_KCHAMBER` macro names, `LOAD_CELL_ZERO`/per-printer load-cell tare).

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.3-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.3-rootfs.squashfs` | 52,367,360 B | `d49a68f9308fc4aa0c5b39c4aebf57dac42ee48a08fabfaff3a3ba6b00971189` |
| `SHA256SUMS` | 183 B | checksums of the kernel and rootfs |
| `k1c-ng-v1.7.3-release.zip` | 57,719,310 B | `f38c14e9063b43bbd03a47d7027a57d935d1fd3ef595a5c63e1de025cad4a28f` |

The rootfs reports `K1C-NG 1.7.3 (helix)`. The kernel is the v1.7.2 kernel
(Linux 7.3.10 with the GC9503/S7701 `lcm_id` selection). Verify with
`sha256sum -c SHA256SUMS` (or `shasum -a 256 -c SHA256SUMS`).

## Updating

Existing K1C-NG installations can update from **Settings > System update**
on the touchscreen or Mainsail, or over SSH with `k1os-update install
<xImage> <rootfs.squashfs>`. The update writes the inactive slot and starts as
a trial; run `k1os-slot keep` after checking it. A power cycle before keep
returns to the previous slot.

Stock install, backups, limitations and recovery are described in
`README-INSTALL.md` in the release zip, and in `docs/INSTALL.md`,
`docs/KALICO.md`, `docs/FEATURES.md`, `docs/K1SE-PORT.md` and
`docs/LIMITATIONS.md`.

K1C-NG code is MIT; the rootfs includes GPL components from K1C-NG 1.6.3
(GPL source archives are attached to K1C-NG releases from v1.7.4 onward); no bootloader,
RTOS or `mmcblk0p9` content is included.
