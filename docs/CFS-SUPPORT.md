# CFS (Creality Filament System) support — scope and plan

Status: **scoped, not implemented** (2026-12-27). K1C-NG v1.7.6 does not yet
drive a CFS unit. This note records what a CFS retrofit involves, why starting
a print from Moonraker/Fluidd currently fails on rooted stock CFS firmware, and
a phased path to first-class K1C-NG support.

## The question

A K1C owner with a rooted pre-2025 K1C runs a CFS (4-slot filament box) plus a
nozzle wipe on the purge bucket. With the current stock CFS firmware, a print
only works when started from the Creality app or the printer's screen button;
starting it directly from Moonraker/Fluidd does not run the CFS preparation
sequence, so the print fails.

That is a **print-start integration** problem before it is a motor-control
problem: on stock firmware a local Creality service/macro path sends
`BOX_START_PRINT` and `BOX_START_PRINT_EXTRUDE_MATERIAL START_PRINT=8` before
the purge, and Moonraker/Fluidd direct starts bypass it. The CFS hardware and
the basic protocol are already understood by the community; K1C-NG needs to
own the whole workflow if it is going to replace the Creality app.

## What the K1-series CFS hardware is

The K1-series CFS upgrade kit is a 4-slot filament box with its own feeder
motors, a buffer, a filament sensor/cutter path and RFID/consumption tracking.
It connects through a USB-to-RS485 adapter based on the CH340/CH341 chip
(230400 baud, 8N1), typically enumerating as `/dev/ttyUSB0` or
`/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`. The 6-pin connection
carries RS485 A/B, 24 V, GND and a buffer switch GPIO. The cutter/buffer and
nozzle purge-bucket arrangement varies between kits; a pre-2025 K1C uses the
purge-bucket wipe/cutter layout, and cutter/nozzle-touch coordinates differ per
printer installation.

Newer CFS-C/K2 hardware uses a CAN/SocketCAN link (1 Mbit) rather than the K1
kit's USB-RS485 link. The protocol and driver are different; **identify the
exact kit, firmware and bus before writing any driver**. Known stock versions
seen in the field include K1-series CFS firmware 2.3.5.34 and CFS firmware
1.1.0.27.

## Known K1 RS485 protocol (community reverse engineering)

Frame format:

```text
[0xF7] [ADDR] [LEN] [STATUS] [FUNC] [DATA ...] [CRC8]
```

- `LEN = len(DATA) + 3`
- CRC-8 polynomial `0x07`, initial value `0`, computed over `LEN` through `DATA`
- Controller addresses `0x01`–`0x04`; slots A–D are bitmasks `0x01`, `0x02`,
  `0x04`, `0x08` on a controller
- Auto-addressing uses `0xA0`–`0xA3`; the box can take ~9.5 s to wake

Observed function codes:

| Function | Purpose / notes |
|---|---|
| `0x02` | RFID / material information |
| `0x03` | Remaining filament |
| `0x04` | Set box mode: feed (`[00][01]`), print lock (`[slot][00]`) |
| `0x05` | Buffer state |
| `0x08` | Hardware status |
| `0x0A` | Box state (e.g. byte 3 `0x02` = print-locked) |
| `0x0D` | Preload arm/disarm (`[0x0f][0x00]` / `[0x0f][0x01]`) |
| `0x0E` | Measuring wheel value (big-endian float) |
| `0x0F` | Feeder engage/release (the K1 CAN build has used `0x07` here; verify against captures) |
| `0x10` | Extrude process `[slot][stage_hi][stage_lo]`: `00/00` init, `04/00` engage, `05/00` sensor-gated push, `06/00` settle, `07/03` finalize |
| `0x11` | Retrude: START `[slot][00]`, retract `G1 E-15 F360`, then FINISH `[slot][01]` |
| `0x14`, `0xF0` | Version / serial |

Safety notes from the community implementations:

- The CFS motor path can bypass Klipper's cold-extrude protection. Require a
  proven melt temperature (≥170 °C minimum, typically ~220 °C for the
  material/profile) before any feed, retrude, flush or cut; never let a macro
  cold-extrude.
- Do not hard-code cutter/wipe coordinates from someone else's printer; make
  them configurable and calibrate per printer/purge-bucket geometry.
- Staged extrude/retrude operations need timeouts, buffer/sensor feedback,
  latched-error clearing and recovery for a power cut or jam.

Community references (all external, verify against your own hardware):

- `tomaspakosta/k1c-cfs-klipper` — GPL-3.0 protocol client validated on a real
  K1C: discovery, status, RFID, extrude/retrude and all four slots; draft
  Klipper extra, cut/toolchange/flush/T0–T3 macros and cutter-lever position
  helper. Project concluded; useful hardware-validated pieces.
