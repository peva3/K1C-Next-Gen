# K1C-NG TODO

Project: **[K1C-NG](https://github.com/peva3/K1C-Next-Gen)** for the Creality K1C and K1 SE.
Current milestone: **K1C-NG 1.8.0-beta1 beta released (Linux 7.4.0 beta)** -
K1C validated on 7.4.0 and kept in slot 2 with v1.7.6 / Linux 7.3.10 in
slot 1 as fallback; upstream kernel PR datel-os/datel-linux#48 open; K1 SE
not yet tested on 7.4. Stable v1.7.7 remains available for Linux 7.3.10.

Last updated: 2027-01-02

## Status snapshot

- Repository: `peva3/K1C-Next-Gen` (independent K1C-NG project; see `README.md`).
- K1C (2023, board `CR4CU220812S12`, X2000): **K1C-NG 1.8.0-beta1 (helix),
  Linux 7.4.0 beta, kept slot 2** (`p6`/`p8`, marker `ota:kernel2`, root
  `/dev/mmcblk0p8`, `keep: yes`); ST7701 `lcm_id=3` display (`21522` kHz),
  `/dev/video0/1` camera live, systemd running 0 failed, 39/39 checks passed;
  slot 1 holds v1.7.6 (Linux 7.3.10) as A/B fallback. Original stock backups
  and the 2027-01-02 working backup p1..p8 are kept off-printer.
- K1 SE (open frame, no chamber; board `CR4CU220812S12`, GC9503CV `lcm_id=1`):
  **K1C-NG 1.7.6 (helix), Linux 7.3.10, kept slot 2** (`p6`/`p8`, marker
  `ota:kernel2`, root `/dev/mmcblk0p8`), display and GT911 touch verified,
  GC9503 `23220` kHz mode, `/dev/video0/1` camera frames live, systemd running
  0 failed, safety OK with chamber absent skipped, chamber disabled, saved
  tare preserved. Slot 1 holds v1.7.4 as A/B fallback; stock p1..p8 backups
  are kept off-printer. See `docs/K1SE-PORT.md`.
- Key hardware finding: K1C stock FDT is byte-identical to the K1 reference
  DTB in `hardware/k1-stock.dtb`; pinmux, GPIO consumers, vendor module params,
  and SoC peripherals match the K1. K1C differences are model config and
  userspace (Klipper config, MCU firmware versions, board data, slot 2
  booting).
- Kernel: beta recipe `linux-x2000_7.4.bb` pins Linux 7.4.0 beta (fork commit
  `95538ea176a8a68d3da8393433638deba92ad6ab`, upstream PR #48); machine prefers
  `7.4%`; stable `linux-x2000_7.3.bb` keeps 7.3.11 (commit
  `2e1c37fb4c78e48bca26937a3c99505066d2051b` from `datel-os/datel-linux`).
  The 7.4 tree includes the K1 SE GC9503 panel support and lcm_id logging;
  `k1c-extra.cfg` adds `CONFIG_USB_NET_CDC_NCM=m` / `CONFIG_USB_NET_CDCETHER=m`.
- Releases: v1.8.0-beta1 pre-release (Linux 7.4.0 beta) and v1.7.7 stable;
  see `docs/RELEASE-NOTES-v1.8.0-beta1.md`, `docs/K1C-RELEASE.md` and
  `docs/CFS-SUPPORT.md`. No GitHub Actions workflows (releases are manual).

## Phase 0 - Fork and repo setup

- [x] Created the public K1C-NG repository `peva3/K1C-Next-Gen`.
- [x] Clone fork locally as `K1C Next Gen`; configure local git author.
- [x] Add K1C probe report (`docs/K1C-PORT.md`) and this TODO.
- [x] Start notes on recovery/debug plan in K1C-PORT.md.
- [x] Confirmed kernel CI green before removing workflows (runs `51980061074`
      and `51983055428`); deleted `.github/workflows/kernel-7.3.yml` and
      `.github/workflows/release.yml` in commit `0379bec`; no workflows remain.

## Phase 1 - K1C probe and inventory (read-only)

- [x] Record stock identity: firmware 1.3.5.22, kernel 4.4.94, board S12,
      RAM 214,048 kB, X2000, cmdline, `lcm_id=3`.
- [x] Save/compare `/sys/firmware/fdt` against `hardware/k1-stock.dtb`
      (identical SHA-256).
- [x] Compare pinmux, GPIO, module parameters, platform devices, I2C/USB/SDIO,
      framebuffer/backlight/LEDs/touch, MCU UARTs against upstream `hardware/`.
- [x] Compare K1 vs K1C stock Klipper configs (`printer.cfg`, params, MCU
      firmware versions, config directory variants).
- [x] Check eMMC partition layout and current slot: p1 marker `ota:kernel2`,
      p5/p6 both stock 4.4.94 kernels, p7/p8 both SquashFS, p9 overlay, p10
      `/usr/data`; stock OTA images 1.3.3.46 and 1.3.5.22 present.
- [x] Recorded old stock slot 1 contents before overwrite: p5 kernel 4.4.94;
      p7 rootfs `/etc/ota_info` version 1.3.3.46 (backed up).
- [ ] Capture clean early-boot dmesg (without cdc_ncm spam) for the record.
- [x] Store sanitized probe summary/artifacts in repo (no serial/MAC/IP/private
      paths); keep raw logs local/private.
- [ ] Check live stock services/overlay state that affect restore expectations
      (camera/MJPEG/Moonraker/USB Ethernet changes live in p9/p10; K1C-NG uses
      `/usr/data/k1os` only).

## Phase 2 - Backups and recovery readiness

- [x] Write/run local-only backup script for this slot-2 K1C: backed up p1..p8
      (624 MiB total) over Ethernet; MD5 matched the printer for every
      partition. Copies kept off-printer (private workdir; not committed).
- [x] Backups include both stock slots: p5/p6 kernels, p7/p8 rootfs, p1..p4
      metadata/RTOS partitions. p9/p10 were not backed up (p10 is large user
      data).
- [x] Added `tools/usbboot/usbboot.py` (marker swap/inspection/recovery helper
      port; selftest and marker logic tested against backup p1). **Physical
      mask-ROM BOOT+RESET enumeration (`a108:eaef`) has not been tested yet.**
- [x] Document exact p1 marker meanings and slot swap/fallback: `ota:kernel2`
      -> slot 2 stock; `ota:kernel` -> slot 1 K1C-NG. The `k1os-slot` tool and
      provided flash script handle this; stock slot 2 remains the fallback.
- [ ] Serial console: USB-UART 3.3 V on J1 (GND/RX/TX), 115200 8N1, ttyS2;
      verify physical access/capture before relying on it.
- [x] Failure/recovery documentation added in `docs/K1C-PORT.md`.
- [x] Keep stock slot 2 untouched on first flash; targeted slot 1 (`SLOT=1`,
      p5/p7) and used trial boot. Verified trial fallback: rebooting before
      keep returned to stock slot 2 (kernel 4.4.94, root p8, marker
      `ota:kernel2`).
- [ ] Decide whether to try the open bootloader later (not needed for this
      upgrade; stock SPL has no boot counter).

## Phase 3 - Kernel 7.3.10 and testable rootfs

- [x] Compare upstream the pinned K1 Linux kernel tree main 7.3.10 against pinned 6.18.66:
      DTS identical; `k1_defconfig` diff small (DRM_FBDEV_OVERALLOC=200, logo
      options, BOOTPARAM_SOFTLOCKUP_PANIC=1).
- [x] Move recipe to `meta-creality-k1/recipes-kernel/linux/linux-x2000_7.3.bb`;
      set `LINUX_VERSION = "7.3.10"`, `SRCREV =
      259bd3bf660f5e5d85326658b4ecf74f28131b31`.
- [x] Set machine `PREFERRED_VERSION_linux-x2000 = "7.3%"`.
- [x] Verify `COPYING` md5 still matches `LIC_FILES_CHKSUM`.
- [x] Update active docs (`README.md`, `docs/DEVELOPMENT.md`,
      `docs/LICENSES.md`, `docs/README.md`, release note template) to 7.3.
- [x] Build 7.3.10 kernel with CI (run `51980061074` and `51983055428`):
      compiler `mipsel-linux-gnu-gcc` 12.4.0, 0 warnings, 0 errors, all recipe
      config gates passed, plus `CONFIG_USB_NET_CDC_NCM=m` and
      `CONFIG_USB_NET_CDCETHER=m`. Modules include `mii`, `usbnet`,
      `cdc_ether`, `cdc_ncm`, `r8153_ecm`, `ax88179_178a`, `brcmutil`,
      `brcmfmac`, `brcmfmac-bca`, `brcmfmac-wcc`, `brcmfmac-cyw`.
- [x] Solved local testable rootfs without private zklippy/k1cng-ui build trees:
      K1C-NG 1.6.3 release rootfs + Linux 7.3.10 modules/kernel assembled
      locally with PySquashfsImage + `sqfstar` (`tools/assemble-rootfs.py`),
      then rebranded with `tools/rebrand-rootfs.py`. Full Yocto build still
      needs private repos for a from-source image.
- [x] Booted 7.3.10 on K1C, verified userspace compatibility:
      - `cfg80211`/`brcmfmac` loads, Wi-Fi stays up (BCM43430/1, wl0
        7.45.98.118); `regulatory.db` built in.
      - USB video class + dwc2 camera streams MJPEG snapshots (two frames
        captured, live changing); WebRTC path present.
      - DRM/fbdev panel/backlight/touch initialized (`/dev/fb0`,
        `ingenic-x2000-dpu`, input event devices); k1cng-ui connects to
        Moonraker and displays.
      - Helix codec, UARTs, watchdog, pstore/ramoops, zram, GPIO/I2C chardev,
        Klipper/Moonraker systemd services all healthy; 0 failed units.
      - Ethernet RTL8156 uses `cdc_ncm` automatically (interface `enu1u2c2`).

## Phase 4 - Upgrade and rebrand results (completed 2026-12-26)

### Flashed image (slot 1, kept)

| Item | Value |
|---|---|
| Kernel | `xImage-k1c-nextgen-7.3.10`, 5,349,152 B, SHA-256 `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b` |
| Kernel on eMMC | p5 padded MD5 `9771eb8160eaab8ceba85117969f6929`; U-Boot `Linux-7.3.10`, load/entry `0x80f00000` |
| Rootfs (final K1C-NG) | `k1c-ng-7.3.10-rootfs.squashfs`, 52,436,992 B, SHA-256 `16baf44cccf3d9537bbb3afd8efd66bbc5334801940f3fa2faffd889b83ba5a4`, padded MD5 `1c27f40015f56973a94607e2ffcd1a8e` |
| Rootfs base | K1C-NG v1.6.3 release rootfs SHA-256 `ab3381734c35398fc33ded854df75d9e8a255c1af97a8764537e04b4061d5eee` + 7.3.10 modules + K1C-NG rebrand |
| Kernel config | SHA-256 `590121ba9cfb27207a4c148c0980491420e2bf1e4418f882b39aa33dfee1c10e` |
| Stock fallback | slot 2 p6/p8 untouched (1.3.5.22, kernel 4.4.94) |

An earlier un-rebranded 7.3.10 rootfs (`k1c-nextgen-7.3.10-rootfs.squashfs`,
SHA-256 `e4bf3fbd58f53010749dffae7cb2ee5d595764a42510c4ed75b6f37b7410fdcc`)
was also flashed and passed 23/23 checks before the K1C-NG rebuild replaced it.

### Boot and sanity evidence

- Trial boot of slot 1 succeeded (~26-41 s to SSH): kernel `7.3.10 #1 SMP
  PREEMPT Thu Jan 1 00:00:00 UTC 1970 mips GNU/Linux`, root `/dev/mmcblk0p7`,
  CPU 912 MHz, 2 CPUs, ~106-112 MiB available memory, zram swap.
- `systemd` state `running`, 0 failed units; active: `k1cng-ui`, `klipper`,
  `moonraker`, `k1os-camera`, `nginx`, `k1os-wifi`, `k1os-zram-swap`, etc.
- MCU update ran and flashed all three MCUs successfully to open firmware:
  main `mcu0_224_000` (921600 baud), nozzle `noz0_228_000` and bed/leveling
  `bed0_223_000` (230400 baud); boot log reports all three up to date after
  cold/warm reboots.
- Klipper (Kalico/zklippy `zklippy-gb4d6d495`) ready with `bytes_invalid=0`;
  print state standby; K1C config conversion preserved `rotation_distance: 40`
  for X/Y, 8 for Z, 6.9 for extruder; K1C-specific motion/probe/macros kept.
- Camera snapshots ~64 KiB and changing; Mainsail served; `k1os-camera`
  active; metrics component loaded.
- Upstream `tools/release-test-checks.py 1.6.3 7 ota:kernel2`: **23 passed,
  0 failed** on the final trial boot (slot, os-release, trial, systemd,
  kernel untainted, memory, Klipper/Moonraker, 3 MCUs, G-code checks, clean
  klippy log, mlock, camera frames, Mainsail).
- Trial fallback verified before keep: reboot without keep returned to stock
  slot 2 (`4.4.94`, root p8, marker `ota:kernel2`).
- `k1os-slot keep` applied; reboot confirmed persistent kept slot 1
  (`running: ota:kernel`, `next: ota:kernel`, `keep: yes`, marker
  `ota:kernel`) with Klipper ready and all core units active.

### K1C-NG rebranding

- Distro/machine: `DISTRO_NAME = "K1C-NG"`, hostname `K1C-NG`,
  `HOME_URL = "https://github.com/peva3/K1C-Next-Gen"`.
- Branding package renamed to `recipes-core/k1c-ng-branding`; installs
  `/usr/lib/k1c-ng/{prompt.sh,motd/10-k1c-ng,motd/20-k1c-ng}`,
  `/etc/profile.d/k1c-ng.sh`, `/usr/share/k1c-ng/theme/` with new K1C-NG logo
  and favicons. MOTD, prompt, `/etc/issue*`, `/etc/os-release` all show
  K1C-NG; SSH banner/hostname verified.
- Touchscreen binary/unit/script renamed to `/usr/bin/k1cng-ui`,
  `/usr/libexec/k1cng-ui/k1cng-ui-vt`, `k1cng-ui.service`; embedded
  "K1C-NG" strings patched in place to "K1C-NG" (same-length binary patch)
  and lower-case `k1cng-ui` identifiers to `k1cng-ui`; unit active and
  connected to Moonraker (`k1cng-ui.log`), old unit inactive.
- `k1os-camera` overlay string and `k1os-metrics` metric prefix/help updated:
  Prometheus metrics are now `k1cng_*` (`k1cng_os_info`). `metrics.zig` source
  updated to match, tests updated.
- All k1os systemd unit/timer descriptions, Klipper macro/console messages,
  Moonraker component messages/descriptions, cfg descriptions, twitch example,
  sshd/moonraker config comments updated to K1C-NG where user-visible.
- Mainsail: theme files at `/usr/share/k1c-ng/theme` and the existing
  `/usr/data/k1os/printer_data/config/.theme` updated (old shipped Datel
  theme detected and replaced); printer name in Mainsail DB migrated from
  `Datel` to `K1C-NG` via new `seed_name` step and
  `k1os-seed-webcam.service` condition/marker `name-seeded-k1c-ng`.
- Tool result: `k1os-update` / `k1os_update` now target
  `peva3/K1C-Next-Gen` and `k1c-ng-{tag}-{xImage,rootfs.squashfs}` assets;
  no release with those assets is published yet, so in-UI update checks show
  a GitHub error until a release is created.
- Internal/technical names intentionally kept for compatibility: `k1os`
  paths/services/data dir `/usr/data/k1os`, `k1os/ui` config path, upstream
  Datel source/license URLs and git repos, and migration match strings
  (`K1C-NG` / `Datel`) in `datadir-setup`/`seed-webcam` used to detect old
  defaults. `tools/release.sh`/site still describe upstream release flow;
  K1C-NG releases use the manual local workflow documented in
  `docs/K1C-RELEASE.md` (no GitHub Actions).

## Phase 6 - New feature development (started 2026-12-26)

User-selected roadmap items from the hardware/ecosystem research (details in
`docs/DIAGNOSTICS.md` and the research notes):
1. Power-loss recovery/resume.
2. Material-aware chamber/heat-soak profiles, opt-in only (default off; K1SE
   has no enclosure).
4. Mechanical/vibration diagnostics (ADXL345 resonance graphs, mesh/axis-twist
   checks; Shake&Tune-style analysis despite zklippy/Python-extra limits).
6. Slicer/ecosystem integration: out-of-box Cura + OrcaSlicer + PrusaSlicer
   profiles (plus MQTT/Home Assistant notes and handy macros where practical).
7. Restore fan tach/failure detection where possible (or document blocker).
8. Safety supervisor using existing sensors (chamber/MCU/heaters/fans) with
   alerts/logs and conservative configurable actions.

Workstreams were built in parallel in separate recipe directories and
integrated centrally:
- [x] `k1os-powerloss`: Moonraker component + CLI + macros; checkpoints to
      `/usr/data/k1os/powerloss` every 10 s, manual `POWERLOSS_RESUME` at the
      next complete layer, `POWERLOSS_STATUS/DISCARD/ENABLE/DISABLE/CHECKPOINT`;
      host tests all passed (store, scanner, resume generation for Cura/Orca/
      Prusa patterns, rollback, corrupt checkpoint, CLI, macros). Live dummy
      G-code print (no motion/heat) created a checkpoint, marked complete, and
      discard/status worked.
- [x] `k1os-chamber`: Moonraker component + CLI + macros + profiles JSON;
      default **disabled**; profiles PLA/PETG/TPU/ABS/ASA/PA/PC with honest
      passive K1C limits; guarded start-print hooks added to existing and fresh
      `k1os_kalico.cfg` by `k1os-kalico-config`; 257 checks passed. Live:
      disabled by default, `CHAMBER_ENABLE PROFILE=PLA` changed `chamber_fan`
      target 35 -> 30 C, `CHAMBER_DISABLE` restored 35 C. Heat-soak/print not
      run on hardware yet.
- [x] `k1os-diagnostics`: `DIAG_STATUS`/`DIAG_MESH` macros, `k1os-diag`
      `status|mesh|analyze|resonance`, pure-Python resonance CSV analyzer with
      SVG/JSON/text reports under `/usr/data/k1os/diagnostics`; 201 tests
      passed. Live status/mesh/analyze and macros worked (mesh reports no
      active mesh yet); resonance motion not run on hardware. Verified zklippy
      lacks `axis_twist_compensation`, `skew_correction`, `BED_MESH_CHECK`,
      `save_variables`, `gcode_shell_command`; `SHAPER_CALIBRATE` works.
- [x] `k1c-ng-slicer-profiles`: Cura definition + 8 `.curaprofile` presets,
      OrcaSlicer zip + 9 preset JSONs, PrusaSlicer config bundle INI,
      validation/install tools; 2794 checks passed. Cura default PLA profile is
      the field-tested stock K1C/K1 SE Cura 5.14 settings (skirt/support off,
      tree-support variant included); Orca/Prusa PLA mapped from the same
      values. Served at `/slicer-profiles/`; recipe installs under
      `/usr/share/k1c-ng/slicer-profiles/`. Not yet sliced in Orca/Prusa GUIs
      or printed on K1C-NG.
- [x] `k1os-safety` + fan research: default-on safety supervisor (chamber 60/70
      C skip-if-absent, MCU 75/85 C, heater overshoot +15/+25 C, stuck/undershoot
      warning, sensor faults, Klipper disconnect, MCU serial stats; default
      critical action `heaters_off` once per episode, configurable/dry-run;
      logs `/usr/data/k1os/log/safety.log`; CLI/macros/endpoints); 578 checks
      passed. Fixed CLI default URL `127.0.0.1` and Moonraker `{"result":...}`
      unwrapping; live normal idle status/macros/log worked with no false
      alerts; forced critical cutout not triggered on hardware. Fan tach RPM
      remains unavailable in open firmware + closed zklippy; documented in
      `docs/FAN-FEEDBACK.md`; `FAN_STATUS`/`FAN_HEALTH` report commanded
      outputs honestly. No fake RPM.
- [x] Integrated all five recipes into `k1-image.bb`, Klipper includes
      (`k1os_kalico.cfg` + `k1os-kalico-config` `LATER_INCLUDES` + chamber
      hooks), Moonraker fragments, nginx `/slicer-profiles/`, and
      `tools/rootfs-features.manifest`. Added `tools/rootfs-overlay.py` with
      LF normalization for Windows checkouts (fixed a CRLF shebang break found
      live in `kalico-config`). Removed `/diagnostics/` nginx route because
      `/usr/data/k1os` is root-private (reports stay in
      `/usr/data/k1os/diagnostics`, copied over SSH).
- [x] Docs: added `docs/FEATURES.md`, `docs/FAN-FEEDBACK.md`,
      `docs/SLICER-PROFILES.md`; updated README, docs/README, LIMITATIONS,
      KALICO, K1C-UPGRADE and this TODO; fixed stale KALICO note that
      `SHAPER_CALIBRATE` does not work.
- [x] Runtime test on the K1C by staging new files on `/usr/data/k1os/feature-test`
      and bind-mounting over package dirs, running real `datadir-setup` and
      `kalico-config`, restarting Moonraker/Klipper/nginx; all health checks
      passed, then original configs restored and printer returned to the prior
      K1C-NG 7.3.10 kept slot 1 state (0 failed units).
- [x] Build final feature rootfs and deploy safely A/B on 2026-12-26:
      `k1c-ng-features-7.3.10-rootfs.squashfs` 52,228,096 bytes, SHA-256
      `b87fc32375c57bdc8b68c380d58d3530079fbc68ebd9a31a677496a58932201b`
      (kernel unchanged `xImage-k1c-nextgen-7.3.10`, SHA-256
      `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b`),
      built with `tools/rootfs-overlay.py` from the kept K1C-NG 1.6.3 rootfs.
      Installed into inactive slot 2 with `k1os-update install` (write and
      read-back verified), rebooted as a trial, verified root `/dev/mmcblk0p8`,
      systemd running/0 failed, all new components present, CLI/macros/status
      working, `k1os-chamber` still off by default, `/slicer-profiles/` served;
      then `k1os-slot keep` and reboot confirmed persistent kept slot 2 with
      features and Klipper ready/standby. Slot 1 old K1C-NG remains fallback.
      Uploaded update image removed from `/usr/data/k1os/update` after install.
- [x] Fix updater asset naming: release `v1.7.0` ships `k1c-ng-v1.7.0-xImage`, `k1c-ng-v1.7.0-rootfs.squashfs` and `SHA256SUMS`, matching `k1os_update.pick_assets` (tag includes its leading `v`). Verified live: the running 1.6.3 feature image reported `latest=1.7.0, available=true`, downloaded/verified/wrote the release into slot 1 via `/server/k1os/update/install`, and after reboot/keep reports `K1C-NG is up to date`.

### v1.7.1 hotfix (2026-12-26)

- [x] Diagnosed the first print attempt failure (`CK1C_plug_15x101.6mm.gcode`):
  `Unknown command:"_K1"` came from the internal chamber hook macro named
  `_K1OS_CHAMBER_START` (Klipper splits command names at digits, so it parsed
  as `_K1`). Renamed all invoked chamber macros/state to `_KCHAMBER*` (no
  digits) and made `k1os-kalico-config` migrate old names in existing
  `k1os_kalico.cfg`; added a regression check in the chamber test.
- [x] Diagnosed `Load Cell Probe Error: current absolute force of 19500.8g
  exceeds force_safety_limit (+/-2000.0g) before probing`: the seeded
  `reference_tare_counts` from a reference K1 (422186, ...) did not match this
  K1C's unloaded HX711 readings (169576, -417769, 15719, -361434;
  sum -593908). Saved the measured zero reference with
  `LOAD_CELL_CALIBRATE TARE=true SAVE=true` + `SAVE_CONFIG` on our K1C; added
  `LOAD_CELL_ZERO` macro (runs that tare + SAVE_CONFIG) in `diagnostics.cfg`
  and documented it in KALICO/FEATURES/release notes.
- [x] Verified `G28` (sensorless X/Y + load-cell probe) completes with
  `homed_axes: xyz` and no load-cell error; discarded the stale failed-print
  power-loss checkpoint.
- [x] Published K1C-NG v1.7.1 hotfix release with `k1c-ng-v1.7.1-xImage`,
  `k1c-ng-v1.7.1-rootfs.squashfs` (52,637,696 B, SHA-256
  `97a82b1f664841f7dcd3828576502534a822d5f8cb0231bf1e57836fc6d1856e`),
  `SHA256SUMS`, `k1c-ng-v1.7.1-release.zip` (57,989,902 B, SHA-256
  `d5c19909454db2665b10323165aa83d3c19967d7b65576915e5938a7d04ca571`).
  Installed on our K1C via the updater into trial slot 2, kept it, and
  verified 1.7.1, systemd 0 failed, CLIs/profiles/macros present,
  `_KCHAMBER_START`/`_KCHAMBER_BEFORE_PRINT` no longer parse as `_K1`,
  `LOAD_CELL_ZERO` present, existing per-printer tare preserved, Klipper
  ready. Slot 1 holds v1.7.0 as A/B fallback.

### v1.8.0-beta1 (2027-01-02)
- [x] Merged `datel-os/datel-linux` main (`e822c759`, 7.3.11) with upstream
      Linux v7.4 into tree `9292c44...`; compiled `Linux-7.4.0` in the local
      VM with zero warnings; xImage 5,385,808 B SHA-256
      `ca512536...b275eb5`; modules 7.4.0 (261,554 B tar).
- [x] Live K1C validation on 7.4.0: trial/kept boots, 39/39 boot/network/UI/
      camera/Klipper checks on repeated boots, G28/moves/mesh, fans, 200 C/60 C
      heating/PID, extrusion, full START_PRINT/END_PRINT test print, chamber
      enable/disable, Klipper restart, warm 300 s two-thread FPU test
      (263,348 rounds, 0 errors), eMMC/hwrng/watchdog/camera/USB Ethernet.
- [x] A/B comparison with 7.3.10 in slot 1: no new kernel warnings; comparable
      boot time, camera stream, USB Ethernet throughput, eMMC speed and IRQ
      rate. Existing `dwc2 XactErr` on camera start occurs on both kernels.
- [x] Opened upstream kernel PR datel-os/datel-linux#48 (fork branch
      `peva3/datel-linux:feat/linux-7.4`, commit `95538ea1...`).
