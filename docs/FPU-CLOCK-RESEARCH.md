# X2000 CPU clock and floating-point errors

Status: 2026-12-26. Research note, not a kernel change. The printer continues
to run at **912 MHz**; nothing in this note changes that.

Question: why does the X2000 compute wrong double-precision results at its
stock 1200 MHz clock, and is there a software-only way to keep the higher clock
safely?

## Short answer

This is not a Linux 7.3 problem and not an FPU context/state bug in the kernel.
The same failure appears on stock Creality 4.4.94, an Ingenic 6.6
`PREEMPT_RT` SDK kernel, upstream 6.18, and 7.3.10. The evidence points to a
marginal **silicon/board timing path in the XBurst2 double-precision FPU at
1200 MHz on a fixed 0.9 V VCORE rail**, made worse by heat and by both SMT
hardware threads running FP work. There is no public Ingenic erratum, no
software fix, and no known way to make 1200 MHz reliable without changing the
electrical/thermal margin (board-level work).

## Evidence

### Earlier K1 reference measurements

See [DIAGNOSTICS.md](DIAGNOSTICS.md#cpu-clock-and-floating-point) and the
November entries in [NOTES.md](NOTES.md). On the reference K1:

- integer tests pass at 1200 MHz; only floating-point results go wrong;
- errors depend strongly on clock: 1200 MHz ~1/1000 rounds, 1008 MHz ~1/875 to
  1/2000 depending on board temperature, 960 MHz ~1/18,000, 936 MHz ~1/70,000,
  912 MHz 0 in 1.7 million rounds (one 24 MHz PLL step below 936);
- errors rise sharply with temperature/after a print and with both CPUs busy;
- a kernel without MSA and a kernel with FP use restricted to one CPU behave
  the same; no oops, trap, or kernel log is produced;
- disabling the second thread or using FP emulation on the other CPU changes
  the rate, which fits the FPU pipeline/timing being stressed rather than a
  kernel context-switch bug.

### Other printers/boards with the same X2000

- **Stock Creality K1C, Linux 4.4.94, 1200 MHz:** the Kalico issue
  [KalicoCrew/kalico#1111](https://github.com/KalicoCrew/kalico/issues/1111)
  reports random mid-print `stepcompress ... Invalid sequence` shutdowns on a
  stock K1C. So stock firmware is not immune and this is not introduced by
  K1C-NG or by the 7.3 kernel.
- **NebulaOS (Ender-3 V3 KE / Nebula Pad, also X2000):** commits
  [`0f3d00fa`](https://github.com/NebulaOS-KE/NebulaOS-kernel/commit/0f3d00fa)
  and
  [`86702d82`](https://github.com/NebulaOS-KE/NebulaOS-kernel/commit/86702d82)
  report independent `fptest` numbers on a warm board, both threads, 10 min
  per clock: 1200 MHz 2,302 wrong in 626,603 rounds (~1/272); 1008 MHz
  174/519,484 (~1/2,986); 960 MHz 10/482,619 (~1/48,262); 912 MHz 0/450,358.
  They estimate 912 is roughly 1/750,000 rather than truly zero and note 1200
  MHz is the top of the X2000 range at the board's fixed 0.9 V, the datasheet
  minimum for VCORE. They briefly used 864 MHz for an extra 24 MHz step of
  margin and then returned to 912 MHz.

### What is architecturally notable

From the Ingenic XBurst2 CPU manual and X2000 datasheet:

- XBurst2 is a dual-issue, superscalar SMT design with two hardware threads,
  32 KiB L1I/D, 512 KiB L2 (configurable up to 1 MiB), and a dual-issue
  single/double FPU plus 128-bit SIMD. The FPU is IEEE-754-2008; binaries here
  use O32, FP64 and NaN-2008.
- The X2000 datasheet rates the part at 1.2 GHz, with recommended VCORE
  min 0.9 V / typical 0.9 V / max 1.0 V and absolute maximum 1.1 V. Ingenic's
  power documentation says the CPU core and main digital logic run in the
  0.9 V domain, and that full dual-Gigabit/VPU/floating-point load can approach
  1 W.
- The stock board does not expose software voltage scaling: stock DTS operating
  points all carry the same 900000 value, and the board's VCORE is fixed. Stock
  firmware also has no CPU hotplug/suspend and idles at 1200 MHz.
- The failure is **stochastic low-bit arithmetic corruption** in double
  operations, not an illegal instruction or exception. A single wrong rounding
  bit early in an iterative calculation is amplified by later steps; that is
  why Klipper eventually sees an impossible step sequence. A pure timing/power
  marginality in the FPU datapath, register bypass, or rounding logic fits all
  observations. Heat and simultaneous SMT threads lower the available margin.
  The exact failing gate/path is not publicly documented.

### Why it is probably not the XBurst1 FPU erratum

XBurst1 (e.g. JZ4780) has a deterministic fused-multiply-add erratum worked
around with `-mno-fused-madd` / `-ffp-contract=off`. That is not the same
picture: XBurst2 in FP64/NaN-2008 mode executes multiply-add unfused, the
The earlier tests fail randomly at speed rather than deterministically, and integer
code is clean. Keeping `-ffp-contract=off` is still sensible, but it is not
expected to make 1200 MHz safe.

### Why it is probably not the kernel or MSA

The same behavior is present across four kernel generations (4.4, 6.6, 6.18,
7.3). The earlier reference tests ran without MSA and with FP restricted to one CPU; the failure
remains (rarer), with no kernel trace. The mainline XBurst2 L2 stale-DMA
workaround (`__fast_iob()` before L2 invalidate, already present in
`arch/mips/mm/sc-xburst2.c`) is about cache coherency after DMA, not arithmetic,
and would not explain last-bit FP differences concentrated at high clock and
temperature.

## Our K1C check (2026-12-26)

On the production K1C running K1C-NG 7.3.10, idle (no motion), no eMMC writes,
we temporarily changed the APLL with a test build of `cpuclk` and ran a
static musl `fptest` compiled with Zig/LLVM (`-mips32r2 -mfp64 -mnan=2008 -O2
-ffp-contract=off`):

- 912 MHz: 5 s single-thread and 5 s two-thread runs, 0 errors (short runs;
  not a qualification).
- 1200 MHz, cold (~42 °C), 5 s two threads: 0 errors in 5,678 rounds.
- 1200 MHz, bed at 60 °C, MCU ~46-47 °C, 30 s two threads: one run had 0
  errors in 34,121 rounds; a second run with the NaN-2008 ELF flag patched to
  `0x70001407` produced **1 wrong result in 34,174 rounds** on CPU 1 at round
  11111. The first expected double changed from `0x3ff9e4a196bee75d` to
  `0x3ff9e4a161fbf1a5`, with several other running results differing in low
  mantissa bits, consistent with one early rounding error amplified by the
  4000-step recurrence.

The observed rate was much lower than the original reference printer (~1/34,000
vs ~1/1,000) and Nebula's (~1/272), but it is nonzero and proves the same
failure mode exists on this K1C. Rates are code-generation and thermal-history
sensitive, so short tests cannot declare 1200 MHz safe. The clock was restored
and verified at 912 MHz (`CPCCR=0x9a094410`, `CPAPCR=0x0250086d`), the bed
heater was turned off, and temporary test files on the printer were removed.

## Options

What can be done? In order of practicality:

1. **Keep 912 MHz (recommended, current).** No software change is needed and
   the installed K1C-NG image already boots at 912 MHz. If extra margin is
   wanted for warm printers, 864 MHz is two 24 MHz steps below 912 but costs a
   little more CPU time; it is a trade-off, not a fix.
2. **Do not permanently raise to 936+ based on short runs.** The earlier tests saw an error
   within a minute at 936; Nebula saw errors at 960; the step response is
   roughly a factor of 4 per 24 MHz. 912 itself is not mathematically proven
   error-free, just the highest clock that has stayed clean in long tests.
3. **Hardware voltage/thermal margin (not software):** the datasheet allows
   VCORE up to 1.0 V typical max, but the K1/K1C board appears fixed at 0.9 V
   with no software regulator. Raising it would require board-level
   modification, schematic verification, and thermal testing; >1.1 V is
   outside absolute maximum ratings and should not be attempted. Better
   cooling helps temperature sensitivity but The earlier tests saw errors even at a ~32 °C
   board, so cooling alone is not proven to make 1200 MHz reliable.
4. **Search for a narrower software workaround** (future work): isolate which
   FPU operation(s) fail (madd/msub vs div/sqrt vs add/mul/rounding), whether
   a different instruction schedule or compiler flag changes the rate, or
   whether L2 clock/divider can be decoupled from the CPU PLL. None of this is
   established today, and rebuilding Python/zklippy around such a workaround
   would be a large project.

## Open questions

- Which exact FPU instruction/path is marginal at 1200 MHz? Not documented by
  Ingenic publicly.
- Is the stock K1C 4.4.94 kernel at 1200 MHz running with a different APLL/L2
  divider or board voltage? We observed stock runs 1200 MHz, but have not
  measured its CPCCR/CPAPCR registers or VCore.
- Would 1.0 V VCORE make 1200 MHz clean across temperature, or only move the
  failure threshold? Unknown without hardware experiments well beyond safe
  printer operation.
- Long-duration error rate at 912 MHz on this specific K1C (months of prints)
  versus the earlier 1.7M-round clean run and Nebula's estimated ~1/750k.

## Sources

- [K1C-NG DIAGNOSTICS: CPU clock and floating point](DIAGNOSTICS.md#cpu-clock-and-floating-point)
- [Kalico issue #1111 (stock K1C)](https://github.com/KalicoCrew/kalico/issues/1111)
- [NebulaOS kernel commit 0f3d00fa](https://github.com/NebulaOS-KE/NebulaOS-kernel/commit/0f3d00fa)
- [NebulaOS kernel commit 86702d82](https://github.com/NebulaOS-KE/NebulaOS-kernel/commit/86702d82)
- [X2000 datasheet (mirror)](https://www.rxelectronics.de/datasheet/6f/x2000.pdf)
- [Lumissil X2000 product brief](https://www.lumissil.com/assets/pdf/core/X2000_Product%20Brief.pdf)
- [Ingenic X2000 power data (Chinese)](http://docs.ingenic.com.cn/platforms/darwin/01LINUX开发平台/01GettingStarted/002功耗数据/001功耗数据)
- [Chinese X2000 overclock evaluation](https://icode.best/i/58044536084241)
- [thingino/starchy AGENTS.md (XBurst2 FPU notes)](https://raw.githubusercontent.com/thingino/starchy/main/AGENTS.md)
- [LKML: XBurst2 stale L2 data after DMA workaround](https://patchew.org/linux/20261111-mips-ingenic-l2-war-v1-1-0d9dec232a7a@gmail.com/)
