#!/usr/bin/env python3
"""Rebrand a base K1C-NG 1.6.3 rootfs squashfs to the current K1C-NG identity.

Reads the rootfs with PySquashfsImage, preserves owner/mode/mtime/symlinks,
renames branding paths, rewrites visible strings (including same-length in-place
binary string patches for k1cng-ui, k1os-camera and k1os-metrics), and writes a
new squashfs with sqfstar. Used for the live upgrade from the 1.6.3 base rootfs.

Requires the fork checkout via --repo so the installed text files match the recipes.
"""
import argparse, io, os, subprocess, sys, tarfile, time, re
from pathlib import Path

REPO = None  # set from --repo


def read_distro_version():
    """Version/codename from the project distro config, so the local image
    matches the tag a release is built from."""
    conf = (REPO / "meta-creality-k1/conf/distro/k1os.conf").read_text(encoding="utf-8")
    ver = re.search(r'^DISTRO_VERSION\s*=\s*"([^"]+)"', conf, re.M)
    code = re.search(r'^DISTRO_CODENAME\s*=\s*"([^"]+)"', conf, re.M)
    assert ver and code, "DISTRO_VERSION / DISTRO_CODENAME missing in k1os.conf"
    return ver.group(1), code.group(1)


EXACT_RENAME = {
    "/etc/profile.d/datel.sh": "/etc/profile.d/k1c-ng.sh",
    "/usr/lib/datel/motd/10-datel": "/usr/lib/k1c-ng/motd/10-k1c-ng",
    "/usr/lib/datel/motd/20-datel": "/usr/lib/k1c-ng/motd/20-k1c-ng",
    "/usr/bin/datel-ui": "/usr/bin/k1cng-ui",
    "/usr/lib/systemd/system/datel-ui.service": "/usr/lib/systemd/system/k1cng-ui.service",
    "/usr/lib/systemd/system-preset/98-datel-ui.preset": "/usr/lib/systemd/system-preset/98-k1cng-ui.preset",
    "/etc/systemd/system/multi-user.target.wants/datel-ui.service": "/etc/systemd/system/multi-user.target.wants/k1cng-ui.service",
    "/usr/libexec/datel-ui/datel-ui-vt": "/usr/libexec/k1cng-ui/k1cng-ui-vt",
}
PREFIX_RENAME = [
    ("/usr/lib/datel", "/usr/lib/k1c-ng"),
    ("/usr/share/datel", "/usr/share/k1c-ng"),
    ("/usr/libexec/datel-ui", "/usr/libexec/k1cng-ui"),
]
EXCLUDE_PREFIX = (
    "/usr/share/mainsail/assets/",
    "/usr/lib/python3.12/",
    "/usr/lib/udev/",
    "/usr/lib/modules/",
)

def map_path(p: str) -> str:
    if p in EXACT_RENAME:
        return EXACT_RENAME[p]
    for a, b in PREFIX_RENAME:
        if p == a or p.startswith(a + "/"):
            return b + p[len(a):]
    return p

def map_link(target: str) -> str:
    t = target
    for a, b in PREFIX_RENAME:
        if t == a or t.startswith(a + "/"):
            t = b + t[len(a):]
    t = t.replace("datel-ui.service", "k1cng-ui.service")
    t = t.replace("datel-ui-vt", "k1cng-ui-vt")
    t = t.replace("/usr/bin/datel-ui", "/usr/bin/k1cng-ui")
    return t

def patch_ui(b: bytes) -> bytes:
    assert len(b) == 2966964
    assert b.count(b"Datel OS") == 5, b.count(b"Datel OS")
    assert b.count(b"datel-ui") >= 8
    # NUL-terminated standalone messages: keep the spacing natural, pad at the end.
    b = b.replace(b"Datel OS version and updates", b"K1C-NG version and updates  ")
    b = b.replace(b"Welcome to Datel OS", b"Welcome to K1C-NG  ")
    old = b"This system cannot update itself from the screen: install Datel OS 1.2.0 or later once from a computer."
    new = b"This system cannot update itself from the screen: install K1C-NG v1.2.0 or later once from a computer."
    new = new.ljust(len(old), b" ")
    assert len(old) == len(new)
    b = b.replace(old, new)
    # Merged format-string fragments: same byte length in place.
    b = b.replace(b"Datel OS", b"K1C-NG  ")
    b = b.replace(b"datel-ui", b"k1cng-ui")
    b = b.replace(b"datel_ui", b"k1cng_ui")
    left = re.findall(rb"datel", b, re.I)
    assert not left, f"datel left in ui: {left[:5]}"
    return b

def patch_camera(b: bytes) -> bytes:
    assert b.count(b"Datel OS") == 1
    b = b.replace(b"Datel OS", b"K1C-NG  ")
    assert not re.search(rb"datel", b, re.I)
    return b

def patch_metrics(b: bytes) -> bytes:
    n = b.count(b"datel_")
    assert n > 30, n
    b = b.replace(b"datel_", b"k1cng_")
    old = b"Datel OS version (/etc/os-release)"
    new = b"K1C-NG version (/etc/os-release)  "
    assert len(old) == len(new) and old in b
    b = b.replace(old, new)
    assert not re.search(rb"datel", b, re.I)
    return b

