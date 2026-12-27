#!/bin/bash
# K1C-NG releases are built and published manually with the GitHub CLI.
# There are no GitHub Actions workflows in this repository.
#
# See docs/RELEASE.md for the release procedure and docs/K1C-RELEASE.md for
# the local rootfs build, overlay, asset naming and verification commands.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
echo "K1C-NG releases are made manually. See:"
echo "  $HERE/docs/RELEASE.md"
echo "  $HERE/docs/K1C-RELEASE.md"
echo "Assets, checksums and source archives are published at https://github.com/peva3/K1C-Next-Gen/releases"
