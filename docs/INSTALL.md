# Installing K1C-NG on a K1C or K1 SE

K1C-NG runs on the Creality K1C (2023, mainboard `CR4CU220812S12`) and the Creality K1 SE (same board family). It supports both known display panels: ST7701 `lcm_id=3` on K1/K1C and GC9503CV `lcm_id=1` on K1 SE. Always keep the other system slot intact and backed up.

> **Read [LIMITATIONS.md](LIMITATIONS.md) first.** Only `lcm_id=1` and `lcm_id=3` panels are driven; other stock panels leave the screen dark while Mainsail and SSH still work. The stock bootloader has no boot counter, so a kernel that hangs before systemd needs USB mask-ROM recovery ([tools/usbboot/README.md](../tools/usbboot/README.md)). Never write the slot you are currently running.

## 1. Before you start

You need:

- A working stock K1C or K1 SE on firmware 1.3.x, reachable over SSH as `root`. Creality's published root password applies; enable key login before flashing if you can.
- A USB keyboard/mouse not required — the touchscreen works once K1C-NG boots on `lcm_id=1` or `lcm_id=3`.
- Free space on `/usr/data` (about 4 GB for update downloads and staging; final release assets are ~60 MB plus the images).
- The release files from [our Releases](https://github.com/peva3/K1C-Next-Gen/releases):

```bash
gh release download v1.7.6 -R peva3/K1C-Next-Gen -D release-v1.7.6/
cd release-v1.7.6/
sha256sum -c SHA256SUMS
```

The release zip contains `k1c-ng-vX.Y.Z-xImage`, `k1c-ng-vX.Y.Z-rootfs.squashfs`, `SHA256SUMS`, `README-INSTALL.md`, `tools/flash-slot2.sh` and `tools/usbboot/` (Windows: use `shasum -a 256 -c SHA256SUMS` or `certutil -hashfile`).

## 2. Back up the stock eMMC

The printer has two system slots and a shared `/usr/data` partition:

| Partition | Contents |
|---|---|
| `p1` | Boot marker (`ota:kernel` = slot 1, `ota:kernel2` = slot 2) |
| `p2`–`p4` | Boot metadata / RTOS partitions (including `zero.bin`) |
| `p5`, `p6` | Kernel slots 1 and 2 (8 MiB each) |
| `p7`, `p8` | Root filesystem slots 1 and 2 (300 MiB each, SquashFS) |
| `p9` | Stock overlay (not used or written by K1C-NG) |
| `p10` | `/usr/data` shared writable partition |

Back up at least `p1`–`p8` off-printer and compare each MD5 with `md5sum` on the printer. A simple backup from a machine with SSH access:

```bash
mkdir -p k1c-stock-backup
for p in 1 2 3 4 5 6 7 8; do
  ssh root@<printer-ip> "dd if=/dev/mmcblk0p$p bs=1M status=none" > k1c-stock-backup/mmcblk0p$p.bin
  ssh root@<printer-ip> "md5sum /dev/mmcblk0p$p"
  md5sum k1c-stock-backup/mmcblk0p$p.bin
done
```

The sums must match. Keep the backup and the newest stock OTA files on `/usr/data` until you are satisfied with K1C-NG. `p9` and `p10` are not backed up by this script; copy important user files from `/usr/data` separately.

## 3. Install into the inactive slot

Check which slot stock is running:

```bash
ssh root@<printer-ip> "grep -o 'root=/dev/mmcblk0p[0-9]*' /proc/cmdline"
```

- `root=/dev/mmcblk0p7` = slot 1 running → write **slot 2** (`SLOT=2`)
- `root=/dev/mmcblk0p8` = slot 2 running → write **slot 1** (`SLOT=1`)

Stock K1C 1.3.5.22 and K1 SE units commonly boot slot 2, so the typical command is `SLOT=1`. The flashing script refuses to write the running slot and verifies read-back MD5 before touching the boot marker.

Set `KERNEL`, `ROOTFS`, `PRINTER`, `SLOT`; use your SSH key (`KEY=` and `PUBKEY=`) or `k1_printer_ecdsa` in `~/.ssh`. On stock there is no Moonraker, so pass `IDLE=1`:

```bash
# Example: stock running slot 2 -> write slot 1
KERNEL=k1c-ng-v1.7.6-xImage ROOTFS=k1c-ng-v1.7.6-rootfs.squashfs \
  PRINTER=root@<printer-ip> SLOT=1 IDLE=1 tools/flash-slot2.sh --write

KERNEL=k1c-ng-v1.7.6-xImage ROOTFS=k1c-ng-v1.7.6-rootfs.squashfs \
  PRINTER=root@<printer-ip> SLOT=1 IDLE=1 tools/flash-slot2.sh --switch
```

If stock runs slot 1, use `SLOT=2` for both commands.

## 4. First boot (trial) and keeping it

1. **Power the printer off and on** (cold start). The first cold start flashes the three MCUs with the open K1C-NG firmware and boots the new slot.
2. Open `http://<printer-ip>/` in a browser or use the touchscreen. The UI and hostname show **K1C-NG**. On a K1 SE the GC9503CV panel comes up automatically from `lcm_id=1`; K1C uses the ST7701 `lcm_id=3` path.
3. The new system is running as a **trial**: the boot marker points at the other slot, so a power cycle returns to the previous system until you keep it.
4. When satisfied, run `k1os-slot keep` over SSH, press **Keep** on the screen, or enter `SLOT_KEEP` in Mainsail's console:

```bash
ssh root@<printer-ip> k1os-slot keep
ssh root@<printer-ip> k1os-slot status
# running: ota:kernel (or ota:kernel2), next: same, keep: yes
```

`k1os-slot release` drops the keep marker and switches the next boot to the other slot.

### First-start checklist and known first-boot fixes

- **MCU shutdown after a warm reboot:** if Klipper reports `Can not update MCU 'mcu' config as it is shutdown`, v1.7.6+ `k1os-boot-fix` automatically sends `FIRMWARE_RESTART` (up to two attempts) once Moonraker is up. If it still reports the error, run `FIRMWARE_RESTART` in Mainsail/console or restart `klipper.service`; this is a known warm-reboot state, not a bad flash.
- **Load-cell zero on first boot:** fresh v1.7.6+ installs zero the load cells automatically (`k1os-boot-fix`, marker `.k1os-tare-pending`) once Klipper/Moonraker are ready, before the first homing; keep the bed empty during the first boot. Printers upgraded from an older release keep their saved tare. If the first `G28` still aborts with `current absolute force of ... exceeds force_safety_limit`, run `LOAD_CELL_ZERO` in the console with the bed empty (or `LOAD_CELL_CALIBRATE TARE=true SAVE=true` then `SAVE_CONFIG`). Do not print until `LOAD_CELL_READ` shows near-zero force.
- **First-start self-check:** the guided check homes, probes a 25-point mesh, calibrates input shaping and heater PID. It can take ~10–25 minutes, especially the bed `PID_CALIBRATE ... METHOD=quick` step. Do not start a print while it is still running — Klipper queues new commands behind the self-check request and the print start may look like it did nothing. Wait for the guide to finish, or restart `klipper.service` to abort it before starting a print.
- **Random pause / `Filament Sensor filament_sensor: runout event detected`:** the mainboard `PC15` runout switch can glitch while filament is present and Klipper's default is no debounce. K1C-NG sets `debounce_delay: 1.0` on both filament switches automatically (existing values preserved). If `filament_sensor` still false-triggers, set `pause_on_runout: false` and remove its `runout_gcode` in `/usr/data/k1os/printer_data/config/printer.cfg` while keeping `filament_sensor_2` (`nozzle_mcu:PA10`) active, then inspect/replace the PC15 switch/wiring; restart `klipper.service` after editing.
- **K1 SE:** no chamber thermistor, chamber fan or auxiliary fans; `k1os-chamber` stays disabled by default and `k1os_safety` skips the absent chamber sensor. Use the **K1 SE** panel automatically (`lcm_id=1`).
- **Camera on a fresh boot:** occasionally the USB camera fails its first probe and no `/dev/video*` appears (the Linux 7.3.10 `dwc2` USB controller soft-reset issue affects about 1 in 45 boots and can also affect the K1C USB Ethernet adapter). Reboot the printer; if it persists, check `dmesg | grep -i uvc` and `systemctl status k1os-camera`.
- **Ethernet on K1C:** the USB Ethernet adapter (RTL8156, interface `enu1u2c2`) works through `cdc_ncm`; Wi-Fi is 2.4 GHz on both printers.
- **`/usr/data` maintenance:** the shared ext4 partition has no journal. v1.7.6+ runs `e2fsck -p` before mounting it on every boot (`k1os-fsck-data.service`), which clears the "mounting unchecked fs" warning and repairs simple inconsistencies. For deeper repairs or to add a journal, unmount it from a maintenance boot and run `e2fsck -f` / `tune2fs` (not in the image).

## 5. Updating an existing K1C-NG printer

Keep the running slot first; the updater refuses to write from a trial or while a print is active:

```bash
ssh root@<printer-ip> k1os-slot keep
curl -s -X POST http://<printer-ip>/server/k1os/update/check
curl -s -X POST http://<printer-ip>/server/k1os/update/install
```

Or use **Settings → System update** on the touchscreen / Mainsail. The updater downloads the latest release assets from `peva3/K1C-Next-Gen`, checks `SHA256SUMS`, writes the inactive slot, verifies read-back and sets the next boot to the updated slot as a trial. Reboot, verify the new version, then run `k1os-slot keep` once more.

Manual update over SSH:

```bash
# copy kernel + rootfs into the inactive slot, switch and reboot
scp k1c-ng-vX.Y.Z-xImage k1c-ng-vX.Y.Z-rootfs.squashfs root@<printer-ip>:/usr/data/k1os/update/
ssh root@<printer-ip> "/usr/libexec/k1os/update install \
  /usr/data/k1os/update/k1c-ng-vX.Y.Z-xImage \
  /usr/data/k1os/update/k1c-ng-vX.Y.Z-rootfs.squashfs"
ssh root@<printer-ip> reboot
```

## 6. Both slots and going back to stock

K1C-NG keeps the previous system in the other slot. To switch back:

```bash
ssh root@<printer-ip> k1os-slot release   # next boot is the other slot
ssh root@<printer-ip> reboot
```

If the other slot is your stock firmware backup, it boots stock 1.3.5.22 again. Going back to stock is done by restoring the stock `p5`/`p7` (slot 1) or `p6`/`p8` (slot 2) images from your verified backup and pointing `p1` to that slot (or flashing a stock OTA from Creality). A cold boot makes stock reflash its own MCU firmware. See [K1C-PORT.md](K1C-PORT.md) and [K1SE-PORT.md](K1SE-PORT.md) for the exact partition mapping and backup notes.

## 7. Recovery

- **Trial fallback:** with the stock bootloader, the trial marker is switched back at boot; a power cycle before `k1os-slot keep` returns to the previous slot as long as the new system reaches the trial-boot service.
- **Kernel hang before systemd / no SSH:** use the USB mask-ROM procedure in [tools/usbboot/README.md](../tools/usbboot/README.md) (short BOOT + RESET pads, USB cable to a computer, `a108:eaef` USB ID, `usbboot.py --swap-ota` to point the marker at the known-good slot). The tool also supports reading the marker and inspecting partitions; test it before relying on it.
- **Klipper config problem:** K1C-NG keeps backups under `/usr/data/k1os/printer_data/config/config_backups/` and conversion backups `config.creality-*`. If a configuration edit prevents Klipper starting, restore the backup and restart `klipper.service`.
- **Printer unresponsive but reachable over network:** `systemctl restart klipper` (clears queued macro/G-code jobs), `k1os-safety status`, `k1os-diag status`, and inspect `/usr/data/k1os/printer_data/logs/klippy.log` + `/usr/data/k1os/log/safety.log`.

There is **no `.ota.img`** in K1C-NG releases at present: releases ship `xImage`, rootfs squashfs, `SHA256SUMS` and a zip containing the images, install notes and flashing/USB recovery tools. The in-UI updater and `tools/flash-slot2.sh` are the supported install paths.