- [x] Built v1.8.0-beta1 rootfs (`52,342,784 B`, SHA-256 `4d929b24...2150d`,
      `K1C-NG 1.8.0-beta1 (helix)`), release zip and assets; added
      `linux-x2000_7.4.bb`; published pre-release `v1.8.0-beta1` (manual, no
      Actions). K1 SE not tested on 7.4; 7.4 is non-LTS; recipe pin remains
      on fork until kernel PR #48 merges.

### v1.7.7 (2027-01-01)

- [x] Backported all upstream PR review fixes to the fork source (`9c7b149`):
      safety warnings-only default + lowered-target overshoot cool-down fix;
      power-loss recovery opt-in + safe X/Y-only home and saved Z; chamber
      `MATERIAL=` selection, Klipper soak timer and exact-stock hooks;
      diagnostics worker-thread analysis and fixture cleanup; Moonraker atomic
      metadata rewrite and upload waits; fsck bitmask/mount ordering; usbboot
      re-enumeration; MCU recovery refinements; Cura-only repository profiles;
      trimmed CFS/FPU/fan docs and manifest cleanup.
- [x] Fixed fork rootfs and recipe patch parity: split the rootfs metadata
      atomic-rewrite patch (`0004-metadata-atomic-object-processing.patch`) and
      added it to `tools/rootfs-features.manifest` so the release rootfs has
      atomic object processing (verified `mkstemp`/`os.replace`/`os.chmod`).
