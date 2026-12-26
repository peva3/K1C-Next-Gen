# K1C-NG v1.7.0

First public K1C-NG release for the **Creality K1C** (2023 generation,
CR4CU220812S12). It is a fork of Datel OS 1.6.3 with Linux 7.3.10, K1C-NG
branding, and the new feature set built on 2026-12-26.

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.0-xImage` | 5,349,152 B | `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b` |
| `k1c-ng-v1.7.0-rootfs.squashfs` | 52,228,096 B | `5ffa6d3053cabe2046b6ea75ddab0d50046e033f8b506e055bba64a49d5f826b` |
| `SHA256SUMS` | — | checksums of the kernel and rootfs (used by the in-UI updater) |
| `k1c-ng-v1.7.0-release.zip` | 57,577,896 B | `04ef288be71ebdde2c4534ddd479eb4b47384ad32af8742b2606d2bff7825467` — both images, `SHA256SUMS`, install notes, `flash-slot2.sh` and USB recovery tool |

`k1c-ng-v1.7.0-rootfs.squashfs` reports `K1C-NG 1.7.0 (helix)`,
`VERSION_ID=1.7.0`, `BUILD_ID=20261226`. The kernel is Linux `7.3.10`
(unchanged from the previous K1C-NG build; U-Boot image `Linux-7.3.10`,
load/entry `0x80f00000`).

## What is in this release

- **OS:** K1C-NG (rebranded Datel OS 1.6.3), Linux 7.3.10, CDC-NCM USB
  Ethernet support (K1C RTL8156 adapter), zklippy (Kalico host), open MCU
  firmware, touchscreen `k1cng-ui`, Mainsail/Moonraker/nginx, camera/WebRTC,
  timelapse, Twitch stream, metrics and A/B trial/keep updates.
- **Power-loss recovery (experimental):** `k1os_powerloss` checkpoints every
  10 s and offers manual `POWERLOSS_RESUME` from the next complete layer,
  plus `POWERLOSS_STATUS/DISCARD/ENABLE/DISABLE/CHECKPOINT` and
  `k1os-powerloss`.
- **Opt-in chamber/material profiles:** disabled by default (important for
  K1 SE/open printers); when enabled, `CHAMBER_*` macros and `k1os-chamber`
  manage passive-enclosure heat soak and chamber-fan policy for PLA, PETG,
  TPU, ABS, ASA, PA and PC.
- **Diagnostics:** `DIAG_STATUS`, `DIAG_MESH`, and `k1os-diag`
  `status|mesh|analyze|resonance`, including pure-Python resonance CSV
  analysis and SVG graphs. `SHAPER_CALIBRATE` works; axis-twist/skew/
  `BED_MESH_CHECK` remain unavailable in zklippy.
- **Slicer profiles:** Cura 5.x definition and 8 presets (default PLA 0.20 is
  the field-tested Cura 5.14 profile from stock K1C/K1 SE), OrcaSlicer 2.3+
  bundle/JSON presets, PrusaSlicer 2.6+ config bundle. Files are installed at
  `/usr/share/k1c-ng/slicer-profiles/` and served at
  `http://<printer-ip>/slicer-profiles/`.
- **Safety supervisor:** `k1os_safety` runs by default and monitors chamber
  and MCU temperatures, heater overshoot/undershoot, sensor faults and
  Klipper/MCU link health, with buzzer/console/log alerts and a configurable
  critical action (`heaters_off` by default). `FAN_STATUS`/`FAN_HEALTH`
  report commanded fan outputs and honestly state that direct fan tachometer
  RPM feedback is unavailable on current open firmware/zklippy (see
  `docs/FAN-FEEDBACK.md`).
- **Fixes/improvements:** safety CLI endpoint/unwrapping fixes, LF-normalized
  rootfs scripts, and updated documentation including `docs/FEATURES.md`.

## Install

