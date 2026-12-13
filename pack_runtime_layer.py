#!/usr/bin/env python3
"""Pack a staging tree with the installer's explicit guest symlink manifest."""
import os
from pathlib import Path
import subprocess
import sys


def pack(stage, output, layer):
    stage, output = Path(stage).resolve(), Path(output).resolve()
    links = []
    for parent, dirs, files in os.walk(stage, followlinks=False):
        for name in dirs + files:
            path = Path(parent) / name
            if path.is_symlink():
                rel, target = path.relative_to(stage).as_posix(), os.readlink(path)
                if any(c in rel + target for c in '\t\n\r'):
                    raise ValueError('Invalid runtime symlink')
                links.append((rel, target))
    manifest = stage / 'xermes-layer-links' / (layer + '.tsv')
    manifest.parent.mkdir(parents=True, exist_ok=True)
    # Staging is disposable; never dereference guest-absolute links on the host.
    for rel, _ in links:
        (stage / rel).unlink()
    manifest.write_text(''.join(f'{rel}\t{target}\n' for rel, target in sorted(links)))
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix('.partial.7z')
    temp.unlink(missing_ok=True)
    subprocess.run(['7z', 'a', '-t7z', '-mx=3', str(temp), '.'], cwd=stage, check=True)
    temp.replace(output)
    # Restore the build tree so subsequent npm operations still see its shims.
    for rel, target in links:
        (stage / rel).symlink_to(target)


if __name__ == '__main__':
    pack(*sys.argv[1:])
