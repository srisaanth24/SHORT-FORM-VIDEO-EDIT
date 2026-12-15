#!/usr/bin/env bash
# Build dist/shortsedit_v1.skill and dist/shortsedit_v1.zip from the skill folder.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist && mkdir -p dist
find shortsedit_v1 -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
zip -qr dist/shortsedit_v1.skill shortsedit_v1
cp dist/shortsedit_v1.skill dist/shortsedit_v1.zip
ls -la dist
