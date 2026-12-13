#!/usr/bin/env python3
"""Build the ARM64 environment from verified upstream archives in an empty, disposable tree."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from pack_runtime_layer import pack

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def executable(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + data + '\n')
    path.chmod(0o755)


def build(cache, out):
    cache.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    for name, (expected, url) in SOURCES.items():
        target = cache / name
        if not target.is_file():
            subprocess.run(["curl", "--retry", "3", "-fsSL", url, "-o", target], check=True)
        if sha(target) != expected:
            raise ValueError("Wrong input digest: " + name)
    for name in ("ubuntu", "lite"):
        shutil.copyfile(cache / (name + ".7z"), out / (name + ".7z"))
    for layer, archive in (("t3", "t3.tar.gz"), ("codex", "codex.tgz"), ("opencode", "opencode.tgz")):
        with tempfile.TemporaryDirectory(prefix="pocket-t3-") as tmp:
            stage = Path(tmp) / "layer"
            dest = stage / "opt" / layer
            dest.mkdir(parents=True)
            subprocess.run(["tar", "-xzf", cache / archive, "--strip-components=1",
                            "--no-same-owner", "-C", dest], check=True)
            binary = stage / "usr/local/bin" / layer
            if layer == "t3":
                executable(binary, 'exec /opt/t3/t3 "$@"')
                shutil.copyfile(HERE / "T3-LICENSE", dest / "LICENSE")
            elif layer == "codex":
                vendor = "/opt/codex/vendor/aarch64-unknown-linux-musl"
                executable(binary, f'export PATH="{vendor}/codex-path:$PATH"\nexec {vendor}/bin/codex "$@"')
                executable(binary.with_name("rg"), f'exec {vendor}/codex-path/rg "$@"')
                for name in ("LICENSE", "NOTICE"):
                    shutil.copyfile(HERE / ("codex." + name), dest / name)
            else:
                executable(binary, 'exec /opt/opencode/bin/opencode "$@"')
                shutil.copyfile(HERE / "opencode.LICENSE", dest / "LICENSE")
            pack(stage, out / (layer + ".7z"), layer)
    for archive in sorted(out.glob("*.7z")):
        print(archive.name, archive.stat().st_size, sha(archive))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.cache.resolve(), args.out.resolve())