- [x] Built v1.7.7 rootfs (`52,170,752 B`, SHA-256
      `ab4d15c9e5dd89403381af41f1058d5cf6fddbb4c3cb33710399c0debc5623ab`;
      `K1C-NG 1.7.7 (helix)`, `BUILD_ID=20270101`) from verified base 1.6.3 +
      Linux 7.3.10, rebranded and overlaid; unchanged kernel reused
      (`cdeb1c1c...`); release zip `57,524,098 B` SHA-256
      `05388f8a238e26807555b0120c462d545e38b37eff89f79fadda4d003fd6a06e`.
- [x] Static rootfs verification passed (os-release/issue, safety default
      `none` and `prev_temp`, powerloss opt-in + `POWERLOSS_RESUME_HOME`,
      patched `file_manager.py` and `metadata.py`, fsck unit, FAN doc, no old
      slicer leftovers, no profiles installed in image). Host tests passed
      before packaging.
- [ ] Hardware trial boot/keep on K1C and K1 SE blocked: both printers were
      unreachable/powered off; keep previous v1.7.6 slots as fallback.
- [x] Updated docs, README, site, release notes and release build record;
      published v1.7.7 release (manual, no Actions) with xImage/rootfs/
      SHA256SUMS/release zip and rolled-forward GPL source archives.

