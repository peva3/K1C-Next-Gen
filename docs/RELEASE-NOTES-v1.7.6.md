# K1C-NG v1.7.6

Reliability and safety hardening release for **K1C-NG** on the Creality K1C
and Creality K1 SE, from the deep sweep of the idle K1C and the local codebase.
Includes everything from v1.7.5 (filament debounce, safety cool-down, upload
fixes). The kernel is unchanged from v1.7.2/v1.7.3/v1.7.5.

## Changes

- **Tornado 6.4.2 HTTP error responses fixed.** `tornado/web.py` referenced
  `httputil._ABNF`, which the installed `httputil.py` lacks, so HTTP 503/error
  responses during Klipper restarts raised `AttributeError` and reset the
  connection. A compatibility check uses `_ABNF` when present and an RFC
  reason-phrase fallback otherwise. Verified on the printer with a 503 status
  whose reason was preserved.
- **Upload-and-start metadata race fixed.** v1.7.3's 2 s upload metadata wait
  still let a print start while Cura object preprocessing was rewriting the
  G-code (observed 2.5 minutes after an upload-and-start). Upload-only requests
  keep the non-blocking 2 s path; requests with `print=true` now wait for
  metadata completion before starting or queueing the print, so
  `EXCLUDE_OBJECT` markers and metadata are present at `START_PRINT`.
- **Safety critical action cannot sit behind a long macro.** `heaters_off`
  still sends `TURN_OFF_HEATERS`, but if it has not finished after
  `heaters_off_fallback_seconds` (default 3 s) and any heater is still
  commanded on (or Klipper state cannot be queried), the supervisor calls
  Klippy's direct `emergency_stop` webhook and records `escalated: true`. If
  heaters are already off, no emergency stop is issued. The safety log now
  records `Klipper is ready` after a Moonraker reconnect too.
- **Automatic first-boot load-cell zero.** Fresh configurations no longer seed
  another printer's reference tare. `k1os-kalico-config` writes
  `.k1os-tare-pending`, and the new `k1os-boot-fix` service waits for
  Klipper/Moonraker, runs `LOAD_CELL_CALIBRATE TARE=true SAVE=true` and
  `SAVE_CONFIG`, verifies `reference_tare_counts` was written, and clears the
  marker. A print in progress defers it to the next boot. Existing printers
  keep their saved tare.
- **Warm-reboot MCU shutdown recovery.** `k1os-boot-fix` detects Klipper's
  specific `Can not update MCU 'mcu' config as it is shutdown` boot error and
  sends `FIRMWARE_RESTART` automatically (up to two attempts); unrelated
  Klipper errors are left alone.
- **`/usr/data` checked before mount.** `k1os-fsck-data.service` runs
  `e2fsck -p /dev/mmcblk0p10` before `usr-data.mount`. It cleared the
  "mounting unchecked fs" warning and repaired the journal-less partition on
  the first v1.7.6 boot. The mount still decides usability; failures are
  logged and do not hide the boot.
- **IPv6-disabled kernel and Tornado outbound HTTP.** `TCPClient.connect` now
  probes each resolved address family once and drops unsupported families
  before Happy Eyeballs tries a secondary IPv6 address, eliminating the
  periodic `OSError [Errno 124] Address family not supported by protocol`
  callbacks. Moonraker's optional Moonlight announcement feeds are disabled by
  default via a new `k1os-announcements.conf` fragment.
- **Network/DNS cleanup.** `/etc/resolv.conf` points at systemd-resolved's stub
  resolver, merging/caching the Ethernet and Wi-Fi DHCP servers instead of
  emitting duplicate entries and "Too many DNS servers configured". DHCP
  `UseHostname=false` stops the networkd "Could not set hostname" log lines;
  Wi-Fi remains as a lower-metric fallback.
- **Diagnostics idle warnings fixed.** `k1os-diag status` falls back to saved
  `configfile.config.input_shaper` values when zklippy reports nulls at
  standby, analyzes the saved default bed mesh as "(saved; not loaded)" when no
  mesh is active, and falls back to configured load-cell trigger/limit values.
  A healthy idle printer no longer reports missing shaper/mesh warnings (a
  genuinely uneven saved mesh is still reported as a mesh warning).
- **Updater waits for calibration/macros.** `k1os_update.require_idle` also
  checks `idle_timeout.state == "Printing"`, so an update is refused while
  `SHAPER_CALIBRATE`, `PID_CALIBRATE`, the first-start self-check or a long
  macro holds the G-code queue even though `print_stats.state` is `standby`.
- **Documentation:** updated install/first-boot, Kalico calibration, features,
  limitations, safety and diagnostics docs.

## Download

| Asset | Size | SHA-256 |
|---|---|---|
| `k1c-ng-v1.7.6-xImage` | 5,347,808 B | `cdeb1c1c515735c983c72fa9d9f41d365ec3195b06bb00b4e813bb093e3c8a4e` |
| `k1c-ng-v1.7.6-rootfs.squashfs` | 52,236,288 B | `ef565025361ddc03c02b1b56f460c54cec385dd608c3a4d9ae128e266e65e330` |
| `SHA256SUMS` | 183 B | `04994119e9044ed9c0478143bb611933e83705aa9b42397fb1efa580a82057c3` |
| `k1c-ng-v1.7.6-release.zip` | 57,586,816 B | `33f92eabb30de6b38d51d20e5ecf283cb905002a19a36cc4c287660aa5325b59` |
| `k1c-ng-v1.7.6-zklippy-src.tar.gz` | 2,460,445 B | `53363b432ea364a0a7677d231802bd2ae11b294426007e4c5cdabc59e0604f05` |
| `k1c-ng-v1.7.6-k1cng-ui-src.tar.gz` | 611,450 B | `d3931231b56334c168f93eb83d6a812634926c6fa897b83d91bcf68aac57b7b6` |

The rootfs reports `K1C-NG 1.7.6 (helix)` and `BUILD_ID=20261227`. The kernel
is the unchanged Linux 7.3.10 K1C/K1 SE image (`lcm_id=3` ST7701 and
`lcm_id=1` GC9503CV). Verify with `sha256sum -c SHA256SUMS`.

## Updating and validation

Update from **Settings > System update**, Mainsail, or over SSH with
`k1os-update install <xImage> <rootfs.squashfs>`. The update writes the
inactive slot and starts as a trial; run `k1os-slot keep` after checking it.

Validated on the K1C: trial and kept boots on slot 1, 23/23 release checks
passed, systemd 0 failed, Moonraker no warnings/failed components, upload
through nginx returned HTTP 201 in 2.4 s, Tornado 503 response works,
`/usr/data` fsck clean on the second boot, `k1os-boot-fix` finished after
Moonraker readiness, and the new diagnostic status reports saved shaper and
mesh values. After its print finished, the K1 SE was also updated: trial and
kept boots on slot 2 (slot 1 v1.7.4 fallback), GC9503 `23220` kHz display,
GT911 touch, `/dev/video0/1` live camera frames, k1cng-ui/Klipper/Moonraker/
nginx/camera/Wi-Fi active, systemd 0 failed, Moonraker no warnings/failed
components, safety OK with the absent chamber sensor skipped and chamber
feature off, saved load-cell tare preserved, fsck clean after keep, and no new
Tornado/IPv6/network warnings.

K1C-NG code is MIT; the rootfs includes GPL components, with source archives
`k1c-ng-v1.7.6-zklippy-src.tar.gz` and `k1c-ng-v1.7.6-k1cng-ui-src.tar.gz`
attached to this release. No bootloader, RTOS or `mmcblk0p9` content is
included.
