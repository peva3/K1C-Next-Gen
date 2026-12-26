# K1C-NG upgrade record (Linux 7.3.10 + rebrand)

Date: 2026-12-26

This records how the K1C Next Gen K1C was moved from stock 1.3.5.22
(kernel 4.4.94, slot 2) to **K1C-NG OS 7.3.10** in kept slot 1, with stock
slot 2 left as the fallback. Full task status is in [TODO.md](../TODO.md);
hardware probe findings and recovery notes are in [K1C-PORT.md](K1C-PORT.md).

## Final installed state

- Boot slot: slot 1 (`p5` kernel, `p7` rootfs), marker `ota:kernel`,
  `k1os-slot status`: running/next `ota:kernel`, `keep: yes`.
- Stock fallback: slot 2 (`p6`/`p8`) untouched, stock 1.3.5.22, kernel 4.4.94.
- Kernel: Linux `7.3.10`, `xImage-k1c-nextgen-7.3.10`, 5,349,152 bytes,
  SHA-256 `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b`
  (eMMC p5 padded MD5 `9771eb8160eaab8ceba85117969f6929`).
- Rootfs: `k1c-ng-7.3.10-rootfs.squashfs`, 52,436,992 bytes, SHA-256
  `16baf44cccf3d9537bbb3afd8efd66bbc5334801940f3fa2faffd889b83ba5a4`
  (eMMC p7 padded MD5 `1c27f40015f56973a94607e2ffcd1a8e`).
- Kernel config SHA-256:
  `590121ba9cfb27207a4c148c0980491420e2bf1e4418f882b39aa33dfee1c10e`.
- OS reports `NAME="K1C-NG"`, `PRETTY_NAME="K1C-NG 1.6.3 (helix)"`,
  `VERSION_ID=1.6.3`, hostname `K1C-NG`.
- Stock backup: p1..p8 saved and MD5-verified off-printer (private copies, not
  committed). p9/p10 were not backed up.

## Local rootfs build (no Yocto / private repo needed)

The start point was the public Datel OS v1.6.3 release rootfs (SHA-256
`ab3381734c35398fc33ded854df75d9e8a255c1af97a8764537e04b4061d5eee`), which
already contains the userspace and datel-ui binary, plus the Linux 7.3.10
kernel/modules built from the fork's pinned `datel-os/k1-linux` commit
(`259bd3bf660f5e5d85326658b4ecf74f28131b31`) with `k1c-extra.cfg`
(`CONFIG_USB_NET_CDC_NCM=m`).

Requirements: Python 3 with `PySquashfsImage`, GNU tar support through Python,
and squashfs-tools built with xz support (`sqfstar`).

```sh
# 1. Replace the release rootfs's 6.18.66 kernel/modules with Linux 7.3.10.
python tools/assemble-rootfs.py \
  --rootfs-in datel-os-v1.6.3-rootfs.squashfs \
  --modules k1-linux-7.3.10-modules.tar.gz \
  --kernel xImage-k1c-nextgen-7.3.10 \
  --kernel-version 7.3.10 \
  --output k1c-nextgen-7.3.10-rootfs.squashfs \
  --sqfstar sqfstar

# 2. Apply the K1C-NG rename and branding (uses the fork checkout via --repo).
python tools/rebrand-rootfs.py \
  --rootfs-in k1c-nextgen-7.3.10-rootfs.squashfs \
  --output k1c-ng-7.3.10-rootfs.squashfs \
  --tar-out k1c-ng-7.3.10-rootfs.tar \
  --sqfstar sqfstar \
  --repo .
```

`assemble-rootfs.py` preserves ownership/mode/mtime/symlinks while swapping
modules and `/boot/xImage`; `rebrand-rootfs.py` preserves metadata and applies
the path/content/binary-string changes for K1C-NG. The rootfs remains read-only
SquashFS with `/usr/data` shared from p10.

### Adding the K1C-NG feature recipes locally

After step 2, overlay the new feature packages and shared integration files
with the manifest (this normalizes CRLF line endings from a Windows checkout,
which matters for executable scripts such as `kalico-config`):