### v1.7.6 (2026-12-28)

- [x] Deep read-only sweep of the idle K1C and local codebase found and fixed:
      Tornado 6.4.2 `httputil._ABNF` error-response AttributeError; v1.7.3
      upload-and-start metadata race; safety `heaters_off` queued behind long
      macros; fresh-install reference tare; warm-reboot MCU shutdown; ext4
      `/usr/data` unchecked/no journal warning; Tornado IPv6 secondary-address
      `EAFNOSUPPORT`; Moonlight announcements; duplicate DNS/networkd hostname
      noise; idle diagnostics false warnings; updater active-calibration race;
      safety ready-log reconnect note.
- [x] Safety: `heaters_off_fallback_seconds` (default 3 s) waits for queued
      `TURN_OFF_HEATERS`, then escalates to direct `emergency_stop` if heaters
      remain on or state is unknown; no e-stop if heaters already off; tests
      **614 checks passed**.
- [x] Diagnostics: saved `input_shaper`/`bed_mesh` profile/load-cell config
      fallbacks at idle; tests **207 passed, 0 failed**.
- [x] Boot fixes: new `k1os-boot-fix` service/test (23 checks) for first-boot
      load-cell zero (`.k1os-tare-pending`) and warm-reboot MCU shutdown;
      fresh conversions no longer seed reference tare; `k1os-fsck-data.service`
      runs `e2fsck -p` before `usr-data.mount`; Tornado/tcpclient patch drops
      unsupported address families; DNS points at resolved stub.
