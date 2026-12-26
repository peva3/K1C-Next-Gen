SUMMARY = "K1C-NG branding: login banner, prompt, logo and the Mainsail theme"
DESCRIPTION = "What makes the system say K1C-NG: the motd scripts and the prompt \
at an SSH login, the logo, and the Mainsail theme files that k1os-datadir seeds \
into printer_data/config/.theme."
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

SRC_URI = "file://motd-10-k1c-ng file://motd-20-k1c-ng file://k1c-ng-prompt.sh file://k1c-ng-login.sh \
           file://theme/sidebar-logo.svg file://theme/favicon-32x32.png file://theme/favicon-16x16.png"
S = "${WORKDIR}"

inherit allarch

do_install() {
    install -D -m 0755 ${WORKDIR}/motd-10-k1c-ng ${D}${nonarch_libdir}/k1c-ng/motd/10-k1c-ng
    install -D -m 0755 ${WORKDIR}/motd-20-k1c-ng ${D}${nonarch_libdir}/k1c-ng/motd/20-k1c-ng
    install -D -m 0644 ${WORKDIR}/k1c-ng-prompt.sh ${D}${nonarch_libdir}/k1c-ng/prompt.sh
    install -D -m 0644 ${WORKDIR}/k1c-ng-login.sh ${D}${sysconfdir}/profile.d/k1c-ng.sh
    install -d ${D}${datadir}/k1c-ng/theme
    install -m 0644 ${WORKDIR}/theme/sidebar-logo.svg ${WORKDIR}/theme/favicon-32x32.png ${WORKDIR}/theme/favicon-16x16.png ${D}${datadir}/k1c-ng/theme/
}

FILES:${PN} = "${nonarch_libdir}/k1c-ng ${sysconfdir}/profile.d ${datadir}/k1c-ng"
RDEPENDS:${PN} = "k1os-base wpa-supplicant iproute2"
