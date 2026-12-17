# video-edit-studio (SHORT-FORM-VIDEO-EDIT)

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-green) ![render](https://img.shields.io/badge/render-1080x1920%20%7C%2060fps-orange) ![CI](https://github.com/srisaanth24/SHORT-FORM-VIDEO-EDIT/actions/workflows/ci.yml/badge.svg)

Free and open source, by [Srisaanth](https://srisaanth.vercel.app) ([QixArc](https://www.qixarc.com)), Madurai, India.

A Claude **plugin** with video-editing skills that run entirely in code. Skill 1 is **shortsedit_v1**.

## Skills

| # | Skill | Invoke | Status |
|---|---|---|---|
| 1 | [`shortsedit_v1`](skills/shortsedit_v1/SKILL.md): short-form talking-head editor | `/video-edit-studio:shortsedit_v1` | Stable |
| 2 | `longformedit`: long-form YouTube edits | n/a | Planned |

## Install the plugin

```
/plugin marketplace add srisaanth24/SHORT-FORM-VIDEO-EDIT
/plugin install video-edit-studio@video-edit-studio-marketplace
```
Prefer a single file? Download `shortsedit_v1.skill` or `video-edit-studio-plugin.zip` from the Releases page. Details in [docs/INSTALL.md](docs/INSTALL.md).

## shortsedit_v1

**shortsedit_v1** is a Claude skill that edits Reels, Shorts and TikToks end to end, in code, with no
editing app (no After Effects, Premiere or CapCut). You hand Claude a talking-head clip; it cuts the
pauses, writes word-synced captions, adds memes, stickers, site recordings and sound effects, mixes the
audio, and renders a 1080x1920 60 fps MP4.

Every frame is drawn in Python (OpenCV + Pillow). ffmpeg only decodes, encodes and mixes audio.
The style is modelled on agency "after" reels: words land on the syllable, one big hero word per
beat, a visual change every 1-2.5 s, and a sound for every move.

## What it does

| Area | Details |
|---|---|
| Cutting | Silence jump-cuts, or cut by transcript; 60 fps motion interpolation |
| Captions | Word-synced, hero-word typography, English / Tanglish / Tamil script, text tucked **behind the speaker** (person segmentation) |
| Camera | Face-aware framing, gentle hook push, glide-ins on key reveals, speed ramps |
| Cards and memes | Glowing cards behind the head with edge-fade + speed-ramp entrances |
| Site recordings | `sitecards` plugin: real website screenshots/recordings as cards with a label pill |
| Paper-cut layer | Old-notebook explainer scenes, taped photos, stamps, doodle arrows (`papercut` plugin) |
| Accents | Marker bars, hand-drawn underline/circle, flash, stickers, rank badges |
| Sound | Synthesized SFX kit, music bed, -14 LUFS mix, peak <= -1 dBTP |
| Presets | `serif-swap`, `pop-gradient`, `cinema-layered`, `editorial-minimal`, `collage`, `regional-podcast`, `card-montage` |
| Output | 1080x1920 H.264 High, AAC 48 kHz, plus a cover JPG. 4K 2160x3840 30 fps optional |

## Repository layout

```
.claude-plugin/             plugin.json, marketplace.json
skills/
  README.md                 index of skills + how to add one
  shortsedit_v1/            skill 1
    SKILL.md                the skill (workflow, rules, questions Claude asks before rendering)
    presets.json            the 7 caption/motion styles
    references/             style analysis, captions and type, motion, sound, memes, plan.json format
    scripts/
      fetch_assets.py       one-time download of fonts + face detector + segmentation model (~180 MB)
      cut_silence.py        jump-cut pauses out of a raw recording
      transcribe.py         word timestamps (faster-whisper) or from an SRT
      plan_beats.py         words -> plan.json (beats, heroes, punch-ins, SFX cues)
      render_short.py       the renderer (preview sheets, sections, full render)
      make_sfx.py, mix_audio.py, qa_render.sh, precompute_masks.py, make_paper_assets.py
      plugins/              accents.py, memecards.py, papercut.py, sitecards.py
      examples/             paper_plan_notebooklm.py, build_plan_free_ai_reel.py
requirements.txt   LICENSE   CHANGELOG.md   ROADMAP.md   CONTRIBUTING.md   NOTICE.md
docs/                       QUICKSTART, INSTALL, FAQ, DEVELOPMENT
tools/                      check.py, package_skill.sh
.github/                    CI, release workflow, issue and PR templates
```

## Install

As a plugin (see above), or as a single skill: upload `shortsedit_v1.skill` in Claude's skills settings,
or copy `skills/shortsedit_v1/` to `~/.claude/skills/shortsedit_v1/` for Claude Code and invoke `/shortsedit_v1`.

Standalone use of the scripts:

```bash
pip install -r requirements.txt        # add --break-system-packages in Claude's workspace
# ffmpeg must be on PATH
python3 skills/shortsedit_v1/scripts/fetch_assets.py   # fonts + models to ~/.cache/professionalshotss
```
(The cache folder keeps its original name `professionalshotss` on purpose, since the scripts read it.)
If the segmentation model can't download, text that should sit behind the speaker falls back to in front.

## Workflow

1. **Brief**: Claude looks at the footage and asks before rendering: preset, memes (count, moments,
   placement), transitions, camera movement, quality, captions language, CTA.
2. **Footage and words**: cut the pauses, interpolate to 60 fps, transcribe, fix names and numbers.
   For Tamil speech where ASR garbles words, Claude writes Tanglish lines from the meaning onto the
   ASR word timings and tells you.
3. **Plan**: `plan_beats.py words.json --preset <id> --out plan.json`, then hand-edit heroes, pacing,
   cards, memes, accents and the CTA end beat (see `references/plan-format.md`).
4. **Preview**: `render_short.py plan.json --preview <times> --out sheet.jpg` and fix until it reads right.
5. **Render**: `render_short.py plan.json --out render.mp4 --crf 11 --preset medium --maxrate 60M`
   (about 4-7 fps on 2 CPU cores, run it in the background).
6. **Mix and QA**: `make_sfx.py`, `mix_audio.py`, `qa_render.sh`. Deliver `final.mp4` plus a cover.

## Example: "3 Free AI Tools" reel

`skills/shortsedit_v1/scripts/examples/build_plan_free_ai_reel.py` is the plan behind a 43.9 s Tanglish reel:
a seamless loop (last line cuts back to the hook), real site screenshots as `sitecards`, rank badges,
two meme cards, a FREE sticker and a flash at the #1 reveal. 1080x1920, 60 fps, -14 LUFS.

## Rules that make it look professional

- Words on the first syllable; one hero word per beat, 2.2-3.5x lead size; max 3 lines.
- Text in empty space, under the chin or behind the head; never on the face, never in the bottom 20 %.
- A visual change every 1-2.5 s from captions, memes and accents, not from zooms.
- Speed ramps only on B-roll and movement, never on someone talking to camera.
- No commercial music, no other creators' watermarks, meme clips short and muted.

## Contributing

Issues and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and pick an item from
[ROADMAP.md](ROADMAP.md).

## Licence and credits

Code is [MIT](LICENSE). Fonts, textures, logos and models keep their own licences, listed in
[NOTICE.md](NOTICE.md). Check the rights to any meme, music or footage you use.