**Back up the stock eMMC first and read `docs/LIMITATIONS.md`.** This release
contains only the kernel and rootfs; it never touches the bootloader, the
RTOS or `mmcblk0p9`.

### From stock firmware

1. Back up stock partitions off-printer and verify MD5s. Back up both slots
   (`p1..p8`) because stock K1C 1.3.5.22 may boot slot 2 (`p8`), not only slot
   1 (`p7`).
2. Set up SSH key login on stock (Creality's published root password; copy
   your key to `/root/.ssh/authorized_keys`). Check the running slot:
   `grep -o 'root=/dev/mmcblk0p[0-9]*' /proc/cmdline` — `p7` = slot 1,
   `p8` = slot 2.
3. Write the *other* slot with `tools/flash-slot2.sh` (included in the zip and
   repository). Use `SLOT=2` when stock runs slot 1, or `SLOT=1` when stock
   runs slot 2; prefix `IDLE=1` on stock without Moonraker:
   `IDLE=1 SLOT=<other> KERNEL=... ROOTFS=... PRINTER=root@<printer-ip>
   tools/flash-slot2.sh --write`, then `--switch` with the same arguments.
   Cold power-cycle the printer.
4. The new system starts as a trial. Open `http://<printer-ip>/` or SSH and
   run `SLOT_KEEP` / `k1os-slot keep` once satisfied. A power cycle before keep
   returns to the previous slot. Cold start reflashes the three MCUs with open
   firmware.

### From K1C-NG

Keep the running slot, then use **Settings > System update** on the
touchscreen/Mainsail (the updater now finds this release and its assets), or
install over SSH with `k1os-update install <xImage> <rootfs>`, reboot as a
trial and keep the new slot.

Recovery if a kernel does not reach systemd: USB mask-ROM boot and marker
swap, see `tools/usbboot/README.md` in the zip/repository.

## Known limitations and verification notes

- No full print has been run on K1C-NG yet. Power-loss resume, chamber heat
  soak, diagnostics resonance motion, and safety critical cutout are
  unit-tested; their live hardware tests are limited to dummy-checkpoint
  handling, chamber enable/disable fan target, status/mesh/analyze, and idle
  safety monitoring.
- CPU runs at 912 MHz (1200 MHz produces rare wrong double-precision results
  on the X2000). Upstream 7.3.10 known issues: USB controller soft-reset hang
  ~1/45 boots, no CPU hotplug/suspend, 2–4 spurious interrupts per boot.
- Stock bootloader has no boot counter; trial boot protects after systemd
  starts. Physical mask-ROM recovery and serial console are not yet tested on
  our K1C.
- Fan tachometer RPM is not available in the current open firmware/zklippy.
- OrcaSlicer and PrusaSlicer profiles were statically validated but not yet
  sliced in their GUIs/printed; Cura baseline is field-tested.
- Full from-source Yocto image build still needs the private `zklippy` and
  `datel-ui` repositories. K1C-NG rootfs is built from the public Datel OS
  v1.6.3 release rootfs plus Linux 7.3.10 modules/kernel and the K1C-NG
  feature overlay; see `docs/K1C-RELEASE.md` and `docs/K1C-UPGRADE.md`.
- Licensing: K1C-NG code is MIT. The rootfs includes GPL components from Datel
  OS 1.6.3; `zklippy` and `datel-ui` source for the binary versions in the
  base rootfs are published with the upstream Datel OS v1.6.3 release
  (`datel-os-v1.6.3-zklippy-src.tar.gz`, `datel-os-v1.6.3-datel-ui-src.tar.gz`
  at `https://github.com/datel-os/datel-os/releases/tag/v1.6.3`). No
  bootloader, RTOS or `mmcblk0p9` content is included.

Full documentation: `README.md`, `docs/FEATURES.md`, `docs/K1C-RELEASE.md`,
`docs/SLICER-PROFILES.md`, `docs/FAN-FEEDBACK.md`, `docs/LIMITATIONS.md`.
