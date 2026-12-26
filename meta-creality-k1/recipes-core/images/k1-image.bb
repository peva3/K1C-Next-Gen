SUMMARY = "K1C-NG: open-source firmware image for the Creality K1/K1C"
LICENSE = "MIT"

inherit core-image extrausers

IMAGE_FEATURES += "read-only-rootfs ssh-server-openssh"

# Root keeps the stock firmware's password (the hash is copied from /etc/shadow of
# the stock rootfs on mmcblk0p7; Creality publishes the password in its rooting guide),
# so one password opens both slots. The root is read-only: passwd cannot change it
# on the printer, only here. The hash goes through a double-quoted shell string in
# extrausers.bbclass, so every $ is escaped or the shell eats $5, $do2Fx5 and $8.
EXTRA_USERS_PARAMS = "usermod -p '\$5\$do2Fx5.o9ndk\$8EchNjZMu2F.uTPtRnsr8QiZOFfS488o7dz9cjsMO66' root;"

IMAGE_INSTALL = " \
    packagegroup-core-boot \
    kernel-modules \
    linux-firmware-bcm43430 k1-wifi-nvram wireless-regdb-static \
    wpa-supplicant iw \
    e2fsprogs-e2fsck \
    mtd-utils \
    python3 python3-pyserial \
    k1os-base k1c-ng-branding \
"

# Printing stack: zklippy, Kalico's host (pellcorp's tree with the K1 load
# cell probe) ported to one Zig binary, with our own firmware for the three
# MCUs (through kalico-common), Moonraker, Mainsail on nginx and k1cng-ui
# on the touch display. Kalico's Python host is not in the image.
IMAGE_INSTALL += "zklippy moonraker mainsail datel-ui nginx"
# Camera: MJPEG and snapshots, H.264 over WebRTC, the Twitch stream; one daemon.
IMAGE_INSTALL += "k1os-camera"
# Flight recorder: what the system did in the minutes before Klipper stopped.
IMAGE_INSTALL += "k1os-trace"
# Timelapse: moonraker-timelapse with the render step on the X2000 Helix codec
# (k1os-helix; k1os-camera's h264-to-mp4 writes the MP4 file).
IMAGE_INSTALL += "moonraker-timelapse k1os-helix"
# Twitch live stream with a status overlay: its service and Mainsail controls
# (k1os-camera encodes and sends it).
IMAGE_INSTALL += "k1os-stream"
# For a look at the running printer over SSH: what each process and thread
# takes of the two CPUs and of the memory.
IMAGE_INSTALL += "htop"
# On-board buzzer: k1os-beep CLI, Moonraker k1os_buzzer component and M300/BEEP macros.
IMAGE_INSTALL += "k1os-buzzer"
# Prometheus metrics (printer, MCUs, system) on port 9101, off until turned
# on from the touch screen or Mainsail.
IMAGE_INSTALL += "k1os-metrics"
# K1C-NG features:
# - power-loss checkpointing and resume from the last saved layer;
# - opt-in chamber/material profiles (disabled by default; K1 SE has no enclosure);
# - vibration/mesh diagnostics (DIAG_STATUS/DIAG_MESH macros, adxl345 resonance
#   analysis, bed mesh checks; k1os-diag CLI + Moonraker component);
# - safety supervisor for chamber/MCU/heater/sensor/link monitoring with
#   buzzer/log/console alerts and conservative critical action (FAN_STATUS/
#   FAN_HEALTH telemetry; no tach RPM path yet);
# - out-of-box slicer profiles for Cura, OrcaSlicer and PrusaSlicer, served
#   read-only at /slicer-profiles/ and packaged at /usr/share/k1c-ng/slicer-profiles.
IMAGE_INSTALL += "k1os-powerloss k1os-chamber k1os-diagnostics k1os-safety k1c-ng-slicer-profiles"

IMAGE_ROOTFS_EXTRA_SPACE = "0"

# The stock bootloader passes init=/linuxrc on the kernel command line.
# (The names in ROOTFS_POSTPROCESS_COMMAND stand without a semicolon: with one
# the command still runs, but its text is no longer part of do_rootfs's
# signature and a change to it would not make the image anew.)
k1os_linuxrc() {
    ln -sf /sbin/init ${IMAGE_ROOTFS}/linuxrc
}
ROOTFS_POSTPROCESS_COMMAND += "k1os_linuxrc"

# /etc/os-release names the day the image was made (BUILD_ID). The os-release
# package cannot carry it: a date among its fields is part of its task's
# signature, and bitbake ends a build with "the metadata is not deterministic"
# when it parsed the recipe on one day and looks at it again on another. So
# the day is written here, when the root file system is put together, and
# DATE is kept out of this task's signature: the image is made anew when
# something in it changes, not when the day does.
k1os_build_id() {
    sed -i '/^BUILD_ID=/d' ${IMAGE_ROOTFS}${nonarch_libdir}/os-release
    echo 'BUILD_ID="${DATE}"' >> ${IMAGE_ROOTFS}${nonarch_libdir}/os-release
}
k1os_build_id[vardepsexclude] = "DATE"
ROOTFS_POSTPROCESS_COMMAND += "k1os_build_id"
