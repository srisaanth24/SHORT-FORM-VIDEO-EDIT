#!/usr/bin/env bash
# Build release packages in dist/:
#   <skill>.skill / <skill>.zip   one per skill (upload in Claude's skills settings)
#   video-edit-studio-plugin.zip  the whole plugin (Claude Code / Cowork plugin install)
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist && mkdir -p dist
find . -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
for d in skills/*/; do
  name=$(basename "$d")
  (cd skills && zip -qr "../dist/$name.skill" "$name")
  cp "dist/$name.skill" "dist/$name.zip"
done
zip -qr dist/video-edit-studio-plugin.zip .claude-plugin skills docs README.md LICENSE NOTICE.md CHANGELOG.md
ls -la dist
