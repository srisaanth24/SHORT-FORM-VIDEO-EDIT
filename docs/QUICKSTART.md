# Quickstart

Two ways to use shortsedit_v1: **with Claude** (recommended: Claude writes the plan and checks every frame)
or **by hand** with the scripts.

## A. With Claude
1. Install the skill (see `INSTALL.md`).
2. Attach your talking-head clip (vertical 1080x1920 works best) and run `/shortsedit_v1`, with a line on the topic.
3. Claude asks a short brief (style, memes, transitions, camera, quality, caption language, CTA).
4. Claude cuts, captions, previews, renders, mixes and sends `final.mp4` and a cover.

Tips: say which moments need a meme or a site recording, give exact product names, and for Tamil
speech ask for Tanglish captions.

## B. By hand
```bash
pip install -r requirements.txt
python3 skills/shortsedit_v1/scripts/fetch_assets.py                       # once

S=skills/shortsedit_v1/scripts
python3 $S/cut_silence.py raw.mp4 --out tight.mp4                   # jump-cut pauses
ffmpeg -i tight.mp4 -vf "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" \
       -c:v libx264 -crf 10 -c:a aac -b:a 320k tight60.mp4          # 60 fps (slow, run in background)
python3 $S/transcribe.py tight.mp4 --out words.json                 # word timings; fix the text
python3 $S/plan_beats.py words.json --preset pop-gradient --out plan.json
#   edit plan.json: source.path, "fps": 60, heroes, cards, memes, accents, CTA beat
python3 $S/render_short.py plan.json --preview 1.0,4.5,9.0 --out sheet.jpg   # look first
python3 $S/render_short.py plan.json --out render.mp4 --crf 11 --preset medium --maxrate 60M
python3 $S/make_sfx.py sfx/
python3 $S/mix_audio.py --video render.mp4 --voice tight60.mp4 --plan render.cues.json \
        --sfx-dir sfx --out final.mp4
bash $S/qa_render.sh final.mp4 qa/                                   # sheets + loudness
```
Rendering is CPU-only: expect about 4-7 fps for 1080p60 on 2 cores. Render a slice with `--from 0 --to 3`.

## Choosing a preset
| Preset | Good for |
|---|---|
| `serif-swap` | business, founder talk, clean yellow sans + italic serif |
| `pop-gradient` | podcasts, tips, tool lists |
| `cinema-layered` | walk-and-talk, cinematic |
| `editorial-minimal` | calm explainers |
| `collage` | busy, meme-heavy edits |
| `regional-podcast` | Tamil / Tanglish talk |
| `card-montage` | card-based storytelling |
