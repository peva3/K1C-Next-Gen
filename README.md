<img src="docs/logo.svg" width="96" align="right" alt="K1C-NG">

# K1C-NG

> **K1C Next Gen / K1C-NG fork:** experimental fork of the upstream
> open-source firmware for the Creality K1C/K1 SE (S12 board, Ingenic X2000).
> **K1C-NG 1.7.4 is released** with Linux 7.3.10, K1C-NG branding, power-loss
> recovery, opt-in chamber profiles, diagnostics, safety supervision,
> Cura/OrcaSlicer/PrusaSlicer profiles, **K1 SE display support**
> (`lcm_id=1` GC9503CV alongside the K1/K1C `lcm_id=3` ST7701 panel),
> non-blocking large uploads and a safety-overshoot cool-down fix. See
> [docs/FEATURES.md](docs/FEATURES.md), [docs/K1SE-PORT.md](docs/K1SE-PORT.md)
> and [docs/K1C-RELEASE.md](docs/K1C-RELEASE.md). Our K1C and K1 SE both run
> K1C-NG OS with Linux 7.3.10 from kept slot 2, with the previous K1C-NG image
> in slot 1 as the A/B fallback. See [TODO.md](TODO.md) and
> [docs/K1C-PORT.md](docs/K1C-PORT.md) for probe findings, upgrade evidence,
> recovery plan and remaining checks.

**Open firmware for the Creality K1/K1C.** K1C-NG is based on the upstream
open firmware project: a current Linux kernel, Klipper with open firmware on
every microcontroller, the touch screen, Mainsail, and a camera that streams
from the printer's own video encoder.

