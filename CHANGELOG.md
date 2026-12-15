# Changelog

All notable changes to shortsedit_v1. Format follows Keep a Changelog; versions follow SemVer.

## [1.1.1] - 2026-12-15
### Fixed
- `render_short.py` looked for assets in `~/.cache/shortsedit_v1` after the rename, so fonts fell back to a default. It now uses `~/.cache/professionalshotss` like the other scripts. `tools/check.py` now fails if scripts disagree on the cache folder.

## [1.1.0] - 2026-12-15
### Added
- `sitecards` plugin: real website screenshots/recordings as glowing cards behind the head, with label pill, edge fade and speed-ramped entrance.
- Worked example plan: `scripts/examples/build_plan_free_ai_reel.py` (Tanglish "3 Free AI Tools" reel with seamless loop).
- Public repo files: README, docs, LICENSE (MIT), CONTRIBUTING, CI, issue templates, skill packaging script.
### Changed
- Skill renamed from `professionalshotss` to `shortsedit_v1`. The asset cache folder keeps the old name `~/.cache/professionalshotss`.
- `make_paper_assets.py`: no hard-coded home paths (fonts via `~`, logo via `NOTEBOOKLM_LOGO`).

## [1.0.0] - 2026-12-12
### Added
- Initial standalone renderer (OpenCV + Pillow), 7 presets, accents, memecards, papercut plugins, SFX kit, -14 LUFS mix, QA script.
