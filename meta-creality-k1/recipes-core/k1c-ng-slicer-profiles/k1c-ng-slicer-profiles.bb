SUMMARY = "K1C-NG slicer profiles for Cura, OrcaSlicer and PrusaSlicer"
DESCRIPTION = "Ready-to-import printer, process and filament profiles for the Creality K1C/K1C-NG \
(220 x 220 x 250 mm, 0.4 mm nozzle, Klipper via Kalico/zklippy, stock START_PRINT and END_PRINT \
macros). The files are taken from the repository's top-level profiles/ directory and installed \
read-only under /usr/share/k1c-ng/slicer-profiles, from where they can be downloaded or copied \
to a workstation."
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

# The profiles live at the top level of the repository (profiles/), shared with
# the workstation installer tools and checked by profiles/tools/validate_profiles.py.
# The layer is used in place (kas-creality-k1.yml: path: meta-creality-k1), so
# THISDIR is <repo>/meta-creality-k1/recipes-core/k1c-ng-slicer-profiles.
PROFILES_SRC = "${@os.path.normpath(os.path.join(d.getVar('THISDIR'), '..', '..', '..', 'profiles'))}"

S = "${WORKDIR}"

inherit allarch python3native

# Nothing is fetched, unpacked or patched: the sources are the profiles/ tree
# of this repository, installed straight from there.
do_fetch[noexec] = "1"
do_unpack[noexec] = "1"
do_patch[noexec] = "1"
do_configure[noexec] = "1"

# profiles/ is outside FILESPATH, so list it for the task signatures: without
# this a change to a profile would not rebuild the package.
do_compile[file-checksums] += "${PROFILES_SRC}:True"
do_install[file-checksums] += "${PROFILES_SRC}:True"

do_compile() {
    test -f ${PROFILES_SRC}/tools/validate_profiles.py || {
        echo "k1c-ng-slicer-profiles: ${PROFILES_SRC}/tools/validate_profiles.py not found" >&2
        exit 1
    }
    ${PYTHON} ${PROFILES_SRC}/tools/validate_profiles.py --root ${PROFILES_SRC}
}

do_install() {
    install -d ${D}${datadir}/k1c-ng/slicer-profiles
    cp -R --no-preserve=ownership ${PROFILES_SRC}/. ${D}${datadir}/k1c-ng/slicer-profiles/
    find ${D}${datadir}/k1c-ng/slicer-profiles -type d -exec chmod 0755 {} +
    find ${D}${datadir}/k1c-ng/slicer-profiles -type f -exec chmod 0644 {} +
    chmod 0755 ${D}${datadir}/k1c-ng/slicer-profiles/tools/*.py
}

FILES:${PN} += "${datadir}/k1c-ng/slicer-profiles"
