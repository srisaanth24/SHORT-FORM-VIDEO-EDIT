# Install

## Requirements
- Python 3.9+, ffmpeg on PATH
- `pip install -r requirements.txt`
- About 180 MB of disk for fonts and the person-segmentation model
- CPU is enough; a 1080p60 render runs at roughly 4-7 fps on 2 cores

## As a Claude skill
**Claude (web / desktop):** download `shortsedit_v1.skill` (or the zip) from the Releases page, then
add it from the skills section of Claude's settings (availability depends on your plan and organization).

**Claude Code:**
```bash
git clone https://github.com/srisaanth24/SHORT-FORM-VIDEO-EDIT.git
mkdir -p ~/.claude/skills && cp -r SHORT-FORM-VIDEO-EDIT/shortsedit_v1 ~/.claude/skills/
```
Invoke with `/shortsedit_v1`.

**Build the package yourself:** `bash tools/package_skill.sh` creates `dist/shortsedit_v1.skill`.

## First-run setup
```bash
python3 shortsedit_v1/scripts/fetch_assets.py            # fonts, face detector, segmentation model
python3 shortsedit_v1/scripts/fetch_assets.py --no-seg   # skip the model (text behind speaker falls back to in front)
```
Files go to `~/.cache/professionalshotss`. If your network blocks some hosts, download the files
listed in `fetch_assets.py` by hand into that folder.

## Troubleshooting
- **`ModuleNotFoundError`**: install requirements (use `--break-system-packages` on managed Pythons).
- **Captions look blocky or wrong font**: run `fetch_assets.py` again; check `~/.cache/professionalshotss/fonts`.
- **Text never appears behind the speaker**: the segmentation model is missing.
- **Tamil words garbled**: ASR is weak on Tamil. Transcribe for meaning and write the Tanglish lines yourself on the ASR timings.
- **Render too slow**: preview with `--from/--to`, lower fps for drafts, run the 60 fps interpolation in the background.
