<img src="docs/logo.svg" width="96" align="right" alt="K1C-NG">

# K1C-NG

**Independent open firmware for the Creality K1C and K1 SE.** K1C-NG replaces the stock system with a current Linux kernel, Klipper on open MCU firmware, the touch screen, Mainsail/Moonraker and a hardware-encoded camera — while keeping an A/B slot to fall back to the previous system.

**Latest release: [v1.7.7](https://github.com/peva3/K1C-Next-Gen/releases/latest)** · Linux 7.3.10 · K1C + K1 SE · MIT and GPL
**Beta release: [v1.8.0-beta1](https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.8.0-beta1)** · Linux 7.4.0 beta · tested on K1C; K1 SE not yet tested on 7.4

K1C-NG is developed and released at **[peva3/K1C-Next-Gen](https://github.com/peva3/K1C-Next-Gen)**. The project notes the base codebase it started from in [docs/LICENSES.md](docs/LICENSES.md) and in the source files of the image; day-to-day development, downloads, issues and documentation live here.

## Highlights

- **Linux 7.4 beta** for the Ingenic X2000 (MIPS32r2, FP64/NaN-2008), with K1C/K1 SE board support and a two-panel display driver. The repository keeps the stable Linux 7.3.11 recipe and adds the beta Linux 7.4.0 recipe, which points at the `peva3/datel-linux` `feat/linux-7.4` branch (upstream PR #48) until that kernel change is merged.
- **Klipper with open firmware on all three MCUs** (mainboard, nozzle/toolhead, bed leveling) through Kalico and the native `zklippy` host, including load-cell probing, input shaping (`SHAPER_CALIBRATE`), phase correction and PID calibration.
- **K1C and K1 SE touchscreen support**: ST7701 (`lcm_id=3`) on K1/K1C and GC9503CV (`lcm_id=1`) on K1 SE, with GT911 touch. The K1C-NG touch UI (`k1cng-ui`) replaces the stock interface with print controls, temperature graphs, file thumbnails, guided filament loading, calibration, settings and first-start self-check.
- **Mainsail + Moonraker** in the browser, preconfigured with the printer name, camera and K1C-NG theme.
- **Camera, timelapse and Twitch**: MJPEG/WebRTC snapshots and video encoded on the X2000's Helix hardware encoder; timelapses rendered on the printer.
- **Power-loss recovery**: opt-in checkpointing of the active print to `/usr/data/k1os/powerloss` every 10 seconds and manual `POWERLOSS_RESUME` at the next saved Z/layer after a power loss (disabled by default until validated on real prints; auto-resume off).
- **Safety supervisor** (`k1os_safety`): monitors chamber and MCU temperatures, heater overshoot/undershoot, sensor faults, Klipper disconnects and MCU serial errors; logs, beeps and prints console messages. It only monitors and warns by default (`critical_action: none`); `heaters_off` / `emergency_stop` are opt-in after checking thresholds over real prints. Heater-off cool-down during the start sequence is ignored.
- **Opt-in chamber and material profiles** (`k1os-chamber`): default **off** so open-frame K1 SE printers are unaffected; when enabled, provides PLA/PETG/TPU/ABS/ASA/PA/PC guidance, chamber fan policy, venting and bounded heat-soak support for the K1C's passive enclosure.
- **Mechanical diagnostics** (`k1os-diag`): resonance CSV analysis with SVG plots, bed-mesh checks, status summary. Zklippy-supported features only — Python Klipper extras are not loaded.
- **Slicer profile**: a Cura 5.14 PLA 0.20 profile and Creality K1C printer definition in [`profiles/`](profiles/) (not installed on the printer; see [docs/SLICER-PROFILES.md](docs/SLICER-PROFILES.md)). The settings were field-tested on stock K1C/K1 SE firmware, but the profile has not yet been printed on K1C-NG.
- **Reliable large uploads**: nginx and Moonraker let Cura object processing continue in the background for upload-only requests, so a 37 MB G-code upload returns HTTP 201 in seconds instead of timing out; upload-and-start waits for metadata before starting the print.
- **Reliability and safety hardening**: Tornado HTTP error responses fixed, safety critical actions fall back to direct emergency stop if queued G-code is stuck, first-boot load-cell zeroing and warm-reboot MCU recovery are automatic, `/usr/data` is checked before mount, and the updater waits while calibration or macros are running.
- **Safe A/B updates**: two system slots; a new release starts as a trial and a power cycle returns to the previous slot until you keep it. Updater checks GitHub releases in this repository.
- **Stays up**: hardware watchdog, zram compressed swap, journal retained across reboots and a flight recorder of the moments before Klipper stops.

## The screen

`k1cng-ui` on the K1C and K1 SE's 800×480 touchscreen: the print in progress one touch away, files with thumbnails, control, guided filament loading, calibration, settings and system updates.

<table>
<tr>
<td><img src="site/screenshots/home-printing.png" width="400" alt="K1C-NG touchscreen home while printing"><br>Home while printing</td>
<td><img src="site/screenshots/home.png" width="400" alt="K1C-NG touchscreen home ready to print"><br>Home, ready to print</td>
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

## Supported hardware

| Printer | Board | Display (`lcm_id`) | Status |
|---|---|---|---|
| Creality K1C (2023) | CR4CU220812S12, Ingenic X2000, 214 MB RAM | ST7701 480×800 (`lcm_id=3`) | Supported and tested on our K1C |
| Creality K1 SE | CR4CU220812S12, Ingenic X2000, open frame (no chamber/fans) | GC9503CV 480×800 (`lcm_id=1`) | Supported from v1.7.2; display and GT911 touch verified |
| Other K1/K1C revisions | S11/S12, other panels | Only `lcm_id=1` and `lcm_id=3` are driven | Review [docs/LIMITATIONS.md](docs/LIMITATIONS.md) before flashing |

K1C and K1 SE share the same mainboard family, partition layout, three MCUs, load cells, ADXL345, camera and 220×220×250 mm CoreXY mechanics. The K1C adds an enclosed chamber with passive heating, chamber/exhaust fans and a chamber thermistor; K1 SE has no chamber hardware and K1C-NG's chamber feature remains disabled by default there.

## Quick start

1. **Read** [docs/LIMITATIONS.md](docs/LIMITATIONS.md) and [docs/INSTALL.md](docs/INSTALL.md). Back up the stock eMMC (`p1`–`p8`) off-printer and verify MD5s before writing anything.
2. **Download** a release from [Releases](https://github.com/peva3/K1C-Next-Gen/releases):
   - `k1c-ng-v1.8.0-beta1-xImage` — kernel for slot 1 (`mmcblk0p5`) or slot 2 (`mmcblk0p6`)
   - `k1c-ng-v1.8.0-beta1-rootfs.squashfs` — root filesystem for slot 1 (`mmcblk0p7`) or slot 2 (`mmcblk0p8`)
   - `k1c-ng-v1.8.0-beta1-release.zip` — both images plus `SHA256SUMS`, install notes, flashing script and USB recovery helper
   - `SHA256SUMS` — checksums used by the updater
3. **Check which slot stock boots**: `grep -o 'root=/dev/mmcblk0p[0-9]*' /proc/cmdline` on stock. `p7` = slot 1, `p8` = slot 2. Stock K1C 1.3.5.22 and K1 SE usually boot slot 2, so write **slot 1**.
4. **Flash the inactive slot** over SSH with `tools/flash-slot2.sh` (`SLOT=1`, `IDLE=1` on stock, `--write` then `--switch`); see [docs/INSTALL.md](docs/INSTALL.md) for full commands and the newer updater path.
5. **Cold power-cycle** the printer so the open MCU firmware is loaded. K1C-NG starts as a trial; open `http://<printer-ip>/` or use the screen, check it works, then run `SLOT_KEEP` / `k1os-slot keep`. Before keep, power-cycling returns to the previous slot.

Already running K1C-NG Keep the running slot first (`k1os-slot keep`), then update from **Settings → System update** or `POST /server/k1os/update/check` followed by `/server/k1os/update/install` on port 7125. The updater downloads `k1c-ng-<tag>-xImage`, `k1c-ng-<tag>-rootfs.squashfs` and `SHA256SUMS` from this repository, verifies them, writes the inactive slot and sets up a trial boot.

## Documentation

- [Installation and recovery](docs/INSTALL.md)
- [Features and maintenance commands](docs/FEATURES.md)
- [Limitations and known behaviour](docs/LIMITATIONS.md)
- [Klipper/Kalico/zklippy and calibration](docs/KALICO.md)
- [Slicer profiles](docs/SLICER-PROFILES.md)
- [Diagnostics and logging](docs/DIAGNOSTICS.md)
- [K1C port and upgrade notes](docs/K1C-PORT.md), [K1 SE port report](docs/K1SE-PORT.md)
- [Release guide](docs/RELEASE.md) and [version history](docs/HISTORY.md)
- Full index: [docs/README.md](docs/README.md)

## Repository layout

| Path | Contents |
|---|---|
| `meta-creality-k1/` | Yocto layer: machine/distro config, kernel recipe and K1C-NG patches, Klipper/zklippy metadata, Moonraker, Mainsail, touch UI, service packages (`k1os-powerloss`, `k1os-chamber`, `k1os-diagnostics`, `k1os-safety`) |
| `profiles/` | The Creality K1C Cura 5.14 profile and its installer helper |
| `tools/` | `flash-slot2.sh`, `assemble-rootfs.py`, `rebrand-rootfs.py`, `rootfs-overlay.py`, `usbboot/`, `fptest/`, site/release helpers |
| `hardware/` | Stock device tree, module parameters, GPIO state and display reference |
| `docs/` | Documentation |
| `site/` | Project website (published to GitHub Pages) |

## Building and releases

K1C-NG releases are built manually and published with `gh` — there are no GitHub Actions workflows. The beta kernel is built from Linux 7.4.0 merged with `datel-os/datel-linux` main (K1 support, including the K1 SE GC9503 panel) plus `k1c-extra.cfg`; the rootfs is assembled from a verified base K1C-NG 1.6.3 rootfs, rebranded, and overlaid with this repository's feature files. The exact local build, test and release steps are in [docs/K1C-RELEASE.md](docs/K1C-RELEASE.md) and [docs/RELEASE.md](docs/RELEASE.md). GPL source archives for the binary components from the base image are attached to the releases alongside the images where required.

## License

K1C-NG's own code, recipes, scripts, documentation and artwork are MIT-licensed ([LICENSE](LICENSE)). The image includes Linux, Kalico, zklippy, Moonraker, Mainsail, k1cng-ui and other components under their own licenses; see [docs/LICENSES.md](docs/LICENSES.md). Creality and K1C/K1 SE are trademarks of their respective owner; K1C-NG is an independent project and is not affiliated with or endorsed by Creality.