- [x] Built v1.7.6 rootfs (`52,236,288 B`, SHA-256
      `ef565025361ddc03c02b1b56f460c54cec385dd608c3a4d9ae128e266e65e330`;
      `K1C-NG 1.7.6 (helix)`), unchanged kernel, release zip `57,586,816 B`
      SHA-256 `33f92eabb30de6b38d51d20e5ecf283cb905002a19a36cc4c287660aa5325b59`.
- [x] K1C trial (`slot 1`, marker back to slot 2) passed 23/23 release checks,
      upload HTTP 201 2.4 s, Tornado 503 status check, fsck repaired first boot
      and clean second boot, boot-fix active, diagnostics saved shaper/mesh;
      kept slot 1 and rebooted, verified 1.7.6 kept running 0 failed, Moonraker
      ready no warnings/failed components, no new Tornado/IPv6 errors.
- [x] After the K1 SE print finished, updated K1 SE to v1.7.6 (slot 2; slot 1
      v1.7.4 fallback): trial boot verified 1.7.6 helix p8, GC9503 `23220` kHz
      display, GT911 `/dev/input/event0/1`, `/dev/video0/1` camera frames live,
      k1cng-ui/Klipper/Moonraker/nginx/camera/Wi-Fi active, systemd 0 failed;
      Moonraker ready no warnings/failed components; safety OK with chamber
      absent skipped, chamber off; saved tare preserved and no pending marker;
      fsck repaired first boot and clean after keep; kept slot 2 and rebooted,
      re-verified 1.7.6 kept with clean fsck, no unchecked-fs warning, no new
      Tornado/IPv6/network warnings. `k1os-diag status` shows saved shaper and
      saved mesh; mesh warning reflects the existing saved profile's 0.898 mm
      range (real data, not a false idle warning).
- [x] Updated docs, README, site, release notes; publish v1.7.6 release
      (manual, no Actions) with xImage/rootfs/SHA256SUMS/release zip and GPL
      source archives.

### v1.7.5 (2026-12-27)

- [x] Diagnosed random K1C pauses: mainboard `PC15` filament switch
      (`filament_sensor`) false-fired `runout event detected` while filament
      was loaded, pausing a mid-print run and a restarted print at 0% during
      `START_PRINT`; not clog/mechanics/safety. `filament_sensor_2` never fired.
- [x] K1C workaround applied live: backup `printer.cfg.bak-filament-20261227-025851`,
      `filament_sensor` `pause_on_runout: false` + removed `runout_gcode`,
      `filament_sensor_2` kept active with `debounce_delay: 0.5`; canceled
      paused print, discarded checkpoint, restarted Klipper and verified ready.
- [x] Repo fix: `k1os-kalico-config` now adds `debounce_delay: 1.0` to both
      stock filament sensors if unset (idempotent, preserves existing values,
      runs both on conversion and every startup); docs updated in INSTALL,
      KALICO, FEATURES. Format/idempotency/regression fixture tests passed.
