# Pocket Agent for T3 Code • ARM64 runtime

[Get Pocket Agent for T3 Code](https://userdeep.com/t3code/) from UserDeep. The Android app installs these files directly and checks the signed manifest before starting the environment. Your phone keeps the projects and conversations.

This independent distribution runs the original [T3 Code release](https://github.com/pingdotgg/t3code/releases/tag/v0.1.16) by T3 Tools. No coding agent is preinstalled. Open the T3 Code welcome screen to choose a supported agent, install it and connect your own account. Each provider sets its own pricing and usage limits. The upstream projects retain their original licenses.

## Rebuilding

Run the build script from this directory on Linux with Python 3.11 or newer, curl, GNU tar, dpkg-deb and 7-Zip. It fetches the locked sources and checks each digest before use.

```sh
python3 -B build.py --cache /tmp/pocket-t3-input --out /tmp/pocket-t3-release
```

The Ubuntu 24.04 base and command-line tools are shared with the Pocket Agent family. Ubuntu package copyright notices are in /usr/share/doc and corresponding sources are available through [Ubuntu's source package archive](https://launchpad.net/ubuntu/noble). The build includes no account, pairing token, workspace or conversation. Keep the distribution signing key outside the repository.