def norm_repo_bytes(rel: str) -> bytes:
    return (REPO / rel).read_bytes().replace(b"\r\n", b"\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rootfs-in", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--tar-out", required=True)
    ap.add_argument("--sqfstar", required=True)
    ap.add_argument("--repo", required=True, help="path to the K1C Next Gen repository checkout")
    args = ap.parse_args()
    global REPO
    REPO = Path(args.repo)
    distro_version, distro_codename = read_distro_version()
    build_id = time.strftime("%Y%m%d", time.gmtime())
    print("distro version:", distro_version, distro_codename, "build", build_id, flush=True)
    from PySquashfsImage import SquashFsImage

    overrides = {
        "/etc/profile.d/k1c-ng.sh": norm_repo_bytes("meta-creality-k1/recipes-core/k1c-ng-branding/files/k1c-ng-login.sh"),
        "/usr/lib/k1c-ng/prompt.sh": norm_repo_bytes("meta-creality-k1/recipes-core/k1c-ng-branding/files/k1c-ng-prompt.sh"),
        "/usr/lib/k1c-ng/motd/10-k1c-ng": norm_repo_bytes("meta-creality-k1/recipes-core/k1c-ng-branding/files/motd-10-k1c-ng"),
        "/usr/lib/k1c-ng/motd/20-k1c-ng": norm_repo_bytes("meta-creality-k1/recipes-core/k1c-ng-branding/files/motd-20-k1c-ng"),
        "/usr/share/k1c-ng/theme/sidebar-logo.svg": norm_repo_bytes("meta-creality-k1/recipes-core/k1c-ng-branding/files/theme/sidebar-logo.svg"),
        "/usr/share/k1c-ng/theme/favicon-16x16.png": (REPO / "meta-creality-k1/recipes-core/k1c-ng-branding/files/theme/favicon-16x16.png").read_bytes(),
        "/usr/share/k1c-ng/theme/favicon-32x32.png": (REPO / "meta-creality-k1/recipes-core/k1c-ng-branding/files/theme/favicon-32x32.png").read_bytes(),
        "/usr/libexec/k1os/datadir-setup": norm_repo_bytes("meta-creality-k1/recipes-core/k1os-base/files/k1os-datadir-setup"),
        "/usr/libexec/k1os/seed-webcam": norm_repo_bytes("meta-creality-k1/recipes-core/k1os-base/files/k1os-seed-webcam"),
        "/usr/share/moonraker/moonraker/components/k1os_slot.py": norm_repo_bytes("meta-creality-k1/recipes-core/k1os-base/files/k1os_slot.py"),
        "/usr/share/moonraker/moonraker/components/k1os_update.py": norm_repo_bytes("meta-creality-k1/recipes-core/k1os-base/files/k1os_update.py"),
        "/usr/share/moonraker/moonraker/components/k1os_metrics.py": norm_repo_bytes("meta-creality-k1/recipes-printer/k1os-metrics/files/k1os_metrics.py"),
        "/usr/share/k1os/metrics.cfg": norm_repo_bytes("meta-creality-k1/recipes-printer/k1os-metrics/files/k1os_metrics.cfg"),
        "/usr/share/k1os/slot.cfg": norm_repo_bytes("meta-creality-k1/recipes-core/k1os-base/files/k1os_slot.cfg"),
        "/usr/lib/systemd/system/k1os-seed-webcam.service": norm_repo_bytes("meta-creality-k1/recipes-core/k1os-base/files/k1os-seed-webcam.service"),
        "/usr/lib/systemd/system/k1cng-ui.service": norm_repo_bytes("meta-creality-k1/recipes-printer/datel-ui/files/k1cng-ui.service"),
        "/usr/libexec/k1cng-ui/k1cng-ui-vt": norm_repo_bytes("meta-creality-k1/recipes-printer/datel-ui/files/k1cng-ui-vt"),
        "/usr/lib/systemd/system-preset/98-k1cng-ui.preset": b"enable k1cng-ui.service\n",
    }

    img = SquashFsImage.from_file(args.rootfs_in)
    entries = sorted(list(img), key=lambda f: (f.path.count("/"), f.path))
    print("source entries:", len(entries), flush=True)
    root = next(f for f in entries if f.path == "/")

    # Check for collisions after renames.
    oldpaths = {f.path for f in entries}
    newpaths = [map_path(f.path) for f in entries]
    assert len(set(newpaths)) == len(newpaths), "path collision after rename"
    for p in newpaths:
        if p not in oldpaths:
            # every new path must be the rename of an old path: fine
            pass

    if os.path.exists(args.tar_out): os.remove(args.tar_out)
    now = int(time.time())
    seen = set()
    counts = {"text": 0, "bin": 0, "override": 0, "renamed": 0, "links": 0}
    def add_bytes(tar, name, data, mode, uid, gid, mtime, typ=tarfile.REGTYPE, linkname=""):
        ti = tarfile.TarInfo(name)
        ti.type = typ; ti.size = len(data) if typ == tarfile.REGTYPE else 0
        ti.mode = mode & 0o7777; ti.uid = uid; ti.gid = gid; ti.mtime = int(mtime)
        ti.linkname = linkname
        tar.addfile(ti, io.BytesIO(data) if typ == tarfile.REGTYPE else None)

    with tarfile.open(args.tar_out, "w", format=tarfile.GNU_FORMAT) as tar:
        # root directory metadata
        ti = tarfile.TarInfo("."); ti.type = tarfile.DIRTYPE; ti.mode = root.mode & 0o7777
        ti.uid = root.uid; ti.gid = root.gid; ti.mtime = int(root.time)
        tar.addfile(ti)

        for f in entries:
            if f.path == "/": continue
            old = f.path
            new = map_path(old)
            name = new.lstrip("/")
            assert name not in seen, f"duplicate tar path {name}"
            seen.add(name)
            if new != old: counts["renamed"] += 1
            if f.is_dir:
                add_bytes(tar, name, b"", f.mode, f.uid, f.gid, f.time, tarfile.DIRTYPE)
            elif f.is_symlink:
                tgt = map_link(f.readlink())
                if tgt != f.readlink(): counts["links"] += 1
                add_bytes(tar, name, b"", f.mode, f.uid, f.gid, f.time, tarfile.SYMTYPE, tgt)
            elif f.is_file:
                data = f.read_bytes()
                if new in overrides:
                    data = overrides[new]
                    counts["override"] += 1
                elif new == "/usr/bin/k1cng-ui":
                    data = patch_ui(data); counts["bin"] += 1
                elif new == "/usr/bin/k1os-camera":
                    data = patch_camera(data); counts["bin"] += 1
                elif new == "/usr/bin/k1os-metrics":
                    data = patch_metrics(data); counts["bin"] += 1
                elif new == "/etc/hostname":
                    data = b"K1C-NG\n"
                elif new == "/etc/hosts":
                    data2 = re.sub(rb"(?m)^127\.0\.1\.1\s+datel$", b"127.0.1.1 K1C-NG", data)
                    assert data2 != data
                    data = data2
                elif new == "/usr/lib/os-release":
                    data = data.replace(b"Datel OS", b"K1C-NG")
                    data = data.replace(b"https://github.com/datel-os/datel-os", b"https://github.com/peva3/K1C-Next-Gen")
                    v = distro_version.encode()
                    c = distro_codename.encode()
                    data = re.sub(rb'(?m)^VERSION=".*"$', b'VERSION="%s (%s)"' % (v, c), data)
                    data = re.sub(rb'(?m)^VERSION_ID=.*$', b'VERSION_ID=' + v, data)
                    data = re.sub(rb'(?m)^VERSION_CODENAME=".*"$', b'VERSION_CODENAME="%s"' % c, data)
                    data = re.sub(rb'(?m)^PRETTY_NAME=".*"$', b'PRETTY_NAME="K1C-NG %s (%s)"' % (v, c), data)
                    data = re.sub(rb'(?m)^CPE_NAME=".*"$', b'CPE_NAME="cpe:/o:openembedded:k1os:%s"' % v, data)
                    data = re.sub(rb'(?m)^BUILD_ID=.*$', b'BUILD_ID="%s"' % build_id.encode(), data)
                elif new in ("/etc/issue", "/etc/issue.net"):
                    data = data.replace(b"Datel OS", b"K1C-NG")
                    data = re.sub(rb"K1C-NG [0-9]+\.[0-9]+\.[0-9]+",
                                  b"K1C-NG " + distro_version.encode(), data)
                else:
                    eligible = not new.startswith(EXCLUDE_PREFIX) and b"\0" not in data[:4096] and b"datel" in data.lower()
                    if eligible:
                        data = data.replace(b"Datel OS", b"K1C-NG")
                        data = data.replace(b"Datel", b"K1C-NG")
                        counts["text"] += 1
                add_bytes(tar, name, data, f.mode, f.uid, f.gid, f.time)
            else:
                raise SystemExit(f"unsupported entry {old} {type(f).__name__}")
    print("counts:", counts, flush=True)
    print("tar written:", args.tar_out, os.path.getsize(args.tar_out), flush=True)

    if os.path.exists(args.output): os.remove(args.output)
    cmd = [args.sqfstar, "-numeric-owner", "-exports", "-no-xattrs",
           "-root-uid", str(root.uid), "-root-gid", str(root.gid),
           "-root-mode", oct(root.mode & 0o7777)[2:], "-root-time", str(int(root.time)),
           "-comp", "xz", "-b", "128K", args.output]
    print("running:", " ".join(cmd), flush=True)
    with open(args.tar_out, "rb") as stdin:
        rc = subprocess.call(cmd, stdin=stdin)
    if rc != 0: raise SystemExit(f"sqfstar failed {rc}")
    print("output:", args.output, os.path.getsize(args.output), "bytes", flush=True)

if __name__ == "__main__":
    main()