- `gitstonelabs/creality-cfs-klipper` — GPL-3.0 beta mainline Klipper extra
  with nonblocking serial choreography (init/status/extrude/retrude/cut/flush,
  macros); CH341 confirmed; notes K1/K1C opcode differences and CAN caveats.
- `100000miko-design/K1series-CFS-Klipper` — K1-series setup guide with
  Mainsail/Fluidd/Orca.
- `HimAndRobot/creality-cfs-mainsail-integration` and
  `sandman21vs/creality-cfs-panel` — Mainsail/CFS panels; the latter documents
  Creality WebSocket port 9999 controls for feed/retract/auto-refill/box config.
- `grant0013/K2-OpenKlipper` (`k2_cfs.py`) — different CAN/SocketCAN protocol
  for K2/CFS-C; do not reuse it for the K1 RS485 kit.
- `pellcorp/SimpleAF` — experimental CFS/AFC support in Python Klipper/AFC, not
  usable in zklippy.
- Creality's Hi/Klipper firmware sources and the stock `Creality-K1-CFS-KAMP`
  notes show the required start order (`BOX_START_PRINT` plus
  `BOX_START_PRINT_EXTRUDE_MATERIAL START_PRINT=8` before purge).

## Why K1C-NG cannot just install a Klipper extra

Current K1C-NG (Linux 7.3.10, v1.7.6) gaps:

1. **Kernel USB serial driver is missing.** The provided kernel configuration
   has `CONFIG_USB_SERIAL` disabled, so a CH340/CH341 adapter never appears as
   `/dev/ttyUSB*`. `CONFIG_USB_SERIAL_CH341` (and its dependencies) must be
   added to `meta-creality-k1/recipes-kernel/linux/files/k1c-extra.cfg` and
   the kernel/modules rebuilt. A CAN-based CFS-C would need SocketCAN support
   instead.
2. **zklippy cannot load Python Klipper extras.** The community CFS/T0–T3
   implementations are Python Klipper extras (`creality_cfs.py`, AFC,
   SimpleAF). zklippy is a native Zig host; it does not support
   `gcode_shell_command` or `save_variables`, and its source/build tree is
   private.
3. **No CFS start hook.** K1C-NG's `[gcode_macro T0]` is an empty single-tool
   shim, the stock `START_PRINT`/`gcode_macro.cfg` knows nothing about CFS
   preparation, and the slicer profiles are single-material. A Moonraker or
   Fluidd start bypasses the Creality local service that would normally arm
   the box, feed the selected slot and prepare the cutter/purge.
4. **No CFS UI or management API.** There is no K1C-NG component for slot
   status, RFID/material, remaining weight, load/unload, cutter cleaning,
   auto-refill or error recovery, nor any CFS panel in Mainsail or `k1cng-ui`.
5. **No hardware to test on here.** Our K1C and K1 SE do not have a CFS kit;
   motor choreography must be validated on a CFS-equipped K1C before it is
   released.

## Architecture options

### A. Moonraker-side `k1os-cfs` service plus Klipper macros (recommended first)

A Python service/Moonraker component owns `/dev/ttyUSB0`, implements the RS485
protocol and exposes a CLI, Moonraker endpoints/remote methods and a small
panel/status view. Klipper macros call the service for status and manual
actions; for synchronized operations (load before purge, unload/cut/flush at
print start/tool change) the component can coordinate around `PAUSE`/`RESUME`
or a dedicated macro handshake.

Advantages: uses existing Moonraker Python/serial support, no zklippy changes,
testable slot-by-slot, and can immediately expose safe read-only status
(slots/material/RFID/remaining) from Moonraker/Fluidd. Limitation: Klipper
G-code cannot directly `await` a Moonraker remote method, so print-start and
tool-change ordering needs a careful state machine (pause/takeover/resume) or
a small native hook. It is the lowest-risk path to a useful release.

### B. Native zklippy CFS module (best long-term, blocked on source)

Implementing the protocol/choreography directly in zklippy would give true
synchronous `T0`–`T3`, `START_PRINT`, cutter and purge-bucket integration with
no pause workaround. This requires zklippy source access or a new native
module and is the cleanest end state, but cannot be started from this
repository alone.

### C. Python Kalico host + community CFS extra (not recommended)

The image has a Python Kalico host recipe, but zklippy is the shipped host for
its CPU/memory and phase-correction advantages. Switching to Python Kalico
just to load an AFC/CFS extra would cost performance and split the image.

### D. Bed-slinger/CFS-C CAN path

A CFS-C/K2 CAN unit needs a separate SocketCAN driver and protocol; scope it
separately after identifying the user's hardware.

## Phased implementation plan

### Phase 0 — Hardware/bus identification and read-only protocol probe

