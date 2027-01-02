#!/usr/bin/env python3
"""Overlay new K1C-NG feature files into a rootfs squashfs.

The local rootfs workflow is:
  assemble-rootfs.py  -> K1C-NG release rootfs + Linux 7.3 kernel/modules
  rebrand-rootfs.py   -> K1C-NG branding
  rootfs-overlay.py   -> feature recipes/files from this repository

This tool reads an existing K1C-NG rootfs with PySquashfsImage, adds or
replaces the paths listed in a manifest (files, directory trees, symlinks),
and writes a new xz squashfs with sqfstar, preserving existing metadata.
It does not need root or Linux and never touches the printer.

Manifest format (one entry per line, '#' comments, '|' separated):
  file|<repo path>|<rootfs path>|<mode octal>
  tree|<repo dir>|<rootfs dir>|auto        (auto mode: 0755 for .py/.sh, else 0644)
  dir|-|<rootfs dir>|<mode octal>
  symlink|-|<rootfs path>|<target>
  patch|<repo patch path>|<rootfs path>|<mode octal>   (apply -p1 to existing file)
Paths in the manifest are relative to the repository or absolute in the rootfs.
"""
import argparse
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


SKIP_NAMES = {"__pycache__", ".git", ".DS_Store"}


def read_repo_file(path: Path) -> bytes:
    """Read a repository file with Unix line endings.

    A Windows checkout may give text files CRLF; a CR in a script's #! line
    breaks direct execution (env looks for "python3\\r") and CRLF configs are
    avoidable noise in the image. Binary files are left untouched.
    """
    data = path.read_bytes()
    if b"\0" not in data[:4096]:
        data = data.replace(b"\r\n", b"\n")
    return data


def parse_mode(text: str, path: Path, auto: bool) -> int:
    if auto:
        return 0o755 if path.suffix in (".py", ".sh") else 0o644
    return int(text, 8)


def load_manifest(manifest: Path, repo: Path):
    entries = {}  # rootfs path -> dict(kind, data/target, mode, source)
    ordered = []
    for lineno, raw in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 4:
            raise SystemExit(f"{manifest}:{lineno}: expected 4 '|' fields: {raw!r}")
        kind, src, dest, extra = parts
        if not dest.startswith("/"):
            raise SystemExit(f"{manifest}:{lineno}: destination must be absolute")
        dest = os.path.normpath(dest).replace("\\", "/")
        if dest == "/" or dest.startswith("/../") or "/../" in dest:
            raise SystemExit(f"{manifest}:{lineno}: unsafe destination {dest!r}")

        def put(path: str, kind2: str, data=None, target=None, mode=0o644, source=None):
            path = os.path.normpath(path).replace("\\", "/")
            if not path.startswith("/"):
                path = "/" + path
            if path == "/" or "/../" in path:
                raise SystemExit(f"{manifest}:{lineno}: unsafe path {path!r}")
            if path in entries:
                raise SystemExit(f"{manifest}:{lineno}: duplicate destination {path}")
            entries[path] = {"kind": kind2, "data": data, "target": target,
                             "mode": mode, "source": source}
            ordered.append(path)

        if kind == "file":
            p = repo / src
            if not p.is_file():
                raise SystemExit(f"{manifest}:{lineno}: missing source file {src}")
            put(dest, "file", data=read_repo_file(p),
                mode=parse_mode(extra, p, extra == "auto"), source=src)
        elif kind == "tree":
            root = repo / src
            if not root.is_dir():
                raise SystemExit(f"{manifest}:{lineno}: missing source dir {src}")
            auto = extra == "auto"
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_NAMES)
                for d in dirnames:
                    rel = Path(dirpath, d).relative_to(root).as_posix()
                    put(f"{dest}/{rel}", "dir", mode=0o755)
                for name in sorted(filenames):
                    if name.endswith((".pyc", ".pyo")):
                        continue
                    p = Path(dirpath, name)
                    rel = p.relative_to(root).as_posix()
                    put(f"{dest}/{rel}", "file", data=read_repo_file(p),
                        mode=parse_mode(extra, p, auto),
                        source=p.relative_to(repo).as_posix())
            put(dest, "dir", mode=0o755)
        elif kind == "dir":
            put(dest, "dir", mode=int(extra, 8))
        elif kind == "symlink":
            put(dest, "symlink", target=extra, mode=0o777)
        elif kind == "patch":
            p = repo / src
            if not p.is_file():
                raise SystemExit(f"{manifest}:{lineno}: missing patch file {src}")
            put(dest, "patch", data=p.read_bytes(),
                mode=int(extra, 8) if extra not in ("-", "auto") else 0o644,
                source=src)
        else:
            raise SystemExit(f"{manifest}:{lineno}: unknown type {kind!r}")
    return entries, ordered


