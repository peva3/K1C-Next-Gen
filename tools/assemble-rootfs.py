#!/usr/bin/env python3
"""Assemble a K1C Next Gen / K1C-NG rootfs locally:
K1C-NG 1.6.3 release rootfs + Linux 7.3 kernel/modules (no root/Linux required).
This is the local build workaround until a full Yocto image build is available.

Reads the upstream rootfs squashfs with PySquashfsImage, writes an exact tar
archive (metadata preserved: uid/gid/mode/mtime/symlinks), swaps modules and
/boot kernel, then feeds the tar to squashfs-tools' sqfstar.
"""
import argparse
import io
import os
import subprocess
import sys
import tarfile
import time


def add_bytes(tar, name, data, mode, uid=0, gid=0, mtime=None):
    ti = tarfile.TarInfo(name)
    ti.type = tarfile.REGTYPE
    ti.size = len(data)
    ti.mode = mode & 0o7777
    ti.uid = uid
    ti.gid = gid
    ti.mtime = int(mtime if mtime is not None else time.time())
    tar.addfile(ti, io.BytesIO(data))


def add_dir(tar, name, mode, uid=0, gid=0, mtime=None):
    ti = tarfile.TarInfo(name)
    ti.type = tarfile.DIRTYPE
    ti.size = 0
    ti.mode = mode & 0o7777
    ti.uid = uid
    ti.gid = gid
    ti.mtime = int(mtime if mtime is not None else time.time())
    tar.addfile(ti)


def add_symlink(tar, name, target, mode=0o777, uid=0, gid=0, mtime=None):
    ti = tarfile.TarInfo(name)
    ti.type = tarfile.SYMTYPE
    ti.linkname = target
    ti.size = 0
    ti.mode = mode & 0o7777
    ti.uid = uid
    ti.gid = gid
    ti.mtime = int(mtime if mtime is not None else time.time())
    tar.addfile(ti)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rootfs-in", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--kernel", required=True)
    ap.add_argument("--kernel-version", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--tar-out", default=None)
    ap.add_argument("--sqfstar", default="sqfstar")
    args = ap.parse_args()

    from PySquashfsImage import SquashFsImage

    kver = args.kernel_version
    old_ver = "6.18.66"
    now = int(time.time())
    seen = set()

    tar_path = args.tar_out or (args.output + ".tar")
    if os.path.exists(tar_path):
        os.remove(tar_path)

    img = SquashFsImage.from_file(args.rootfs_in)
    entries = sorted(list(img), key=lambda f: (f.path.count("/"), f.path))
    print(f"source entries: {len(entries)}", flush=True)

    with tarfile.open(tar_path, "w", format=tarfile.GNU_FORMAT) as tar:
        def mark(name):
            assert name not in seen, f"duplicate tar path {name}"
            seen.add(name)

        # Root directory entry: without it sqfstar invents "/" owned by the
        # build host user (197609 on Windows/MSYS) instead of root (0/0).
        root = next(f for f in entries if f.path == "/")
        add_dir(tar, ".", root.mode, root.uid, root.gid, root.time)

        for f in entries:
            p = f.path
            if p == "/":
                continue
            if p.startswith(f"/usr/lib/modules/{old_ver}"):
                continue
            if p == f"/boot/xImage-{old_ver}" or p == "/boot/xImage":
                continue
            name = p.lstrip("/")
            mark(name)
            if f.is_dir:
                add_dir(tar, name, f.mode, f.uid, f.gid, f.time)
            elif f.is_symlink:
                add_symlink(tar, name, f.readlink(), f.mode, f.uid, f.gid, f.time)
            elif f.is_file:
                add_bytes(tar, name, f.read_bytes(), f.mode, f.uid, f.gid, f.time)
            else:
                raise SystemExit(f"unsupported entry type: {p} ({type(f).__name__})")
        print("copied unchanged rootfs tree", flush=True)

        # New kernel modules.
        mod_dir = f"usr/lib/modules/{kver}"
        mark(mod_dir)
        add_dir(tar, mod_dir, 0o755, 0, 0, now)
        with tarfile.open(args.modules, "r:*") as mt:
            for m in mt.getmembers():
                if not m.name.startswith(f"lib/modules/{kver}/"):
                    continue
                # lib/modules/<release>/... lives at usr/lib/modules/<release>/... in
                # the rootfs (/lib is a symlink to usr/lib).
                name = "usr/" + m.name
                if name == mod_dir:
                    continue
                if name.endswith("/build") or name.endswith("/source"):
                    print("skipping modules symlink", m.name, flush=True)
                    continue
                mark(name)
                if m.isdir():
                    add_dir(tar, name, m.mode, 0, 0, m.mtime or now)
                elif m.isfile():
                    data = mt.extractfile(m).read()
                    add_bytes(tar, name, data, m.mode, 0, 0, m.mtime or now)
                elif m.issym():
                    add_symlink(tar, name, m.linkname, m.mode, 0, 0, m.mtime or now)
                else:
                    raise SystemExit(f"unsupported module member {m.name} type {m.type}")
        print("added modules", flush=True)

        # Kernel image + /boot symlink.
        with open(args.kernel, "rb") as kf:
            kdata = kf.read()
        kname = f"boot/xImage-{kver}"
        mark(kname)
        add_bytes(tar, kname, kdata, 0o644, 0, 0, now)
        mark("boot/xImage")
        add_symlink(tar, "boot/xImage", f"xImage-{kver}", 0o777, 0, 0, now)
        print("added kernel and symlink", flush=True)

    print(f"tar written: {tar_path} ({os.path.getsize(tar_path)} bytes)", flush=True)

    if os.path.exists(args.output):
        os.remove(args.output)
    env = os.environ.copy()
    # sqfstar fabricates the root directory (tar has no entry for it) and
    # defaults it to the build user; set it explicitly to the source root's
    # 0:0 0755 and timestamp.
    root = next(f for f in entries if f.path == "/")
    cmd = [args.sqfstar, "-numeric-owner", "-exports", "-no-xattrs",
           "-root-uid", str(root.uid), "-root-gid", str(root.gid),
           "-root-mode", oct(root.mode & 0o7777)[2:], "-root-time", str(int(root.time)),
           "-comp", "xz", "-b", "128K", args.output]
    print("running:", " ".join(cmd), flush=True)
    with open(tar_path, "rb") as stdin:
        rc = subprocess.call(cmd, stdin=stdin, env=env)
    if rc != 0:
        raise SystemExit(f"sqfstar failed: {rc}")
    print("output:", args.output, os.path.getsize(args.output), "bytes", flush=True)


if __name__ == "__main__":
    main()
