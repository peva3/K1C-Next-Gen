# K1C-NG documentation

Start here if you are installing K1C-NG, updating a printer, or looking for a specific maintenance command. The project repository is **[peva3/K1C-Next-Gen](https://github.com/peva3/K1C-Next-Gen)**.

## Getting started

| Document | Contents |
|---|---|
| [INSTALL.md](INSTALL.md) | Hardware requirements, stock eMMC backup, flashing the inactive slot on K1C/K1 SE, first boot, trial/keep, updates, going back to stock and recovery |
| [LIMITATIONS.md](LIMITATIONS.md) | Supported panels, bootloader fallback limits, CPU clock, Klipper/zklippy behaviour and other important caveats |
| [FEATURES.md](FEATURES.md) | Every K1C-NG feature with commands and macros: power-loss recovery, load-cell zero, opt-in chamber profiles, diagnostics, safety supervisor, fan status, slicer profiles |
| [K1C-RELEASE.md](K1C-RELEASE.md) | Release asset names, local rootfs build with `rebrand-rootfs.py` + `rootfs-overlay.py`, trial/keep procedure and current release hashes |
| [RELEASE.md](RELEASE.md) | How K1C-NG releases are versioned, built, published with `gh`, tested and rolled back |

## Features and daily use

| Document | Contents |
|---|---|
| [SLICER-PROFILES.md](SLICER-PROFILES.md) | Cura, OrcaSlicer and PrusaSlicer profiles, the field-tested PLA baseline, installation helpers and material settings |
| [KALICO.md](KALICO.md) | Klipper host (`zklippy`), open MCU firmware, configuration conversion, calibration (`LOAD_CELL_ZERO`, `SHAPER_CALIBRATE`, phase correction), fans |
| [DIAGNOSTICS.md](DIAGNOSTICS.md) | Watchdog, journal recovery, health line, flight recorder, CPU clock and floating-point notes, memory behaviour |
| [FPU-CLOCK-RESEARCH.md](FPU-CLOCK-RESEARCH.md) | Why the X2000 runs at 912 MHz and why 1200 MHz floating-point errors are a hardware limit |
| [CAMERA.md](CAMERA.md) | Camera snapshots/MJPEG/WebRTC, OrcaSlicer device tab and timelapse |
| [TWITCH.md](TWITCH.md) | Twitch live stream setup, overlay and automatic titles |
| [BUZZER.md](BUZZER.md) | Buzzer notifications, `M300`/`BEEP`, `k1os-beep` |
| [FAN-FEEDBACK.md](FAN-FEEDBACK.md) | Fan telemetry truth: what is available, commanded outputs, missing tachometer support and future options |
| [CFS-SUPPORT.md](CFS-SUPPORT.md) | CFS (Creality Filament System) support scope: hardware/protocol, why Moonraker/Fluidd starts fail on stock CFS firmware, architecture options and phased plan |

## Hardware and porting notes

| Document | Contents |
|---|---|
| [HARDWARE.md](HARDWARE.md) | K1 hardware as found on stock: partitions, pins, peripherals |
| [K1C-PORT.md](K1C-PORT.md) | K1C probe findings, board/display identity, upgrade/recovery plan and results |
| [K1SE-PORT.md](K1SE-PORT.md) | K1 SE compatibility report, GC9503CV display bring-up, calibration, test results and caveats |
| [BOOTLOADER.md](BOOTLOADER.md) | Stock bootloader behaviour and the optional open bootloader with a boot counter |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Layer layout, base rootfs/overlay workflow, kernel recipes, image internals and design decisions |

## History and reference

| Document | Contents |
|---|---|
| [HISTORY.md](HISTORY.md) | Version history, including the inherited base code and K1C-NG changes |
| [RELEASE-NOTES-v1.7.6.md](RELEASE-NOTES-v1.7.6.md) | Current release notes and checksums (earlier release notes are alongside it) |
| [RELEASE-NOTES-v1.7.3.md](RELEASE-NOTES-v1.7.3.md), [v1.7.2](RELEASE-NOTES-v1.7.2.md), [v1.7.1](RELEASE-NOTES-v1.7.1.md), [v1.7.0](RELEASE-NOTES-v1.7.0.md) | Earlier K1C-NG releases |
| [NOTES.md](NOTES.md) | Engineering log and measurements inherited with the base system |
| [LICENSES.md](LICENSES.md) | Licensing and source availability for every component in the image |
| [K1C-UPGRADE.md](K1C-UPGRADE.md) | Detailed record of the original K1C upgrade and rebrand |
| [../TODO.md](../TODO.md) | Current work items, verification evidence and open follow-ups |

## Repository layout

| Path | Contents |
|---|---|
| `meta-creality-k1/` | Yocto layer: machine/distro config, kernel recipe, K1C/K1 SE patches, Klipper/Moonraker/Mainsail/touch UI packages and `k1os-*` feature recipes |
| `profiles/` | Cura/OrcaSlicer/PrusaSlicer profiles plus validation and installation helpers |
| `tools/` | Flashing, rootfs build/rebrand/overlay, USB recovery, diagnostics/fptest helpers, release and website publishing scripts |
| `hardware/` | Stock device tree, module parameters, GPIO state and display reference |
| `docs/` | Documentation |
| `site/` | Project website source (published to GitHub Pages) |
