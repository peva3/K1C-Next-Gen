# Datel OS documentation

## Documents

| Document | Contents |
|---|---|
| [INSTALL.md](INSTALL.md) | Backup, flashing, trial boot, both slots, going back to stock, recovery |
| [K1C-PORT.md](K1C-PORT.md) | K1C Next Gen / K1C-NG: K1 vs K1C probe findings, upgrade and rebrand results, and the debug/recovery plan |
| [K1C-UPGRADE.md](K1C-UPGRADE.md) | K1C-NG upgrade record: image hashes, local rootfs/rebrand tools, install and verification results |
| [K1SE-PORT.md](K1SE-PORT.md) | K1 SE compatibility probe, v1.7.1 install, backup/sanity results, and the unsupported GC9503/lcm_id=1 panel caveat |
| [K1C-RELEASE.md](K1C-RELEASE.md) | K1C-NG release assets, local build/tag/publish process, updater naming and stock install notes |
| [FEATURES.md](FEATURES.md) | New K1C-NG features: power-loss recovery, opt-in chamber profiles, vibration/mesh diagnostics, slicer profiles, safety supervisor, fan tach status |
| [FPU-CLOCK-RESEARCH.md](FPU-CLOCK-RESEARCH.md) | Why the X2000 makes rare wrong double-precision results at 1200 MHz, evidence from other X2000 boards and our K1C test, and options for keeping the clock |
| [FAN-FEEDBACK.md](FAN-FEEDBACK.md) | Fan tachometer pins and stock/open-firmware/zklippy evidence: why direct RPM feedback is unavailable and what is provided instead |
| [SLICER-PROFILES.md](SLICER-PROFILES.md) | Cura, OrcaSlicer and PrusaSlicer profiles, field-tested Cura PLA baseline, installation helpers, limits and validation |
| [BOOTLOADER.md](BOOTLOADER.md) | How the stock bootloader starts the printer, and an open one with a boot counter: what ran on the reference printer, how it was written and the way back |
| [KALICO.md](KALICO.md) | The Klipper host (zklippy) and the MCU firmware: configuration conversion, probe and input shaper calibration, fans |
| [CAMERA.md](CAMERA.md) | Camera settings, OrcaSlicer, timelapse |
| [BUZZER.md](BUZZER.md) | The on-board buzzer: print notifications, `M300` and `BEEP`, `k1os-beep` |
| [TWITCH.md](TWITCH.md) | Twitch live stream: setup, Mainsail dialog, overlay, automatic title |
| [DIAGNOSTICS.md](DIAGNOSTICS.md) | Watchdog, the journal after a hang and on another machine, the health line, the flight recorder, the CPU clock and floating point, what happens out of memory |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Layer layout, build, kernel and image internals, design decisions |
| [HARDWARE.md](HARDWARE.md) | K1 hardware as found on the stock system: partitions, pins, peripherals |
| [RELEASE.md](RELEASE.md) | Release files, the build runner, cutting a release |
| [NOTES.md](NOTES.md) | Engineering log: findings and measurements by date |
| [LIMITATIONS.md](LIMITATIONS.md) | What to know before installing |
| [HISTORY.md](HISTORY.md) | What each version brought, and what ran before each release |
| [LICENSES.md](LICENSES.md) | Licences of the components in the image |

## Repository layout

| Path | Contents |
|---|---|
| `meta-creality-k1/` | The Yocto layer: machine and distro, kernel recipe with the K1 device tree, printer software, K1C-NG branded services |
| `kas-creality-k1.yml` | kas configuration of the build |
| `build.sh` | Builds in Docker |
| `tools/` | `flash-slot2.sh` (install over SSH), `assemble-rootfs.py` / `rebrand-rootfs.py` / `rootfs-overlay.py` + `rootfs-features.manifest` (local K1C-NG rootfs build/rebrand/feature overlay), `release.sh`, `shaper-fit.sh`, `rtos-splash.py`, `usbboot/`, `fptest/` |
| `profiles/` | Cura, OrcaSlicer and PrusaSlicer slicer presets and validation/install tools (installed as `/usr/share/k1c-ng/slicer-profiles`) |
| `hardware/` | Stock device tree, module parameters, live GPIO state and the display of the reference printer |
| `docs/` | Documentation |
| `site/` | The website, published to GitHub Pages |