def apply_patch(old_data: bytes, patch_data: bytes, dest_path: str,
                patch_cmd: str) -> bytes:
    """Apply a -p1 unified diff to one rootfs file using GNU patch."""
    with tempfile.TemporaryDirectory(prefix="k1c-overlay-patch-") as td:
        target = Path(td) / dest_path.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(old_data)
        proc = subprocess.run(
            [patch_cmd, "-p1", "--batch", "--forward", "--no-backup-if-mismatch",
             "-d", td],
            input=patch_data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode != 0:
            raise SystemExit(
                f"patch {dest_path} failed ({proc.returncode}):\n"
                f"{proc.stdout.decode(errors='replace')}")
        return target.read_bytes()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rootfs-in", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--tar-out", required=True)
    ap.add_argument("--sqfstar", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--patch-cmd", default=shutil.which("patch") or "patch",
                    help="GNU patch executable (default: patch on PATH)")
    args = ap.parse_args()

    from PySquashfsImage import SquashFsImage

    repo = Path(args.repo)
    manifest = Path(args.manifest)
    overrides, _ = load_manifest(manifest, repo)
    print(f"manifest entries: {len(overrides)}", flush=True)

    img = SquashFsImage.from_file(args.rootfs_in)
    entries = sorted(list(img), key=lambda f: (f.path.count("/"), f.path))
    root = next(f for f in entries if f.path == "/")
    now = int(root.time)
    by_path = {f.path: f for f in entries}

    # Add missing parent directories for new entries.
    all_paths = set(by_path) | set(overrides)
    for p in list(all_paths):
        if p == "/":
            continue
        parent = os.path.dirname(p) or "/"
        while parent not in all_paths:
            if parent != "/" and not parent.startswith("/"):
                raise SystemExit(f"bad parent path {parent}")
            overrides.setdefault(parent, {"kind": "dir", "data": None, "target": None,
                                          "mode": 0o755, "source": None})
            all_paths.add(parent)
            if parent == "/":
                break
            parent = os.path.dirname(parent) or "/"

    # Build sorted combined list: existing entries plus new entries.
    existing = {f.path: f for f in entries}
    paths = sorted(set(existing) | set(overrides),
                   key=lambda p: (p.count("/"), p))
    # Remove entries that are replaced by a non-directory, and existing children
    # below a newly added non-directory (should not happen, but fail clearly).
    for p, n in overrides.items():
        if n["kind"] != "dir" and p in existing and existing[p].is_dir:
            if any(q.startswith(p + "/") for q in paths):
                raise SystemExit(f"cannot replace directory {p} with a {n['kind']}:"
                                 " children exist in rootfs")

    if os.path.exists(args.tar_out):
        os.remove(args.tar_out)

    def add_bytes(tar, name, data, mode, uid, gid, mtime, typ=tarfile.REGTYPE, linkname=""):
        ti = tarfile.TarInfo(name)
        ti.type = typ
        ti.size = len(data) if typ == tarfile.REGTYPE else 0
        ti.mode = mode & 0o7777
        ti.uid = uid
        ti.gid = gid
        ti.mtime = int(mtime)
        ti.linkname = linkname
        tar.addfile(ti, io.BytesIO(data) if typ == tarfile.REGTYPE else None)

    counts = {"existing": 0, "file": 0, "dir": 0, "symlink": 0, "replaced": 0,
              "patched": 0}
    with tarfile.open(args.tar_out, "w", format=tarfile.GNU_FORMAT) as tar:
        ti = tarfile.TarInfo(".")
        ti.type = tarfile.DIRTYPE
        ti.mode = root.mode & 0o7777
        ti.uid = root.uid
        ti.gid = root.gid
        ti.mtime = int(root.time)
        tar.addfile(ti)

        for p in paths:
            if p == "/":
                continue
            name = p.lstrip("/")
            ov = overrides.get(p)
            old = existing.get(p)
            if ov is not None:
                if ov["kind"] == "file":
                    if old is not None and old.is_dir:
                        raise SystemExit(f"cannot replace directory {p} with a file")
                    if old is not None:
                        counts["replaced"] += 1
                    add_bytes(tar, name, ov["data"], ov["mode"], 0, 0, now)
                    counts["file"] += 1
                elif ov["kind"] == "dir":
                    if old is not None and old.is_dir:
                        add_bytes(tar, name, b"", old.mode, old.uid, old.gid, old.time,
                                  tarfile.DIRTYPE)
                    elif old is not None:
                        raise SystemExit(f"cannot replace non-directory {p} with a directory")
                    else:
                        add_bytes(tar, name, b"", ov["mode"], 0, 0, now, tarfile.DIRTYPE)
                    counts["dir"] += 1
                elif ov["kind"] == "symlink":
                    if old is not None and old.is_dir:
                        raise SystemExit(f"cannot replace directory {p} with a symlink")
                    add_bytes(tar, name, b"", 0o777, 0, 0, now, tarfile.SYMTYPE,
                              ov["target"])
                    counts["symlink"] += 1
                elif ov["kind"] == "patch":
                    if old is None or not old.is_file:
                        raise SystemExit(f"patch target {p} is not an existing file")
                    new_data = apply_patch(old.read_bytes(), ov["data"], p,
                                           args.patch_cmd)
                    add_bytes(tar, name, new_data, old.mode, old.uid, old.gid,
                              old.time)
                    counts["patched"] += 1
                else:
                    raise AssertionError(ov["kind"])
                continue
            if old is None:
                raise AssertionError(f"missing entry {p}")
            if old.is_dir:
                add_bytes(tar, name, b"", old.mode, old.uid, old.gid, old.time,
                          tarfile.DIRTYPE)
            elif old.is_symlink:
                add_bytes(tar, name, b"", old.mode, old.uid, old.gid, old.time,
                          tarfile.SYMTYPE, old.readlink())
            elif old.is_file:
                add_bytes(tar, name, old.read_bytes(), old.mode, old.uid, old.gid, old.time)
            else:
                raise SystemExit(f"unsupported rootfs entry {p} {type(old).__name__}")
            counts["existing"] += 1

    print("counts:", counts, flush=True)
    print("tar written:", args.tar_out, os.path.getsize(args.tar_out), flush=True)

    if os.path.exists(args.output):
        os.remove(args.output)
    cmd = [args.sqfstar, "-numeric-owner", "-exports", "-no-xattrs",
           "-root-uid", str(root.uid), "-root-gid", str(root.gid),
           "-root-mode", oct(root.mode & 0o7777)[2:], "-root-time", str(int(root.time)),
           "-comp", "xz", "-b", "128K", args.output]
    print("running:", " ".join(cmd), flush=True)
    with open(args.tar_out, "rb") as stdin:
        rc = subprocess.call(cmd, stdin=stdin)
    if rc != 0:
        raise SystemExit(f"sqfstar failed {rc}")
    print("output:", args.output, os.path.getsize(args.output), "bytes", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
