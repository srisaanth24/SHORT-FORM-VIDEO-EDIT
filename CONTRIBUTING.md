# Contributing

Thanks for helping improve shortsedit_v1. Small, focused pull requests are easiest to review.

## Ways to help
- Report bugs (include the plan.json, the command, the traceback and your OS / CPU).
- Share preset ideas, plugins and example plans.
- Improve docs, especially for Tamil / Tanglish and other regional-language workflows.
- Pick something from `ROADMAP.md`.

## Setup
```bash
pip install -r requirements.txt
python3 shortsedit_v1/scripts/fetch_assets.py
```
ffmpeg must be on PATH.

## Guidelines
- Python 3.9+, no new heavy dependencies without a reason.
- Keep per-frame code fast: layers that do not change are drawn once; wide blurs at reduced size; use uint8 + OpenCV rather than float numpy on full frames.
- No absolute personal paths. Read assets from `~/.cache/professionalshotss` or paths relative to plan.json.
- New plugins live in `shortsedit_v1/scripts/plugins/` and are documented in `shortsedit_v1/references/plan-format.md`.
- Only contribute assets (fonts, images, sounds, memes) you have the right to share, and list their licence in `NOTICE.md`. No other creators' watermarks, no commercial music.
- Run the checks CI runs: `python3 tools/check.py`.
- Update `CHANGELOG.md` for user-visible changes.

By contributing you agree your work is released under the MIT licence.