Upstream website: **[datel-os.github.io/datel-os](https://datel-os.github.io/datel-os/)** | K1C-NG downloads: **[Releases](https://github.com/peva3/K1C-Next-Gen/releases)** | Source: **[peva3/K1C-Next-Gen](https://github.com/peva3/K1C-Next-Gen)**

## Features

- **Linux 7.3.10** for the K1/K1C's Ingenic X2000, from [datel-os/k1-linux](https://github.com/datel-os/k1-linux), with CDC-NCM Ethernet support for the K1C's USB Ethernet adapter.
- **Klipper** with the K1's own MCU firmware built from source on all three microcontrollers, the load-cell probe and input shaping, `SHAPER_CALIBRATE` on the printer. The host is zklippy, Klipper's host as one native program.
- **Touch screen** with k1cng-ui (K1C-NG's rebranded touch screen): the print in progress one touch away with a progress ring, temperature graphs, files with thumbnails, control, guided filament loading, calibration, Wi-Fi and settings, all on the printer.
- **First-start guide** like the stock firmware's: network, then a self-check that levels the bed, calibrates the input shaper and tunes the nozzle (about 11 minutes).
- **Mainsail and Moonraker** in the browser, set up with the printer's name and camera on the first start.
- **Camera** as snapshots and low-latency WebRTC video, encoded by the X2000's hardware encoder; works in Mainsail and OrcaSlicer.
- **Timelapse** rendered on the printer by the same hardware encoder.
- **Twitch live stream** with print status, temperatures and statistics in the picture, controlled from Mainsail.
- **Buzzer** on the mainboard (`gpio-leds` on `PC20`): automatic print-finished and error beep rhythms, `M300` / `BEEP` macros, and `k1os-beep` over SSH.
- **Safe updates.** Two system slots: a new version starts as a trial, and a power cycle brings the previous one back until you keep it (on the screen, or `SLOT_KEEP` in Mainsail's console).
- **Updates from the screen.** Settings > System update downloads the latest release, checks it and writes it into the other slot; restart, and keep it once it runs.
- **Beeps.** The board's buzzer sounds when a print finishes or fails, and `M300` and `BEEP` work in macros.
- **Phase correction** of the X and Y motors: `PHASE_CORRECTION_CALIBRATE` measures each motor's periodic microstep error with the toolhead's accelerometer (about 12 minutes), and from then on the timing of the steps cancels it: smoother walls, quieter motion. A port of [klipper-phase-correction](https://github.com/tetsu97/klipper-phase-correction).
- **Prometheus metrics**, off by default: one switch on the screen or in Mainsail, and port 9101 serves the printer (temperatures, MCU load, step lead, print progress) and the system.
- **Power-loss recovery:** checkpoints the running print to `/usr/data/k1os/powerloss`, announces an interrupted file on boot, and resumes manually from the next complete layer (`POWERLOSS_STATUS/RESUME/DISCARD`, `k1os-powerloss`); `auto_resume` stays off by default.
- **Opt-in chamber/material profiles:** PLA/PETG/TPU/ABS/ASA/PA/PC fan policies and bounded heat-soak waits, disabled by default (K1 SE has no enclosure) and switched on with `CHAMBER_ENABLE`/`k1os-chamber enable`.
- **Vibration and mesh diagnostics:** `DIAG_STATUS`, `DIAG_MESH` and `k1os-diag` report temps, MCUs, TMC flags, input shaper, load-cell probe and bed-mesh quality, and analyse Klipper resonance CSVs into X/Y comparison graphs and shaper suggestions.
- **Slicer profiles out of the box:** Cura, OrcaSlicer and PrusaSlicer presets at `/usr/share/k1c-ng/slicer-profiles/` and `http://<printer-ip>/slicer-profiles/`, based on the field-tested Cura K1C/K1 SE PLA profile.
- **Safety supervisor:** the `k1os_safety` Moonraker component watches chamber/MCU temperature, heater overshoot/undershoot, sensor faults and Klipper/MCU link health from the stock sensors, with buzzer/console/journal alerts and a conservative configurable critical action (`heaters_off` by default).
- **Stays up.** Hardware watchdog, compressed swap, a flight recorder of the last minutes before Klipper stops, the journal kept across a reboot. Fan tachometer RPM feedback is not available on the current zklippy/open MCU firmware; `FAN_STATUS`/`FAN_HEALTH` report commanded outputs and why (see [docs/FAN-FEEDBACK.md](docs/FAN-FEEDBACK.md)).

## The screen

datel-ui on the K1's 800×480 panel:

<table>
<tr>
<td><img src="site/screenshots/home-printing.png" width="400" alt="Home while printing"><br>Home while printing</td>
<td><img src="site/screenshots/home.png" width="400" alt="Home, ready to print"><br>Home, ready to print</td>
</tr>
<tr>
<td><img src="site/screenshots/print.png" width="400" alt="Print: the files"><br>Print: the files</td>
<td><img src="site/screenshots/control.png" width="400" alt="Control"><br>Control</td>
</tr>
<tr>
<td><img src="site/screenshots/filament.png" width="400" alt="Filament"><br>Filament</td>
<td><img src="site/screenshots/settings.png" width="400" alt="Settings"><br>Settings</td>
</tr>
<tr>
<td><img src="site/screenshots/temperature.png" width="400" alt="Setting a temperature"><br>Setting a temperature</td>
<td><img src="site/screenshots/setup.png" width="400" alt="First-start guide: the self-check"><br>First-start guide: the self-check</td>
</tr>
<tr>
<td><img src="site/screenshots/update.png" width="400" alt="System update"><br>System update</td>
<td></td>
</tr>
</table>

## Before you install

- A Creality K1 with mainboard CR4CU220812S11 or S12 on stock firmware 1.3.x, and root access over SSH (Creality's rooting guide gives the password).
- K1C-NG is tested on a K1C and a K1 SE. Read [the limitations](docs/LIMITATIONS.md) first: the touchscreen supports the two known panels (`lcm_id=3` ST7701 on K1/K1C and, since v1.7.2, `lcm_id=1` GC9503CV on K1 SE); on another panel it stays dark after the boot logo and Mainsail works as usual.
- Back up the stock eMMC, see [docs/INSTALL.md](docs/INSTALL.md#back-up-the-emmc).

## Install

Download the latest K1C-NG release from
[peva3/K1C-Next-Gen releases](https://github.com/peva3/K1C-Next-Gen/releases/latest):

- `k1c-ng-vX.Y.Z-xImage` — Linux 7.3.10 kernel;
- `k1c-ng-vX.Y.Z-rootfs.squashfs` — K1C-NG root filesystem;
- `SHA256SUMS` — checksums (also used by the in-UI updater);
- `k1c-ng-vX.Y.Z-release.zip` — the same images plus checksums, an install
  README and the flash/recovery tools.

Read [docs/K1C-RELEASE.md](docs/K1C-RELEASE.md) and
[docs/LIMITATIONS.md](docs/LIMITATIONS.md) before installing, and back up the
stock eMMC.

### From stock firmware

1. **Back up the stock eMMC** (`p1..p8` for a slot-2 stock; at least the
   inactive slot and `/usr/data` data you care about); verify MD5s and keep
   the copies off-printer. See [docs/INSTALL.md](docs/INSTALL.md#back-up-the-emmc).
2. **Set up SSH key login on stock** and check which slot it boots:
   `grep -o 'root=/dev/mmcblk0p[0-9]*' /proc/cmdline` — `p7` is slot 1,
   `p8` is slot 2 (some K1C units with 1.3.5.22 boot slot 2). The flash script
   writes the *other* slot: use `SLOT=2` if stock runs slot 1, `SLOT=1` if it
   runs slot 2. Use `IDLE=1` on stock without Moonraker.
3. Write and switch with `tools/flash-slot2.sh` (or the copy in the release
   zip):

   ```bash
   # stock running slot 1 (root=/dev/mmcblk0p7): target slot 2
   SLOT=2 KERNEL=k1c-ng-v1.7.4-xImage ROOTFS=k1c-ng-v1.7.4-rootfs.squashfs \
     PRINTER=root@<printer-ip> tools/flash-slot2.sh --write
   SLOT=2 KERNEL=k1c-ng-v1.7.4-xImage ROOTFS=k1c-ng-v1.7.4-rootfs.squashfs \
     PRINTER=root@<printer-ip> tools/flash-slot2.sh --switch
   # if stock runs slot 2 instead, use SLOT=1 and the same two commands
   ```

   Then **power the printer off and on** (cold start reflashes the MCUs to open
   firmware). The new system starts as a trial; open `http://<printer-ip>/`
   and run `SLOT_KEEP` (or `k1os-slot keep` over SSH) when you are happy.
   Before keep, a power cycle returns to the previous slot.
4. Recovery if a new kernel does not reach systemd: USB mask-ROM boot and
   marker swap, see [tools/usbboot/README.md](tools/usbboot/README.md).

### Updating K1C-NG

Keep the running slot first (`k1os-slot keep`); use **Settings > System
update** on the screen/Mainsail, or over SSH `POST
http://<printer-ip>/server/k1os/update/check` then `/server/k1os/update/install`
(or `k1os-update install <xImage> <rootfs.squashfs>`). The update writes the
inactive slot and starts as a trial; keep it after checking. See
[docs/K1C-RELEASE.md](docs/K1C-RELEASE.md) for the full release/build process
and [docs/INSTALL.md](docs/INSTALL.md) for the upstream K1C-NG install
details.

## More

- [Documentation](docs/README.md): installation, Klipper and calibration, camera, Twitch, diagnostics, hardware, building.
- [What each version brought](docs/HISTORY.md).
- Build it yourself: Docker and `./build.sh`, see [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).
- Licensing: our code is MIT; the image contains Linux, Klipper, Moonraker, Mainsail, LVGL and more under their own licenses, see [docs/LICENSES.md](docs/LICENSES.md).
