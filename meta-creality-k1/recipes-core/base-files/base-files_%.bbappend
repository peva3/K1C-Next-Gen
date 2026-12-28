# Point /etc/resolv.conf at systemd-resolved's stub resolver.  The default
# resolv.conf symlink uses the upstream file, which lists the Ethernet and
# Wi-Fi DHCP servers separately (duplicate entries) and triggers
# "Too many DNS servers configured" on the printer.  The stub merges and
# caches them.  The local rootfs workflow makes the same symlink change in
# tools/rootfs-features.manifest.
do_install:append() {
    ln -sfn ../run/systemd/resolve/stub-resolv.conf ${D}${sysconfdir}/resolv.conf
}