- [x] Built v1.7.5 rootfs (`k1c-ng-v1.7.5-rootfs.squashfs`, 52,228,096 B
      SHA-256 `0e058c990a6440e635f42ffc17b3364f6720f968de2169d6eeca7cc2cc0926dd`;
      `K1C-NG 1.7.5 (helix)`), unchanged kernel, release zip 57,598,030 B
      SHA-256 `22a5630a867de590d396587d3693ebcc3d2b93ee251ee372778400e05a7e499b`;
      GPL source archives `k1c-ng-v1.7.5-zklippy-src.tar.gz` and
      `k1c-ng-v1.7.5-k1cng-ui-src.tar.gz` attached.
- [x] Published v1.7.5 as Latest at
      https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.5
      (commit `2abda99`, tag `v1.7.5`) with xImage, rootfs, SHA256SUMS,
      release zip and GPL source archives.
- [x] Updated K1C to v1.7.5 via the updater (slot 2, slot 1
      v1.7.4 fallback): trial boot verified 1.7.5 helix p8, systemd 0 failed,
      UI/Klipper/Moonraker/nginx/camera active, ST7701 21522 kHz, camera
      `/dev/video0/1`; filament migration verified (`filament_sensor` kept
      `pause_on_runout: false`/PC15, added `debounce_delay: 1.0`;
      `filament_sensor_2` true/PA10/debounce 0.5); upload HTTP 201 2.16 s;
      `k1os-slot keep` + reboot confirmed kept slot 2; safety action
      `heaters_off`, alerts none. K1 SE remains v1.7.4 kept
      slot 1.
- [x] Added CFS support scope/research document `docs/CFS-SUPPORT.md` and
      linked it from `docs/README.md` (RS485 protocol, stock `BOX_START_PRINT`
      print-start dependency, zklippy/CH341 gaps, architecture options, phased
      plan, safety and community references).

### v1.7.4 (2026-12-26)

- [x] Diagnosed K1 SE "Extrude below minimum temp" failure on a test print:
      our `k1os_safety` overshoot detector treated `START_PRINT`'s intentional
      225 C -> 140 C nozzle cool-down for probing as a +85 C critical
      overshoot, and its queued `TURN_OFF_HEATERS` executed when the print
      started, extinguishing the heaters. The same false positive had occurred
      on the K1C earlier; not K1 SE hardware.
- [x] Immediate mitigation on both printers: `k1os-safety set critical_action
      none` (warnings/logging remain, no automatic heater cut-off; temporary
      override to remove after v1.7.4 deploy).
- [x] Fixed `k1os_safety`: added `overshoot_min_power` (0.05) and
      `overshoot_min_rise` (1.0 C); when heater power is at/below the minimum,
      an above-target temperature is ignored as cool-down unless temperature
      rises at least `overshoot_min_rise` above its recent low (still catches
      a stuck-on heater commanded off). Updated CLI, config defaults, README,
      `docs/FEATURES.md`, and regression tests (cool-down 225->140 no alert,
      flat low-power no alert, low-power rising triggers critical+action).
      Safety tests **603 checks passed**.
- [x] Built v1.7.4 rootfs (`k1c-ng-v1.7.4-rootfs.squashfs`, 52,637,696 B
      SHA-256 `45ae1dfec3529c00ec49a16f79e6c1c41fca3a1b1061aaa57b0bb9e0dc28a03f`,
      `K1C-NG 1.7.4 (helix)`), unchanged kernel
      `k1c-ng-v1.7.4-xImage` SHA-256
      `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e`,
      release zip 58,008,323 B SHA-256
      `43b05df4955475a3abf8fcb3a06ccc60ca2692c6a67a86ed63459bcf5ecef4c4`.
- [x] Published v1.7.4 as Latest at
      https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.4
      (commit `120e1aa`, tag `v1.7.4`).
- [x] Deployed v1.7.4 to both printers (trial boot slot 1, verified, kept;
      slot 2 keeps v1.7.3 as A/B fallback): both `K1C-NG 1.7.4 (helix)`,
      systemd running 0 failed, UI/Klipper/Moonraker/nginx/camera active,
      K1C ST7701 21522 kHz, K1 SE GC9503 23220 kHz, `/dev/video0/1`, safety
      status `enabled=yes, action=heaters_off`; temporary
      `critical_action=none` overrides removed; stale power-loss checkpoints
      discarded; upload through nginx HTTP 201 ~2 s on both; test upload files
      removed. K1 SE user's failed test print state cleared by reboot.

### v1.7.3 (2026-12-26)

- [x] Diagnosed K1 SE Mainsail "failed to upload": Moonraker's Cura object
      processing took ~142 s on a 37 MB G-code; the upload HTTP response
      waited for it and nginx's 60 s default returned 504 though the file was
      saved. Metadata subprocess timing confirmed in Moonraker log.
- [x] Fix: nginx API/`/upload/` proxy read/send timeouts raised to 600 s;
      Moonraker `file_manager._finish_gcode_upload` now waits at most 2 s for
      metadata and lets slow object processing continue in the background.
      Added Moonraker recipe patch `0003-file_manager-do-not-block-upload-on-metadata.patch`
      and `patch` manifest support in `tools/rootfs-overlay.py`.
- [x] Runtime test on K1 SE (v1.7.2): 37.1 MB unprocessed Cura G-code uploaded
      through nginx returned **HTTP 201 in 9.78 s** (previously 504 after 60 s;
      first upload returned 201 after 142.7 s), file saved intact; background
      metadata/object processing finishing checked separately.
- [x] Built v1.7.3 rootfs (`k1c-ng-v1.7.3-rootfs.squashfs`, 52,367,360 B
      SHA-256 `d49a68f9308fc4aa0c5b39c4aebf57dac42ee48a08fabfaff3a3ba6b00971189`;
      reports `K1C-NG 1.7.3 (helix)`), unchanged v1.7.2 kernel
      (`k1c-ng-v1.7.3-xImage` SHA-256 `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e`),
      release zip 57,719,310 B SHA-256
      `f38c14e9063b43bbd03a47d7027a57d935d1fd3ef595a5c63e1de025cad4a28f`.
- [x] Published v1.7.3 as Latest at
      https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.3 (commit
      `4b654b8`, tag `v1.7.3`; assets downloaded and hashes verified).
- [x] Deployed v1.7.3 to both printers (kept slot 2, slot 1 v1.7.2 fallback):
      K1C ST7701 21522 kHz, K1 SE GC9503 23220 kHz, camera `/dev/video0/1`,
      systemd running 0 failed, UI/Klipper/Moonraker/nginx/camera active;
      uploads through nginx returned HTTP 201 (~2 s) on both.
