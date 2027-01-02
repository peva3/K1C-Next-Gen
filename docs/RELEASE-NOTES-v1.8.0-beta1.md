# K1C-NG v1.8.0-beta1 (Linux 7.4.0 beta)

Pre-release of the Linux 7.4 kernel work for **K1C-NG** on the Creality K1C
and K1 SE. It carries the same feature set and review-fix backports as the
stable v1.7.7 release, with the kernel upgraded to a clean merge of
`datel-os/datel-linux` main (Linux 7.3.11 plus K1/K1C/K1 SE support) and
upstream Linux v7.4. The kernel source is on `peva3/datel-linux` branch
`feat/linux-7.4` at commit `95538ea176a8a68d3da8393433638deba92ad6ab`,
opened as upstream pull request
[datel-os/datel-linux#48](https://github.com/datel-os/datel-linux/pull/48);
the repository also keeps the stable Linux 7.3.11 recipe. The new
`linux-x2000_7.4.bb` recipe adds no layer kernel patches beyond the fork's
`k1c-extra.cfg` (USB CDC-NCM for the K1C USB Ethernet adapter).

**This is a beta release.** It was validated on a K1C; K1 SE hardware has not
been tested on Linux 7.4 yet. Linux 7.4 is not an LTS release (7.3 is the LTS
Datel OS tracks), and the tree is based on the v7.4 tag rather than a 7.4.y
stable branch. The GitHub release is marked as a pre-release, so the in-UI
updater does not offer it as a stable update; install it manually.

## Changes

- **Linux 7.4.0 beta kernel.** Clean merge of `datel-linux` main (7.3.11 +
  K1 support, including the K1 SE GC9503CV panel) with v7.4. Datel changes in
  the moved DRM fbdev helper (the `pan_x`/`pan_y` fix), the Ingenic 8250
  serial driver, X2000 clock/OST/irqchip/DPU/Helix/panel/MMC/USB/watchdog
  support are preserved. Kernel config: no changed values among the 2,926
  shared options; 42 new symbols (compiler probes and disabled drivers) and
  12 removed upstream options.
- **Rootfs 1.8.0-beta1 (helix).** Assembled from the verified 1.6.3 base
  plus the 7.4.0 kernel and modules and the current feature overlay. All
  v1.7.7 reliability fixes (safety warnings-only default and target-lowering
  cool-down fix, opt-in power-loss recovery, chamber profiles, diagnostics
  worker-thread analysis, atomic Moonraker metadata rewrite, fsck ordering,
  usbboot re-enumeration, Cura-only repository profile, MCU recovery
  refinements) remain.
- **Docs and recipes.** `linux-x2000_7.4.bb`, machine preference `7.4%`,
  kernel source/license/development notes and `K1C-RELEASE.md` record the
  beta kernel and its provenance.

## Verification on K1C

Tested on a K1C, Linux 7.4.0 from slot 2 (trial boot, kept boot, and after
the tests):
- Boot to SSH in 32-41 s; systemd running with 0 failed units; kernel
  untainted; no Oops/panic; boot log comparison against 7.3.10 on the same
  printer showed no new kernel warnings.
- Display ST7701 `lcm_id=3` at 480x800 21522 kHz; Goodix touch; framebuffer
  480x1600; CPU clock 912 MHz.
- Warm two-thread FPU test at 912 MHz for 300 s: 263,348 rounds, 0 wrong
  results.
- Camera and USB Ethernet (`cdc_ncm`): 2 MB MJPEG stream in 2.49 s, 25/25
  snapshots valid; 16 MiB SFTP transfer matched MD5; `dwc2 XactErr` messages
  on camera start also occur on 7.3.10 and are non-fatal.
- eMMC HS200 16 MiB write/read matched MD5; `/dev/hwrng` works; watchdog
  active with 30 s timeout, 10 s pretimeout, panic governor; `/usr/data`
  mounted rw.
- G28, rapid moves, bed-mesh probing, fan outputs, heating to 200 C nozzle
  and 60 C bed with stable control, extrusion, a full
  `START_PRINT`/`END_PRINT` 40 mm test print, chamber profile enable/disable
  and Klipper restart completed; all three MCUs clean; Moonraker warnings and
  failed components empty; Mainsail and nginx upload (HTTP 201) work.
- Live A/B against 7.3.10 in slot 1: comparable boot time, camera stream,
  USB Ethernet throughput, eMMC speed, IRQ rate and CPU idle; 39/39 boot and
  service checks passed on repeated boots.

Not tested on 7.4: K1 SE and K1 Max hardware; watchdog pretimeout/panic reset
intentionally triggered; mask-ROM recovery (unchanged from earlier releases).

## Download

| Asset | Size | SHA-256 |
|---|---:|---|
| `k1c-ng-v1.8.0-beta1-xImage` | 5,385,808 B | `ca512536cc0398e3e39ef1551c3e4d71a40a0b84258245f259f368da8b275eb5` |
| `k1c-ng-v1.8.0-beta1-rootfs.squashfs` | 52,342,784 B | `4d929b2455b85aad05301042a1abd51a7dad0ed010992e60a023f28031a2150d` |
| `SHA256SUMS` | 195 B | `8f8a08a35d8ce2bddc4aa4102571d6055f8fed54e5468dd9cbc89f2dcad35190` |
| `k1c-ng-v1.8.0-beta1-release.zip` | 57,734,319 B | `283ec060bb621bfda374bd2db52f5200ab74c33bb61d6fc321843faa27a8d2f9` |
| `k1c-ng-v1.8.0-beta1-zklippy-src.tar.gz` | 2,460,445 B | `53363b432ea364a0a7677d231802bd2ae11b294426007e4c5cdabc59e0604f05` |
| `k1c-ng-v1.8.0-beta1-k1cng-ui-src.tar.gz` | 611,450 B | `d3931231b56334c168f93eb83d6a812634926c6fa897b83d91bcf68aac57b7b6` |

The rootfs reports `K1C-NG 1.8.0-beta1 (helix)` and `BUILD_ID=20270102`.
Verify with `sha256sum -c SHA256SUMS`. GPL source archives are rolled forward
unchanged from v1.7.7 because the `zklippy` and `k1cng-ui` binaries are
unchanged. No bootloader, RTOS or `mmcblk0p9` content is included.

## Installing

This beta is not offered by the stable update channel. Install manually into
the inactive slot with `k1os-update install <xImage> <rootfs>` or
`tools/flash-slot2.sh` after unzipping the release; the new system starts as
a trial and `k1os-slot keep` keeps it. Keep the previous slot as the A/B
fallback. See `README-INSTALL.md` in the release zip and `docs/INSTALL.md`.