```sh
# 3. Add powerloss, chamber, diagnostics, safety, profiles and shared configs.
python tools/rootfs-overlay.py \
  --rootfs-in k1c-ng-7.3.10-rootfs.squashfs \
  --output k1c-ng-features-7.3.10-rootfs.squashfs \
  --tar-out k1c-ng-features-7.3.10-rootfs.tar \
  --sqfstar sqfstar \
  --repo . \
  --manifest tools/rootfs-features.manifest
```

The resulting rootfs adds `/usr/bin/k1os-{powerloss,chamber,diag,safety}`,
Moonraker components and config fragments, `/usr/share/k1os/*.cfg` Klipper
macros, `/usr/share/k1c-ng/slicer-profiles/` (also served at
`/slicer-profiles/`), and the updated nginx/Klipper config files. See
[FEATURES.md](FEATURES.md). On the printer, the additions were first tested at
runtime by bind-mounting a staging copy over the package directories; after
validation those mounts were removed and the original p10 configs restored.

### Feature image installed 2026-12-26 (slot 2, kept)

After the feature work and runtime staging tests above, the final overlay
rootfs `k1c-ng-features-7.3.10-rootfs.squashfs` (52,228,096 bytes, SHA-256
`b87fc32375c57bdc8b68c380d58d3530079fbc68ebd9a31a677496a58932201b`, built
with the unchanged Linux 7.3.10 kernel SHA-256
`770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b`) was
installed into the inactive slot 2 with `k1os-update install` while the kept
slot 1 ran the previous K1C-NG 7.3.10 image. The write and read-back
verification succeeded; the printer rebooted into slot 2 (`root=/dev/mmcblk0p8`)
as a trial, systemd reached `running` with 0 failed units, the new Moonraker
components and Klipper macros loaded, `k1os-safety`/`k1os-chamber`/
`k1os-powerloss`/`k1os-diag` worked, `/slicer-profiles/` was served, and
`CHAMBER` remained off by default. `k1os-slot keep` then made slot 2 the kept
system; a reboot confirmed `running/next: ota:kernel2`, `keep: yes`, Klipper
ready, and the features active. The previous K1C-NG image in slot 1 is now the
A/B fallback; the original stock 1.3.5.22 slot 2 was overwritten but its
verified p1..p8 backups stay off-printer in the private workdir.

### K1C-NG v1.7.0 release installed (slot 1, kept, 2026-12-26)

`DISTRO_VERSION` was bumped to `1.7.0`; `tools/rebrand-rootfs.py` now stamps
`/usr/lib/os-release`, `/etc/issue`, `/etc/issue.net` and `BUILD_ID` from
`meta-creality-k1/conf/distro/k1os.conf`. The rootfs was rebuilt from the
Datel OS v1.6.3 release rootfs + Linux 7.3.10 modules/kernel + K1C-NG rebrand
+ feature overlay, producing `k1c-ng-v1.7.0-rootfs.squashfs` (52,228,096 B,
SHA-256 `5ffa6d3053cabe2046b6ea75ddab0d50046e033f8b506e055bba64a49d5f826b`,
`PRETTY_NAME="K1C-NG 1.7.0 (helix)"`, `BUILD_ID=20261226`). The release
`v1.7.0` was published on GitHub with the kernel, rootfs, `SHA256SUMS` and
`k1c-ng-v1.7.0-release.zip`; see [K1C-RELEASE.md](K1C-RELEASE.md) and
[RELEASE-NOTES-v1.7.0.md](RELEASE-NOTES-v1.7.0.md).

While the printer ran the kept feature image (1.6.3) in slot 2, the Moonraker
updater found `latest=1.7.0, available=true`, downloaded the release assets,
verified them against `SHA256SUMS`, wrote slot 1 with read-back verification
and switched the boot marker. The printer rebooted into slot 1 as a trial
(`root=/dev/mmcblk0p7`, `VERSION_ID=1.7.0`), ran cleanly with 0 failed units,
and was kept (`k1os-slot keep`). A reboot confirmed persistent kept slot 1
(`running/next: ota:kernel`, `keep: yes`), Klipper ready/standby, safety
status OK, and the updater reporting "K1C-NG is up to date". Slot 2 holds the
previous feature image as the A/B fallback; stock 1.3.5.22 was overwritten by
the earlier feature update but its verified p1..p8 backups remain off-printer.

