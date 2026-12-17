# Development

- `tools/check.py`: validate plugin manifests (versions match, CHANGELOG entry exists), every skill's SKILL.md, compile all scripts, validate presets, block absolute personal paths.
- `tools/package_skill.sh`: build one `.skill` / `.zip` per skill plus `video-edit-studio-plugin.zip`.
- CI runs both on every push and pull request. Pushing a tag like `v1.2.0` publishes a GitHub release with the packages.

## Architecture
`transcribe.py` -> `plan_beats.py` -> hand-edited `plan.json` -> `render_short.py` (frames) -> `mix_audio.py`.
Plugins add drawing code through `setup`, `after_base`, `after_text` and `cues`
(`skills/shortsedit_v1/references/plan-format.md`). Presets (`presets.json`) hold type, colours, timings and grade.

## Releasing
1. Bump the version in `.claude-plugin/plugin.json` and `marketplace.json`, and add a `CHANGELOG.md` entry (`check.py` enforces both).
2. `git tag v1.x.0 && git push --tags`.

## Performance rules
Layers that do not change are drawn once; blur and glow at quarter size; full frames stay uint8 and
go through OpenCV; person masks are precomputed for long scenes.
