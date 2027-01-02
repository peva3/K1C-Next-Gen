# Releasing K1C-NG

This is the release guide for **peva3/K1C-Next-Gen**. Releases are produced manually from a clean checkout of `main` and published with the GitHub CLI — there are **no GitHub Actions workflows** in this repository. For the detailed local rootfs build and overlay commands, see [K1C-RELEASE.md](K1C-RELEASE.md).

## Release assets

Every release tag `vX.Y.Z` publishes these assets:

| Asset | Contents |
|---|---|
| `k1c-ng-vX.Y.Z-xImage` | Linux 7.4 beta kernel image for `mmcblk0p5`/`p6` (recipe pin: Linux 7.4.0 from `peva3/datel-linux` `feat/linux-7.4`, upstream PR #48). Same kernel for K1C (`lcm_id=3` ST7701) and K1 SE (`lcm_id=1` GC9503CV), though K1 SE hardware is not yet tested on 7.4. |
| `k1c-ng-vX.Y.Z-rootfs.squashfs` | Root filesystem for `mmcblk0p7`/`p8`: Klipper/Kalico (`zklippy`), wait-free Mainsail/Moonraker, K1C-NG touch UI, camera/Helix, power-loss recovery, chamber profiles, diagnostics, safety supervisor, slicer profiles and K1C-NG branding. |
| `SHA256SUMS` | SHA-256 sums for the xImage and rootfs; used by the in-UI updater. |
| `k1c-ng-vX.Y.Z-release.zip` | The xImage, rootfs, `SHA256SUMS`, `README-INSTALL.md`, `tools/flash-slot2.sh` and `tools/usbboot/` in one download for stock installs. |
| `k1c-ng-vX.Y.Z-zklippy-src.tar.gz` | Corresponding GPL-3.0 source for the zklippy binary in the image (from v1.7.5 onward; earlier releases reference the base release source). |
| `k1c-ng-vX.Y.Z-k1cng-ui-src.tar.gz` | Corresponding GPL-3.0 source for the touchscreen binary (`k1cng-ui`) in the image (from v1.7.5 onward; earlier releases reference the base release source). |

The rootfs is read-only SquashFS with a shared writable `/usr/data` (p10). Never include a bootloader (SPL/U-Boot), the RTOS `zero.bin`, or partition `mmcblk0p9` content in any release asset. The updater only accepts the `xImage`, rootfs and `SHA256SUMS` names above; the zip and source archives are ignored by the updater.

## Versioning

- Bump `DISTRO_VERSION` in `meta-creality-k1/conf/distro/k1os.conf` (and optionally `DISTRO_CODENAME`). The same version must be used in tags, release asset names, README examples, `README-INSTALL.md` and release notes.
- Tags are annotated `vX.Y.Z` and must point at the commit that builds the assets.
- Patch releases (v1.7.3, v1.7.5, ...) are appropriate for targeted fixes that keep the same kernel and base rootfs; bump the minor version when the kernel, rootfs build recipe, or feature set changes substantially.

## Build locally

1. Start from a verified base K1C-NG 1.6.3 rootfs archive (the base image is kept in the release build workspace; its checksum is recorded in K1C-RELEASE.md) and the kernel and kernel modules built from the recipe pin (Linux 7.4.0 beta from `peva3/datel-linux` `feat/linux-7.4`).
2. Stamp the release version and K1C-NG branding:

   ```sh
   python tools/rebrand-rootfs.py \
     --rootfs-in <base-or-assembled-rootfs.squashfs> \
     --output release-build-vX.Y.Z/k1c-ng-X.Y.Z-rebrand.squashfs \
     --tar-out release-build-vX.Y.Z/rebrand.tar \
     --sqfstar sqfstar --repo .
   ```

3. Apply all feature recipes, docs files, nginx/Moonraker/Klipper overrides and the Moonraker patch from `tools/rootfs-features.manifest`:

   ```sh
   python tools/rootfs-overlay.py \
     --rootfs-in release-build-vX.Y.Z/k1c-ng-X.Y.Z-rebrand.squashfs \
     --output release-build-vX.Y.Z/k1c-ng-vX.Y.Z-rootfs.squashfs \
     --tar-out release-build-vX.Y.Z/overlay.tar \
     --sqfstar sqfstar --repo . --manifest tools/rootfs-features.manifest
   ```

   `sqfstar` (squashfs-tools with xz) and GNU `patch` must be on `PATH`. `rootfs-overlay.py` patches existing files (for example Moonraker `file_manager.py`) without losing metadata.

4. Build or reuse the kernel: the K1C/K1 SE beta image uses Linux 7.4.0 merged from `datel-os/datel-linux` main and v7.4 (`feat/linux-7.4`, upstream PR #48) built with the recipe configuration plus `k1c-extra.cfg`. K1 SE GC9503 panel support is included upstream. Rootfs-only patch releases reuse the previous kernel image and its SHA-256.
5. Verify the rootfs before shipping: mount/read it with PySquashfsImage and check `/usr/lib/os-release` (`K1C-NG X.Y.Z (helix)`, `VERSION_ID`), `/etc/issue`, the patched Moonraker `file_manager.py`, nginx timeouts, safety/CLI files and permissions. Run the feature host tests under `meta-creality-k1/recipes-core/*/files/*_test.py`.

## Package and publish

```sh
# 1. Assemble release assets in a clean directory
mkdir -p release-vX.Y.Z
cp image/k1c-ng-vX.Y.Z-xImage release-vX.Y.Z/
cp release-build-vX.Y.Z/k1c-ng-vX.Y.Z-rootfs.squashfs release-vX.Y.Z/
cp release-vX.Y.Z-bundle-files/README-INSTALL.md release-vX.Y.Z/
cp -r tools/flash-slot2.sh tools/usbboot release-vX.Y.Z/tools/
( cd release-vX.Y.Z && sha256sum k1c-ng-vX.Y.Z-xImage k1c-ng-vX.Y.Z-rootfs.squashfs > SHA256SUMS )
# build the zip with xImage, rootfs, SHA256SUMS, README-INSTALL.md, tools/
# (see K1C-RELEASE.md for the exact zip command)

# 2. Commit and push docs/version bumps
git add -A
git commit -m "release: K1C-NG vX.Y.Z"
git push origin main

# 3. Tag and publish
git tag -a vX.Y.Z -m "K1C-NG vX.Y.Z"
git push origin vX.Y.Z
gh release create vX.Y.Z -R peva3/K1C-Next-Gen \
  --title "K1C-NG vX.Y.Z" --latest \
  --notes-file docs/RELEASE-NOTES-vX.Y.Z.md \
  release-vX.Y.Z/k1c-ng-vX.Y.Z-xImage \
  release-vX.Y.Z/k1c-ng-vX.Y.Z-rootfs.squashfs \
  release-vX.Y.Z/SHA256SUMS \
  release-vX.Y.Z/k1c-ng-vX.Y.Z-release.zip \
  <source tarballs when applicable>
```

4. Download the published assets back (`gh release download vX.Y.Z -R peva3/K1C-Next-Gen -D verify/`), confirm hashes match `SHA256SUMS`, test zip integrity, and record the release URL and hashes in `TODO.md` and `docs/K1C-RELEASE.md`.
5. Update the website (`site/index.html`) with the new version and publish it to GitHub Pages if the site changed (`tools/publish-site.sh --push`).

## Testing and rollback policy

- Run a trial install on real hardware before marking a release as recommended: write the inactive slot, reboot into the trial, verify version, systemd (`0 failed`), UI, Klipper ready, Moonraker warnings/failed components empty, camera, display mode (`lcm_id=3` 21522 kHz on K1C, `lcm_id=1` 23220 kHz on K1 SE), and an upload through nginx returns HTTP 201.
- Retest the upload path and safety supervisor on both printer models after any change to Moonraker/nginx or safety code.
- Keep the previous release in the other slot as the A/B fallback; only run `k1os-slot keep` after the trial passes. A failed trial can be returned to the previous slot by power-cycling before keep.
- No release replaces the stock bootloader or partition p9; the eMMC `p1`–`p8` stock backup should stay off-printer.

## Licensing

K1C-NG's own files are MIT. Releases must preserve GPL-3.0 source availability for zklippy and the touch UI. From v1.7.5 onward attach `k1c-ng-vX.Y.Z-zklippy-src.tar.gz` and `k1c-ng-vX.Y.Z-k1cng-ui-src.tar.gz` to the GitHub release and list them in [LICENSES.md](LICENSES.md) and the release notes.
