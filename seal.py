"""Inspect the runtime layers and sign their checksums, sizes, versions and build number."""
import argparse
from base64 import b64encode
import json
import os
from pathlib import Path
import re
import subprocess
from build import sha

LAYERS = ("ubuntu", "lite", "node", "t3")
REQUIRED = {"ubuntu": "usr/bin/bash", "lite": "usr/bin/git", "t3": "opt/t3/t3",
            "node": "opt/node/bin/node"}


def inspect(layer, archive):
    listing = subprocess.check_output(["7z", "l", "-slt", "-ba", "-sccUTF-8", archive], text=True)
    names = set(re.findall(r"^Path = (.+)$", listing, re.M))
    if REQUIRED[layer] not in names or f"xermes-layer-links/{layer}.tsv" not in names:
        raise ValueError(f"Incomplete {layer} layer")
    for path in names:
        if path.startswith(("home/", "root/")) and path not in ("root/.profile", "root/.bashrc"):
            raise ValueError(f"Refusing user home content in {layer}")
        if (path.startswith(("opt/codex/", "opt/opencode/")) or Path(path).name in {"codex", "opencode", "claude", "cursor-agent", "copilot", "gemini", "agy"} or path.startswith("/") or ".." in path.split("/") or
                re.search(r"(^|/)(?:opencode\.db|state(?:v2)?\.sqlite|auth\.json|\.env$|id_ed25519|ssh_host_.*key)",path)
                or path.startswith(("root/.t3/", "root/.codex/", "root/.local/share/opencode/", "root/workspace/"))):
            raise ValueError(f"Rejecting unsafe path or private state in {layer}")
    return dict(name=layer, size=archive.stat().st_size, sha256=sha(archive))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--revision", type=int, required=True)
    p.add_argument("--signing", type=Path, default=Path(os.environ.get('POCKET_T3_SIGNING',Path.home()/'.local/share/pocket-t3/signing')))
    a = p.parse_args()
    archives = {f.stem for f in a.out.glob("*.7z")}
    if archives != set(LAYERS) or a.revision < 1:
        raise ValueError("Expected only the four agent-free layers and a positive revision")
    manifest = dict(schema=1, package="com.userdeep.t3code", revision=a.revision,
                    t3="0.1.16", node="24.16.0", arch="arm64-v8a",
                    layers=[inspect(layer, a.out/(layer+".7z")) for layer in LAYERS])
    data = json.dumps(manifest, separators=(',', ':')).encode()
    signature = subprocess.check_output(["openssl", "dgst", "-sha256", "-sign", a.signing/"runtime.pem"], input=data)
    (a.out/"manifest.json").write_text(json.dumps(dict(payload=b64encode(data).decode(),signature=b64encode(signature).decode()))+"\n")
    (a.out/"SHA256SUMS").write_text("".join(f"{sha(f)}  {f.name}\n" for f in sorted(a.out.glob("*.7z"))))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
