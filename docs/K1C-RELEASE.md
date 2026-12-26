# K1C-NG releases

K1C-NG releases are built and published from the public fork
[peva3/K1C-Next-Gen](https://github.com/peva3/K1C-Next-Gen) without GitHub
Actions (the fork has no workflows, to avoid Actions charges). Everything is
built locally with the reproducible rootfs workflow in
[K1C-UPGRADE.md](K1C-UPGRADE.md); a from-source Yocto build still needs the
private `zklippy`/`datel-ui` repositories.

## What a release ships

For a release tag `vX.Y.Z` (for example `v1.7.0`):

| Asset | Purpose |
|---|---|
| `k1c-ng-vX.Y.Z-xImage` | Linux 7.3.10 kernel for the K1C and K1 SE (v1.7.2+ selects ST7701 `lcm_id=3` or GC9503CV `lcm_id=1`), written to `mmcblk0p5` (slot 1) or `mmcblk0p6` (slot 2) |
| `k1c-ng-vX.Y.Z-rootfs.squashfs` | K1C-NG root filesystem (rootfs), written to `mmcblk0p7` (slot 1) or `mmcblk0p8` (slot 2) |
| `SHA256SUMS` | SHA-256 checksums of the kernel and rootfs; the in-UI updater downloads and checks this file |
| `k1c-ng-vX.Y.Z-release.zip` | convenience bundle of the two images, `SHA256SUMS`, an install README and the flash/recovery tools |

The asset names are the ones the Moonraker `k1os_update` component expects:
it looks for `k1c-ng-{tag}-xImage`, `k1c-ng-{tag}-rootfs.squashfs` and
`SHA256SUMS`, where `tag` is the GitHub release tag including its leading `v`
(`k1c-ng-v1.7.0-xImage`). `k1os_update` rejects a release that lacks any of
those three assets, and checks each downloaded image against `SHA256SUMS`
before writing the inactive slot. Keep those names exactly.

A release never contains the bootloader, the RTOS or anything for the stock
overlay partition `mmcblk0p9`. The rootfs is built from the public K1C-NG
v1.6.3 release rootfs (whose `zklippy`/`datel-ui` components are GPL-3.0; the
upstream sources are published in the K1C-NG v1.6.3 release) plus the K1C-NG
Linux 7.3.10 modules/kernel, K1C-NG branding and the feature overlay. The
K1C-NG fork's own code is MIT; see [LICENSES.md](LICENSES.md).

## Building the images locally

Prerequisites (private working copies, never committed): the public K1C-NG
v1.6.3 release rootfs, the Linux 7.3.10 modules archive from the kernel build,
and the 7.3.10 `xImage`. `tools/rebrand-rootfs.py` reads
`DISTRO_VERSION`/`DISTRO_CODENAME` from
`meta-creality-k1/conf/distro/k1os.conf`, so bump that first (for `v1.7.0` it
is `1.7.0`/`helix`).

```sh
# 1. Swap the upstream 6.18.66 kernel/modules for Linux 7.3.10 (if not already done).
python tools/assemble-rootfs.py \
  --rootfs-in datel-os-v1.6.3-rootfs.squashfs \
  --modules k1-linux-7.3.10-modules.tar.gz \
  --kernel xImage-k1c-nextgen-7.3.10 \
  --kernel-version 7.3.10 \
  --output k1c-nextgen-7.3.10-rootfs.squashfs \
  --sqfstar sqfstar

# 2. Rebrand and stamp the K1C-NG version from k1os.conf.
python tools/rebrand-rootfs.py \
  --rootfs-in k1c-nextgen-7.3.10-rootfs.squashfs \
  --output k1c-ng-1.7.0-rebrand.squashfs \
  --tar-out k1c-ng-1.7.0-rebrand.tar \
  --sqfstar sqfstar \
  --repo .

# 3. Overlay the feature packages (power loss, chamber, diagnostics, safety,
#    slicer profiles, docs, configs).
python tools/rootfs-overlay.py \
  --rootfs-in k1c-ng-1.7.0-rebrand.squashfs \
  --output k1c-ng-v1.7.0-rootfs.squashfs \
  --tar-out k1c-ng-v1.7.0-rootfs.tar \
  --sqfstar sqfstar \
  --repo . \
  --manifest tools/rootfs-features.manifest
```

Verify before publishing:

- `k1c-ng-v1.7.0-xImage` still has the U-Boot header (`0x27051956`), name
  `Linux-7.3.10`, load/entry `0x80f00000`;
- `/usr/lib/os-release` in the rootfs reports `VERSION_ID=1.7.0`,
  `PRETTY_NAME="K1C-NG 1.7.0 (helix)"` and the current `BUILD_ID`;
  `/etc/issue` and `/etc/issue.net` also say `1.7.0`;
- both images fit their slots (kernel ≤ 8 MiB, rootfs ≤ 300 MiB);
- the rootfs contains the new Moonraker components, `k1os-*` CLIs,
  `/usr/share/k1c-ng/slicer-profiles/` and the nginx `/slicer-profiles/` route.

Collect the files under the updater names and create the checksums:

```sh
cp xImage-k1c-nextgen-7.3.10 k1c-ng-v1.7.0-xImage
cp k1c-ng-v1.7.0-rootfs.squashfs k1c-ng-v1.7.0-rootfs.squashfs
sha256sum k1c-ng-v1.7.0-xImage k1c-ng-v1.7.0-rootfs.squashfs > SHA256SUMS
```

Create `README-INSTALL.md` (short stock/K1C-NG install instructions) and zip
the two images, `SHA256SUMS`, the README and `tools/flash-slot2.sh` plus
`tools/usbboot/` into `k1c-ng-v1.7.0-release.zip`. Do not put the upstream
`datel-os-*` or upstream `.ota.img` files in a K1C-NG release.

## Tagging and publishing

The tag must be `vX.Y.Z` and match `DISTRO_VERSION`. Commit the version bump
and docs, push `main`, then create an annotated tag and the GitHub release
manually with the GitHub CLI:

```sh
git tag -a v1.7.0 -m "K1C-NG 1.7.0"
git push origin main v1.7.0
gh release create v1.7.0 \
  k1c-ng-v1.7.0-xImage k1c-ng-v1.7.0-rootfs.squashfs \
  SHA256SUMS k1c-ng-v1.7.0-release.zip \
  -R peva3/K1C-Next-Gen --title "K1C-NG v1.7.0" \
  --notes-file RELEASE-NOTES-v1.7.0.md --latest
```

After publishing, check that the release is visible and that the Moonraker
updater on a running K1C-NG reports it:

```sh
gh release view v1.7.0 -R peva3/K1C-Next-Gen
# K1C-NG before 1.7.0 reports available=true and latest=1.7.0; 1.7.0 reports up to date.
curl -s http://<printer-ip>/server/k1os/update
curl -s -X POST http://<printer-ip>/server/k1os/update/check
```

To install from the in-UI updater: Settings > System update, or for a kept
K1C-NG slot use `k1os-update install` over SSH with the two downloaded images.
The update writes the inactive slot, switches the boot marker and starts as a
trial; run `k1os-slot keep` (or `SLOT_KEEP` in Mainsail) after checking it.
A power cycle before keep returns to the previous slot.

## Installing on a stock K1C

Read [INSTALL.md](INSTALL.md) and [LIMITATIONS.md](LIMITATIONS.md) first. In
short:

1. Back up stock eMMC partitions p1..p8 off the printer and verify MD5 sums.
   See [INSTALL.md](INSTALL.md#back-up-the-emmc) (the backup list assumes stock
   boots slot 1; back up both slots p5..p8 if the printer boots slot 2).
2. Set up SSH key login on stock and confirm the running slot:
   `grep -o 'root=/dev/mmcblk0p[0-9]*' /proc/cmdline` — `p7` is slot 1,
   `p8` is slot 2. The flash script writes the *other* slot: use `SLOT=2` when
   stock runs slot 1, `SLOT=1` when stock runs slot 2 (some K1C units with
   stock 1.3.5.22 boot slot 2).
3. Run `tools/flash-slot2.sh` with `KERNEL=... ROOTFS=... PRINTER=...`
   (prefix `IDLE=1` on stock without Moonraker): `check`, `--write`,
   `--switch`, then a cold power cycle.
4. On the new system run `k1os-slot keep` (or `SLOT_KEEP` in Mainsail). The
   first cold start reflashes the three MCUs with K1C-NG open firmware.

Recovery if a new kernel does not reach systemd: USB mask-ROM boot
([tools/usbboot/README.md](../tools/usbboot/README.md)) can swap the slot
marker; the trial boot only protects after the first systemd service under the
stock bootloader.