## Flash and keep procedure (slot 1, stock slot 2 fallback)

The stock K1C originally ran from slot 2, so the first flash targeted slot 1
using `tools/flash-slot2.sh` with `SLOT=1` (not overwriting the running slot):

1. Verify printer idle and stock running slot 2 (`uname -r` 4.4.94, root
   `/dev/mmcblk0p8`, marker `ota:kernel2`).
2. Run the flash script against slot 1 with `SLOT=1`: `check` (sizes/targets),
   `--write` (kernel to p5, rootfs to p7, read-back verification), `--switch`
   (re-verify and set p1 marker `ota:kernel`).
3. Reboot into the trial slot 1. Confirm `uname -r` = 7.3.10, root p7,
   `k1os-slot status` shows running `ota:kernel`, next `ota:kernel2`,
   `keep: no (trial)`.
4. Run sanity checks (`tools/release-test-checks.py 1.6.3 7 ota:kernel2`):
   23 passed, 0 failed on the final trial boot.
5. Confirm a reboot before keep falls back to stock slot 2 (tested).
6. Run `k1os-slot keep`, verify `keep: yes` / next `ota:kernel`, reboot and
   confirm the kept slot 1 persists with Klipper ready and 0 failed units.
7. To return to stock later, `k1os-slot release` (or switch the p1 marker back
   to `ota:kernel2`) and reboot.

## What the sanity checks covered

- systemd reached running with 0 failed units; kernel untainted; ~106-112 MiB
  memory available; zram swap active.
- Klipper (Kalico/zklippy `zklippy-gb4d6d495`) and Moonraker ready; all three
  MCUs updated once to open firmware (`mcu0_224_000`, `noz0_228_000`,
  `bed0_223_000`) and communicating with zero invalid bytes; G-code queries
  M114/M115/GET_POSITION/QUERY_ENDSTOPS/BED_MESH_OUTPUT passed; klippy log clean.
- Ethernet (`cdc_ncm` on `enu1u2c2`) and Wi-Fi (`brcmfmac` on `wlan0`) up;
  camera snapshots live; Mainsail served; touchscreen `k1cng-ui.service`
  active and connected to Moonraker.
- K1C stock Klipper config conversion preserved the K1C values
  (`rotation_distance: 40` X/Y, 8 Z, 6.9 extruder). No print was attempted.

## Rebrand notes

- `meta-creality-k1/conf/distro/k1os.conf`: `DISTRO_NAME = "K1C-NG"`,
  hostname `K1C-NG`, `HOME_URL = "https://github.com/peva3/K1C-Next-Gen"`.
- `recipes-core/k1c-ng-branding`: `/usr/lib/k1c-ng/*`,
  `/etc/profile.d/k1c-ng.sh`, `/usr/share/k1c-ng/theme/*` (new K1C-NG logo and
  favicons); MOTD, prompt, issue and os-release show K1C-NG.
- Touch screen files renamed to `/usr/bin/k1cng-ui`,
  `/usr/libexec/k1cng-ui/k1cng-ui-vt`, `k1cng-ui.service`; visible binary
  strings patched in place from Datel OS to K1C-NG. `k1os-camera` overlay and
  `k1os-metrics` (`k1cng_*`, `k1cng_os_info`) updated.
- Mainsail theme is migrated on first boot when it still has the old shipped
  Datel OS logo; Moonraker's Mainsail `printername` is migrated from `Datel`
  to `K1C-NG` by `k1os-seed-webcam` (`name-seeded-k1c-ng`).
- Internal `k1os` paths/services, `/usr/data/k1os`, upstream license/source
  URLs, and migration-only match strings for old `Datel`/`Datel OS` defaults
  are intentionally retained. Upstream docs/site and `tools/release.sh` still
  describe upstream release naming; update them before publishing a K1C-NG
  release.
