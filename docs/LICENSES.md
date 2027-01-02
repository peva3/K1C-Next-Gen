# Licensing

K1C-NG's own code, recipes, scripts, documentation and artwork are under the MIT license ([LICENSE](../LICENSE)). The image contains third-party software under its own licenses; every recipe in `meta-creality-k1` names its license and the exact source commit or URL used to build it.

| Component | License | Source / availability |
|---|---|---|
| Linux 7.4.0 beta with K1/K1C/K1 SE support (built-in panel driver and DT) | GPL-2.0 | Beta kernel source is the clean merge of `datel-os/datel-linux` main (7.3.11 + K1 support) and upstream Linux v7.4, published on `peva3/datel-linux` branch `feat/linux-7.4` at commit `95538ea176a8a68d3da8393433638deba92ad6ab` (upstream pull request #48), pinned by `meta-creality-k1/recipes-kernel/linux/linux-x2000_7.4.bb`. The stable `linux-x2000_7.3.bb` recipe keeps the `datel-os/datel-linux` 7.3.11 pin (`2e1c37fb4c78e48bca26937a3c99505066d2051b`). X2000 support is derived from the public NebulaOS kernel work where mainline lacks it, as noted at the top of individual files. |
| Kalico (example configs/docs) and open MCU firmware | GPL-3.0 | Kalico `pellcorp/kalico` (commit in `meta-creality-k1/recipes-printer/kalico/kalico_git.bb`); MCU firmware source commit in `meta-creality-k1/recipes-printer/k1-mcu-firmware/k1-mcu-firmware_git.bb` |
| zklippy, Kalico's host ported to Zig | GPL-3.0 | Source archive attached to each K1C-NG release from v1.7.5 onward: `k1c-ng-vX.Y.Z-zklippy-src.tar.gz` (corresponds to the zklippy binary in the rootfs; the binary is unchanged from the base 1.6.3 image while the host source commit stays listed in `meta-creality-k1/recipes-printer/zklippy/zklippy_git.bb`). Earlier releases reference the base release's source archive. |
| Moonraker, Mainsail, moonraker-timelapse | GPL-3.0 | Upstream projects; source commits are recorded in their recipes under `meta-creality-k1/recipes-printer/` |
| k1cng-ui (K1C-NG touch screen; LVGL 9.3, Montserrat, Material Symbols inside) | GPL-3.0 (LVGL MIT, Montserrat OFL-1.1, Material Symbols Apache-2.0) | Source archive attached to each K1C-NG release from v1.7.5 onward: `k1c-ng-vX.Y.Z-k1cng-ui-src.tar.gz` (K1C-NG's renamed/rebranded build of the touch UI binary; exact source commit in `meta-creality-k1/recipes-printer/datel-ui/datel-ui_git.bb`). Earlier releases reference the base release's source archive. |
| Mbed TLS 3.6.2 (DTLS handshake for WebRTC inside `k1os-camera`) | Apache-2.0 | Upstream Mbed TLS project |
| Zig 0.17.1 (build tool only) | MIT | ziglang.org |
| Spleen bitmap font | BSD-2-Clause | fcambus/spleen |
| `tools/usbboot/usbboot.py` mask-ROM recovery helper | GPL-2.0-or-later | Python port of [ballaswag/ingenic-usbboot](https://github.com/ballaswag/ingenic-usbboot) commit `c65eaa3` (Aidan MacDonald, Amaury Pouly); K1C-NG changes remain GPL-2.0-or-later |
| Wi-Fi firmware `brcmfmac43430-sdio.bin` | linux-firmware license (binary) | linux-firmware |
| AP6212A NVRAM | vendor calibration data, no stated license | Ingenic SDK / stock firmware |
| Yocto poky, meta-openembedded | MIT and per-package licenses | Upstream Yocto Project |

The image and every release are built with the open-source components above. No release contains the stock bootloader (SPL, U-Boot), the RTOS `zero.bin` of the third core, or the contents of partition `mmcblk0p9`. No code is taken from the unlicensed pellcorp/creality repository.

If you redistribute a K1C-NG image or rootfs, keep this file and the corresponding source archives with it and preserve the upstream copyright/license notices in the recipes and source trees.
