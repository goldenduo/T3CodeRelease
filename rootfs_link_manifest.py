#!/usr/bin/env python3
"""Manage layer link manifests with guest-root (chroot) symlink semantics.

The distributable .7z layers store absolute symlinks as a manifest because
7-Zip refuses to restore them as dangerous.  Re-creating those symlinks must
resolve paths *inside* the extracted guest root (treating root as "/"),
never against the build host filesystem.  os.path.realpath would follow
guest-absolute targets like /etc/alternatives/awk into the host's /etc,
so we walk components ourselves.

Subcommands:
  clear ROOT MANIFEST   remove every path listed in MANIFEST from ROOT
  apply ROOT MANIFEST   recreate every symlink listed in MANIFEST in ROOT
  resolve ROOT G_PATH   print the guest-resolved path for G_PATH
  relpath ROOT FROM TO  print guest-relative path TO computed from FROM
"""

import os
import shutil
import sys


def _norm(components):
    out = []
    for c in components:
        if c in ("", "."):
            continue
        if c == "..":
            if out:
                out.pop()
        else:
            out.append(c)
    return out


def guest_realpath(root, gpath):
    """Resolve G_PATH inside ROOT following symlinks (ROOT acts as '/')."""
    root = os.path.abspath(root)
    stack = _norm(gpath.split("/"))
    cur = []
    seen = set()
    while stack:
        c = stack.pop(0)
        host = os.path.join(root, *cur, c)
        if os.path.islink(host):
            key = "/".join(cur + [c])
            if key in seen:
                return host
            seen.add(key)
            tgt = os.readlink(host)
            if os.path.isabs(tgt):
                stack = _norm(tgt.split("/")) + stack
                cur = []
            else:
                stack = _norm(cur + tgt.split("/")) + stack
                cur = []
        else:
            cur.append(c)
    return os.path.join(root, *cur)


def _safe_target(root, gpath):
    """Resolve the parent chain of G_PATH; return (parent, final) both under root."""
    root = os.path.abspath(root)
    parent = guest_realpath(root, os.path.dirname(gpath))
    final = os.path.basename(gpath.rstrip("/")) or ""
    if not final:
        return parent, final
    target = os.path.join(parent, final)
    common = os.path.commonpath([root, target])
    if common != root:
        sys.stderr.write("Unsafe link manifest path: %s\n" % gpath)
        sys.exit(1)
    return parent, final


def _read_manifest(path):
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            if "\t" not in line:
                continue
            rel, tgt = line.rstrip("\n").split("\t", 1)
            if rel:
                yield rel, tgt


def _remove(path):
    try:
        if os.path.islink(path) or os.path.isfile(path):
            os.unlink(path)
        elif os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
    except OSError:
        pass


def clear(root, manifest):
    for rel, _ in _read_manifest(manifest):
        parent, final = _safe_target(root, rel)
        if final:
            _remove(os.path.join(parent, final))


def apply(root, manifest):
    for rel, tgt in _read_manifest(manifest):
        parent, final = _safe_target(root, rel)
        if not final:
            continue
        path = os.path.join(parent, final)
        _remove(path)
        os.makedirs(parent, exist_ok=True)
        try:
            os.symlink(tgt, path)
        except OSError:
            pass


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "apply"
    root = os.path.abspath(argv[2])
    if cmd == "resolve":
        sys.stdout.write(guest_realpath(root, argv[3]))
    elif cmd == "relpath":
        _from = guest_realpath(root, argv[3])
        to = guest_realpath(root, argv[4])
        sys.stdout.write(os.path.relpath(to, _from))
    else:
        clear(root, argv[3]) if cmd == "clear" else apply(root, argv[3])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