- Confirm the exact CFS kit revision, firmware versions, RS485 vs CAN, adapter
  (`lsusb`, `/dev/serial/by-id`), purge-bucket/cutter layout and stock
  `START_PRINT`/CFS macros.
- Add `CONFIG_USB_SERIAL_CH341` (and `CONFIG_USB_SERIAL`) to `k1c-extra.cfg`,
  rebuild kernel/modules, verify `/dev/ttyUSB0`.
- Build a Python probe/CLI that speaks only read-only functions first:
  version/serial (`0x14`/`0xF0`), box/hardware/buffer status (`0x08`/`0x0A`/
  `0x05`), RFID/material (`0x02`) and remaining (`0x03`), with safe timeouts.
- Deliverable: view slot presence, material, RFID and remaining filament in
  Moonraker/CLI without ever moving a CFS motor; capture logs from a real CFS
  unit.

### Phase 1 — Manual CFS management

- `k1os-cfs` daemon/Moonraker component with endpoints/CLI:
  `status`, `slots`, `select`, `load`, `unload`, `retrude`, `flush`, `cut`,
  `clear-error`, plus a Mainsail panel/status widget.
- Add strict temperature guards (`M109`/melt floor before any motor command),
  per-printer cutter/nozzle-wipe calibration, timeouts, error latching and
  explicit confirmation for motor operations.
- Macros `CFS_STATUS`, `CFS_LOAD SLOT=1..4`, `CFS_UNLOAD`, `CFS_CUT`,
  `CFS_FLUSH` and a nozzle-wipe/purge-bucket macro configured per machine.
- Validate every sequence on a bench/real K1C with CFS before enabling by
  default.

### Phase 2 — Print-start and multi-colour integration (fixes the Reddit issue)

- Make Moonraker/Fluidd/Mainsail print starts run CFS preparation before purge:
  either invoke the equivalent of `BOX_START_PRINT` and
  `BOX_START_PRINT_EXTRUDE_MATERIAL START_PRINT=8` through the new service or
  coordinate a pause/takeover during `START_PRINT`; never rely on Creality's
  app or local WebSocket service.
- Replace the empty `T0` shim with real `T0`–`T3` tool-change sequences
  (unload/retrude, cut, load, prime, wipe) and multi-tool Cura/OrcaSlicer/
  PrusaSlicer profiles.
- Add auto-refill, RFID/material mapping, spool edit, remaining-weight
  tracking and optional Spoolman sync.
- Add recovery paths for jams, power loss mid-change, buffer/box errors and
  safety interlocks.

### Phase 3 — Hardware-in-the-loop validation and release

- Bench test all four slots, cutting/retruding, wipe on the purge bucket,
  long multi-colour prints, power cuts and error recovery on a CFS-equipped
  K1C.
- Ship as opt-in (like the chamber and safety features) until validated;
  update docs, profiles and release notes.

## Effort and risk

Phase 0 (kernel CH341 + read-only status) is a focused task measured in hours
to a day once a CFS-equipped printer is available. Phase 1 is a few days of
protocol/UI work plus hardware-in-the-loop validation. Phase 2 (multi-colour
toolchanges and reliable Moonraker/Fluidd print starts) is the substantial
part: days to weeks, with real mechanical risk (cold extrusion, crashes,
cutter damage) and a hard dependency on a CFS-equipped K1C for testing. This
is not a single-evening patch.

## If you are on stock rooted firmware today

Before K1C-NG has native CFS support, the community workaround for starting
from Moonraker/Fluidd is to make the start sequence run the CFS preparation
before purge — patch `START_PRINT`/slicer start G-code with the stock
`BOX_START_PRINT` and `BOX_START_PRINT_EXTRUDE_MATERIAL START_PRINT=8` steps in
the right order, or intercept the local Creality service — and use one of the
community CFS panels/macros for tool changes. Inspect the exact stock macros
and firmware on the printer first; do not copy cutter coordinates or a CAN
protocol from another model.

## Sources consulted

- `tomaspakosta/k1c-cfs-klipper` — K1C protocol and macro reference
- `gitstonelabs/creality-cfs-klipper` — Klipper extra protocol/choreography
- `sandman21vs/creality-cfs-panel` — stock local service/control notes
- `100000miko-design/K1series-CFS-Klipper`, `HimAndRobot/creality-cfs-mainsail-integration` — UI/start integration
- `grant0013/K2-OpenKlipper` — CFS-C CAN distinction
- `CrealityOfficial/Hi_Klipper` and stock `Creality-K1-CFS-KAMP` notes — stock CFS start command order
- Local K1C-NG repository: kernel config, `k1os_kalico.cfg`, `docs/KALICO.md`, `docs/FEATURES.md`