- [x] Incident: K1 SE deployment reboot interrupted a just-started print
      (`CK1C_plug_16x254mm.gcode`, byte 1067/0.003%, heating/homing, no layer).
      After reboot Klipper reported `Can not update MCU 'mcu' config as it is
      shutdown`; `FIRMWARE_RESTART` via Moonraker recovered it (ready, standby,
      Moonraker warnings [] and failed []). The incomplete power-loss
      checkpoint from that interrupted print was discarded with
      `POWERLOSS_DISCARD` because no layer had been reached.

### v1.7.2 (2026-12-26)

- [x] Built patched Linux 7.3.10 kernel for K1 SE display support in the local
      QEMU TCG VM (`vm-build/run`), with same config/ABI as v1.7.1; only
      `panel-sitronix-st7701.c` changed (GC9503CV init/mode/reset selected by
      `lcm_id=1`). Kernel `k1c-ng-v1.7.2-xImage` 5,347,808 B SHA-256
      `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e`.
- [x] Built v1.7.2 rootfs from v1.7.1 base + repo overlay: `k1c-ng-v1.7.2-rootfs.squashfs`
      52,637,696 B SHA-256
      `a4f2de7508673275a4ad39791ed02ba37f7a06e32ef8e1a30c9bdedb9f644f4f`;
      reports `K1C-NG 1.7.2 (helix)`, `VERSION_ID=1.7.2`, `BUILD_ID=20261226`.
- [x] Published K1C-NG v1.7.2 release with `k1c-ng-v1.7.2-xImage`,
      `k1c-ng-v1.7.2-rootfs.squashfs`, `SHA256SUMS`,
      `k1c-ng-v1.7.2-release.zip` (57,989,411 B SHA-256
      `77f09c08aa125fc74b3c27a02f15dc92b30e68105ff1e20581bfcb769d174807`),
      release notes `docs/RELEASE-NOTES-v1.7.2.md`. Release:
      https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.2
      (commit `63d587a`, annotated tag `d19e9d7b...`, marked Latest; downloaded
      assets re-checked against `SHA256SUMS`, zip integrity checked).
- [x] K1 SE trial boot of v1.7.2 (slot 1): GC9503 mode
      `480x800` 50 Hz/23220 kHz, connector connected, framebuffer renders UI,
      `k1cng-ui` ready, systemd running 0 failed, 23/23 release checks passed
      on the trial boot. Kept and rebooted v1.7.2 in slot 1; slot 2 holds the
      previous GC9503-test v1.7.1 image as A/B fallback. Touch input verified
      by on-screen self-check driving G28, 25-point mesh, shaper and PID
      calibration (saved: shaper X 129.8 Hz / Y 59.2 Hz, extruder PID).
      Camera UVC probe timed out on one boot (known intermittent dwc2/USB
      issue); after the self-check and a reboot `/dev/video0/1` returned and
      two live snapshots differed. Kept boot verified: systemd running
      0 failed, M114/M115/GET_POSITION/QUERY_ENDSTOPS/BED_MESH_OUTPUT OK,
      MCUs invalid 0, UI ready, 117 MB available RAM.
- [x] Rebuilt v1.7.2 release assets with the GC9503 patch and seed-webcam
      fix; published to GitHub releases (tag `v1.7.2`).
- [x] Updated K1C to v1.7.2 via the updater: trial boot slot 1 passed 23/23
      release checks (camera live), kept and rebooted; ST7701 mode unchanged
      (`21522` kHz) and slot 2 keeps v1.7.1 as fallback.

## Phase 7 - Post-release setup checks and second printer (2026-12-26)

- [x] Investigate the K1C initial-setup first homing failure that succeeded on
      retry (read-only log analysis on the K1C). Root cause confirmed
      (high confidence): it was the **stale reference-K1 load-cell tare**
      (`reference_tare_counts = 422186, 422186, 422185, 422185`) still in
      `printer.cfg` before the per-printer tare fix; at 19:57:03 UTC the
      touchscreen self-check sent G28, X/Y sensorless homing finished, then
      Z homing aborted with `Load Cell Probe Error: current absolute force of
      19551.3g exceeds force_safety_limit (+/-2000.0g) before probing!`.
      `LOAD_CELL_CALIBRATE TARE=true SAVE=true` + `SAVE_CONFIG` at 19:59-20:02
      saved `169576, -417769, 15719, -361434`; a retry G28 succeeded. The
      touchscreen Retry press at 20:03:55 therefore succeeded after the tare
      fix, not because the failure was transient. The old `_K1OS_CHAMBER`
      digit-name bug occurred once earlier at 19:19:23 (`Unknown command:"_K1"`)
      and is fixed; no MCU/TMC/timeout/fault errors were found. At 20:06 the
      OTA to v1.7.1 restarted the host during the running self-check, after
      which the full self-check re-ran and completed successfully: G28,
      25-point bed mesh, `SHAPER_CALIBRATE` (X 2hump_ei 51.8 Hz, Y mzv
      55.6 Hz), extruder quick PID (Kp=24.368 Ki=2.354 Kd=63.050), SAVE_CONFIG.
      Private homing investigation report kept off the public repo.
- [x] Follow-up from homing investigation (resolved in v1.7.6): fresh
      conversions no longer seed reference-K1 tare; `k1os-boot-fix` auto-zeroes
      via `LOAD_CELL_CALIBRATE TARE=true SAVE=true`; `k1os_update.require_idle`
      also refuses while `idle_timeout.state == "Printing"` (calibration/macro);
      safety logs "Klipper is ready" after reconnect.
- [x] Probed the Creality K1 SE read-only and backed up stock p1..p8 (MD5
      verified, off-printer) plus stock Klipper config. Result: board/S12,
      X2000, RAM, stock DTB (byte-identical to K1/K1C), eMMC layout, Wi-Fi,
      camera, ADXL/load cells and three MCUs are compatible; **display is
      incompatible** (GC9503CV `lcm_id=1` vs only ST7701 `lcm_id=3` supported),
      no USB Ethernet dongle, open frame (no chamber/fan1/fan2). Stock config
      had Helper Script/KAMP/`virtual_pins` additions incompatible with
      zklippy; clean official `K1_SE_CR4CU220812S12` config plus measured
      `input_shaper` (ei 71.6 Hz X/Y) was staged before first boot.
- [x] Installed published v1.7.1 into K1 SE slot 1 (stock ran slot 2), trial
      booted, flashed all three MCUs to `mcu0_224_000`/`noz0_228_000`/
      `bed0_223_000`, ran `LOAD_CELL_ZERO` (seed tare read 25,279.9 g fake
      force; saved `-169480, -130497, -285001, -676823`, read-back -0.1 g,
      6.3 g after reboot), controlled `G28` twice (trial + kept, success),
      release checks 23/23 on trial and kept boots, kept and rebooted.
      Final: slot 1 kept (`ota:kernel`), stock slot 2 byte-identical to
      backup, systemd running 0 failed after working around fresh-install
      `k1os-seed-webcam` DB bug, camera/Wi-Fi/Moonraker/Klipper/MCUs healthy,
      0 invalid bytes, `/usr/data` 4.5G free. K1 SE is headless-only for now
      (panel unsupported). See `docs/K1SE-PORT.md`.
- [x] Updated docs/TODO for the K1 SE probe/install and homing investigation
      (`docs/K1SE-PORT.md`, `LIMITATIONS.md`, README docs index).
- [x] Fresh-install Moonraker seeding fix in v1.7.2: `k1os-seed-webcam`
      catches HTTP 404 for a missing `mainsail/general` key, creates it with
      `printername=K1C-NG`, so `k1os-seed-webcam.service` no longer fails on a
      brand-new database. Still open: make fresh-install tare seeding safe
      without manual `LOAD_CELL_ZERO` (auto-zero or no reference-K1 counts).
- [x] K1 SE display support in v1.7.2: reverse-engineered stock
      `lcd_gc9503cv_ue_480_800.ko` (init list, reset/power timing,
      `lcdc_data` mode/flags), added runtime `lcm_id=1` selection in
      `panel-sitronix-st7701.c`, kept `lcm_id=3` ST7701 for K1/K1C; built
      the patched 7.3.10 kernel in the QEMU TCG build environment, trial
      booted K1 SE, verified GC9503 mode `480x800`/50 Hz/23220 kHz,
      rendered framebuffer UI, `k1cng-ui` ready, 23/23 release checks,
      kept and deployed v1.7.2. See `docs/K1SE-PORT.md`.
- [x] Follow-up resolved in v1.7.6: updater waits while G-code is busy
      (`idle_timeout` state), safety ready line logged after reconnect, and
      console responses already enforce the single `K1C-NG:` prefix.

## Phase 5 - Remaining work / follow-ups

- [x] Publish K1C-NG v1.7.0 release:
      https://github.com/peva3/K1C-Next-Gen/releases/tag/v1.7.0 (tag `v1.7.0`,
      annotated; release marked Latest, 2026-12-26). Assets:
      `k1c-ng-v1.7.0-xImage` 5,349,152 B SHA-256
      `770302361e573179d504fa59b950fffb6bac8675478039b51c42bc5ed249e75b`;
      `k1c-ng-v1.7.0-rootfs.squashfs` 52,228,096 B SHA-256
      `5ffa6d3053cabe2046b6ea75ddab0d50046e033f8b506e055bba64a49d5f826b`
      (reports `K1C-NG 1.7.0 (helix)`, `VERSION_ID=1.7.0`, `BUILD_ID=20261226`);
      `SHA256SUMS`; `k1c-ng-v1.7.0-release.zip` 57,577,896 B SHA-256
      `04ef288be71ebdde2c4534ddd479eb4b47384ad32af8742b2606d2bff7825467`
      (images + checksums + install README + flash/USB recovery tools).
      All four assets downloaded back from GitHub and hashes matched.
      Added `docs/K1C-RELEASE.md`, `docs/RELEASE-NOTES-v1.7.0.md`; bumped
      `DISTRO_VERSION` to 1.7.0 and taught `tools/rebrand-rootfs.py` to stamp
      `os-release`/`/etc/issue*`/`BUILD_ID` from `k1os.conf`.
- [x] Installed the published v1.7.0 release on the K1C through the updater:
      trial booted slot 1 (`root=/dev/mmcblk0p7`, 1.7.0), kept it, rebooted
      and verified `running/next: ota:kernel`, `keep: yes`, systemd running
      with 0 failed units, `k1cng-ui`/klipper/moonraker/nginx/camera active,
      Klipper ready/standby, `k1os-safety status` OK, CLI/macros/profiles
      present; updater check reports `K1C-NG is up to date`; `/usr/data/k1os/update`
      cleaned. Slot 2 remains previous feature image fallback; stock p1..p8
      backups stay off-printer.
- [ ] Do not run a print until motion/config differences are reviewed; run
      controlled motion/heat/probe checks first. K1C config conversion and all
      three open MCU firmwares are working, but no print has been attempted.
      New features (powerloss resume, chamber heat soak, diagnostics resonance,
      safety critical cutout) also need controlled hardware tests before
      relying on them for a real print.
- [ ] Test physical mask-ROM recovery flow (BOOT+RESET, `a108:eaef` on PC,
      `tools/usbboot/usbboot.py` marker swap) and serial J1 console access.
- [ ] Capture a clean early-boot dmesg and review for 7.3.10 known issues
      (USB controller soft reset hangs ~1/45 boots, CPU capped 912 MHz, no CPU
      hotplug/suspend, 2-4 spurious interrupts per boot). Monitor boot
      reliability over several cold/warm boots.
- [ ] Back up p9/p10 selectively if needed for stock restore expectations.
- [ ] Optionally carry K1C Klipper config defaults directly in the image /
      conversion path rather than relying on stock config seeding.
- [ ] Review generated docs/site branding for K1C-NG where appropriate while
      preserving upstream attribution.
- [x] Research X2000 floating-point errors at 1200 MHz: documented that this
      is a hardware timing/voltage/thermal marginality of the XBurst2 FPU on a
      fixed 0.9 V rail, reproduced on our K1C (1 wrong result in 34,174 warm
      two-thread rounds at 1200 MHz; clock restored and verified at 912 MHz),
      cross-checked stock K1C/Kalico and NebulaOS X2000 data, and added
      `docs/DIAGNOSTICS.md`. No safe software-only 1200 MHz workaround
      found; keep 912 MHz (or consider 864 MHz for extra margin).
- [ ] Update this TODO after every milestone.

## Open risks / questions

- Stock K1C originally booted from slot 2; this printer moved to kept slot 1
  during the first upgrade (stock slot 2 fallback), then the 2026-12-26
  feature update was written into slot 2 and kept there, then the published
  v1.7.0 release was written into slot 1 and kept there (slot 2 now holds the
  previous feature image as fallback). Stock slot 2 partitions are overwritten
  on the printer, but verified p1..p8 stock backups are kept locally/off-printer.
  Never overwrite the running slot; stock SPL has no boot counter, so a
  pre-systemd hang still requires mask-ROM USB recovery (not physically tested
  yet).
- K1C MCU firmware versions and Klipper config differ from K1; kernel boot and
  communication are verified, print-readiness is not.
- Full from-source Yocto image build still needs private `zklippy` /
  `k1-k1cng-ui` repos; current image is a locally assembled/rebranded rootfs
  based on the K1C-NG 1.6.3 release plus Linux 7.3.10 kernel/modules.
- 7.3.10 upstream known issues (from k1-linux README): USB controller soft
  reset hangs ~1/45 boots, CPU capped at 912 MHz (FP errors above), no CPU
  hotplug/suspend, 2-4 spurious interrupts per boot. Verify whether any affect
  K1C over time.
- GitHub Actions removed from fork; do not re-add workflows if avoiding
  Actions charges.
