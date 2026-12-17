---
name: "shortsedit_v1"
description: Professional short-form video editing (Reels, Shorts, TikTok) done entirely by Claude in code, with no editing app - word-synced animated captions, hero-word typography, text behind the speaker, punch-ins, speed ramps, cards, accents, SFX and a -14 LUFS mix. Use for /shortsedit_v1 or a pro short edit without editing software.
---

# /shortsedit_v1

The standalone version of /professionalshot: no After Effects, Premiere, CapCut or EffectCraft.
Claude edits the video itself. `render_short.py` draws every frame in Python (OpenCV + Pillow):
framing on the face, punch-ins, grade, B-roll with real speed ramps, cards, transitions,
word-synced captions with hero words, text tucked behind the speaker (a person-segmentation
model), accents and stickers. ffmpeg only decodes, encodes and mixes the audio.

The style comes from seven agency "after" reels (references/style-analysis.md): words land on
the syllable, one big hero word per beat, a frame change every 1-2.5 s, a sound for every move.

## Files
- `presets.json` - 7 styles: serif-swap, pop-gradient, cinema-layered, editorial-minimal,
  collage, regional-podcast, card-montage (fonts, sizes, colours, timings, grade, SFX).
- `scripts/fetch_assets.py` - one-time download of free fonts, the face detector and the
  segmentation model (~180 MB) to `~/.cache/professionalshotss`.
- `scripts/cut_silence.py` - jump-cut the pauses out of a raw recording.
- `scripts/transcribe.py` - word timestamps (faster-whisper) or from an SRT.
- `scripts/plan_beats.py` - words -> plan.json (beats, lines, hero picks, punch-ins, SFX cues).
- `scripts/render_short.py` - the renderer (preview sheets, sections, full render).
- `scripts/plugins/accents.py` - marker bars, hand-drawn underline/circle, framed layout, flash.
- `scripts/plugins/memecards.py` - meme cards behind the speaker's head (edge fade + speed ramp).
- `scripts/plugins/papercut.py` - old-notebook paper-cut layer behind the speaker: memes as
  taped photos, stickers, stamps, labels, doodle arrows and whole explainer scenes, with
  stop-motion slide + bounce, pop, stamp slam, flight paths and hand-drawn lines (`paper` in plan).
- `scripts/make_paper_assets.py` - builds the paper pieces (notebook sheet, PDF, logo card,
  video player, chat bubbles, stamps, labels, sticky note, paperclip, taped meme photos) from
  real textures; `scripts/examples/paper_plan_notebooklm.py` is the worked PDF -> NotebookLM ->
  Tamil video scene. Copy both and change text/items for a new story.
- `scripts/precompute_masks.py` - person masks for the paper windows, computed once in the
  background so the render doesn't wait on segmentation.
- `scripts/make_sfx.py`, `scripts/mix_audio.py`, `scripts/qa_render.sh` - sound kit, mix, QA.
- `references/` - style-analysis, captions-and-type, motion-and-ramps, sound-design,
  assets-and-memes, plan-format (every plan.json field and the plugin API).

## 0. Setup (once per machine / session)
`pip install numpy opencv-python pillow onnxruntime faster-whisper` (pip needs
`--break-system-packages` in Claude's workspace), ffmpeg on PATH, then
`python3 scripts/fetch_assets.py`. If the segmentation model can't download, behind-subject
text falls back to in front; everything else works.

## 1. Brief: always ask before any render
Never start rendering on assumptions. After looking at the footage and transcript (so the
questions can name real moments), ask with AskUserQuestion, in rounds of up to 4 questions,
every decision below the person hasn't already answered in this conversation. Give each
option a one-line effect and put the recommended one first.

Round 1, the direction and any special scenes:
- Preset / reference reel (or reference images they attach) and the overall feel.
- Special animated scenes for specific moments (e.g. a paper-cut explainer while they describe
  a process): **where** on screen (full-screen scene / scene behind the speaker / split top half),
  **which style** (their reference images), **what it shows step by step**, and **how it comes
  in and out** (paper slide + edge fade + speed ramp / paper rip / edge fade).
- **Paper / sticker style** when they share references: paper look (old notebook / cutting
  mat collage / kraft and labels), what each scene shows step by step, how pieces move
  (stop-motion slide + bounce / smooth glide + edge fade / drop and settle), and how much
  elsewhere (one scene only / light touches throughout / scene plus stamps on key claims).
Round 2, memes and motion:
- **Memes**: how many, at which moments (name them), **where** (card behind the head / paper
  scrap with clip / corners / full screen) and **how they come in and out** (edge fade + speed
  ramp / paper drop with bounce / side slide).
- **Video transitions**: edge fade + speed ramp, soft edge fade, or speed ramp + blur.
- **Camera movement**: key reveals only (hook push + glide in on each reveal), even less, or a
  bit more (also on meme moments). Never a move on every cut.
Round 3, delivery:
- **Quality**: 1080x1920 60 fps max bitrate (default), 4K 2160x3840 30 fps max bitrate, or both.
- **headtext** for this video, or only when they type `headtext` (default: only on request).
- CTA keyword, brand colour/logo, caption language (English / Tanglish / Tamil script).
Defaults if they skip a question: `serif-swap` business, `pop-gradient` podcasts and tips,
`regional-podcast` Tamil/Tanglish talk, `cinema-layered` walk-and-talk.

**`headtext`**: when the person types `headtext`, plan with `plan_beats.py --headtext`: every
beat is tucked behind the head (where there is room above it), fades in slowly (~0.45 s, blur
and rise) and overlaps the next beat as it fades out.

## 2. Footage and words
1. `ffprobe` the inputs (check `rotation`: phone clips are often stored sideways; every ffmpeg
   step below auto-rotates). Raw recording: `python3 scripts/cut_silence.py raw.mp4 --out tight.mp4`
   (tune `--noise` -30...-45 so cuts fall between words), or cut by transcript segments with one
   `select`/`aselect` pass (never one trim branch per segment: it runs out of memory).
   Keep the cut at the source's native size; the renderer scales it.
2. **60 fps**: interpolate the cut once, in the background (≈ 4 s of work per 1 s of 720p):
   `ffmpeg -i tight.mp4 -vf "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -c:v libx264 -crf 10 -c:a aac -b:a 320k tight60.mp4`
   and set `"fps": 60` in plan.json. Preset animation timings are in 30 fps frames and stay the
   same speed at 60 fps.
3. `python3 scripts/transcribe.py tight.mp4 --out words.json` (or `--from-srt captions.srt`).
   Read words.json; fix names, numbers, spelling. Tanglish: rewrite each word in Latin-script
   Tanglish, keep the times. If the model mangles Tamil (Whisper small often does), transcribe in
   English mode for the meaning and write the Tanglish lines yourself, mapped onto Whisper's
   word timings, and tell the person the captions are written from meaning. Mark heroes with
   `"hero": true`.

## 3. Plan (this is the edit)
`python3 scripts/plan_beats.py words.json --preset <id> --out plan.json`, set
`source.path`, then edit plan.json by hand (references/plan-format.md):
- **Heroes**: one per beat, the word that carries the claim; fix every `auto_hero` pick.
- **Pacing**: list every change (beat layout, punch, card, B-roll, accent). No gap over 2.5 s.
  Fill gaps with a `cut` punch, a card on a statement line, B-roll, or an accent.
- **Camera**: move it only where it means something: one gentle push for the hook, a glide in
  on each reveal / key claim and back out (`punch` keys with `"kind": "ease"`, 105-114 %). No
  punch on every sentence or cut; people read frequent zooms as over-editing.
- **Cards** on statement lines; **B-roll** (`broll`, with `ramp` on movement clips) over any
  stretch where the speaker isn't the point.
- **Memes** (assets-and-memes.md): as `memecards` (plugin `memecards.py`): a glowing framed card
  above the head, the head overlapping its bottom edge, arriving with an edge fade and a
  speed-ramped zoom plus whoosh. Use full-frame `broll` memes only if the person picks that.
- **Paper-cut layer** (`paper` items, plugin `papercut.py`), always behind the speaker and
  never overdone: one explainer scene where they describe a process (e.g. PDF flies into
  NotebookLM, a Tamil video player pops out, chat bubbles, a TEST READY stamp) plus a few light
  touches (a label, a star, a stamp on a key claim, a sticky note), at most one at a time outside
  the scene. Memes can be taped paper photos here instead of `memecards`. Style: old notebook
  paper (aged lined sheet, red margin, punch holes, torn edge, tape, blue-ink handwriting).
  Motion: stop-motion (12 poses a second) slide + bounce, pop, stamp slam with shake, and a
  doodle arrow that draws itself. Steps:
  1. Assets from the web, open-licensed only: paper textures from SubtlePatterns
     (`https://raw.githubusercontent.com/subtlepatterns/SubtlePatterns/gh-pages/<name>.png`:
     lined_paper, paper_1, paper_fibers, old_mathematics, white_paperboard; CC BY-SA), props
     photographed on white from Wikimedia Commons (e.g. Small-paperclip.jpg, GFDL; capture with
     the cloud browser's region screenshot and key out the white), logos from LobeHub, handwriting
     fonts from Google Fonts (Caveat, Kalam, Permanent Marker, Special Elite). Save into `assets/`.
  2. Edit and run `make_paper_assets.py`; open a contact sheet of `assets/paper/` and check it.
  3. Write the items (copy `examples/paper_plan_notebooklm.py`), timing each to the words, and put
     them in plan.json as `paper` with `paper_dir`. Trim logo stickers so nothing clashes with
     a meme or the scene.
  4. Run `precompute_masks.py` on the windows in the background; set `paper_masks`.
  5. Preview every step of the scene and every touch before rendering.
- **Logos** of products/tools mentioned: the official marks from the LobeHub icon set
  (`npm pack @lobehub/icons-static-png`, files in `light/` and `dark/`), on a glowing tile as
  `stickers`; they fade in with a speed-ramped scale.
- **behind_subject** on 20-40 % of beats where the head has room above it.
- **accents** for the 2-4 most important words (marker / underline / circle), a `frame` layout
  for an editorial section, a `flash` before the biggest reveal.
- **End**: last 1.5-2 s = CTA beat in the hero style ("Comment **KEYWORD**").
- Needs beyond the plan (split screen, collage scenes, glitch titles, receipts): write a plugin
  (plan-format.md > Plugins) and add it to `plugins`.

## 4. Look before rendering
`python3 scripts/render_short.py plan.json --preview <8-12 times> --out sheet.jpg` and open the
sheet. Pick times just after hero words land (word start + 0.2 s), inside B-roll ramps, on
cards and in the first second. Check: words readable and on cue, nothing in the bottom 20 %,
no text on eyes/mouth, hero words clearly bigger, behind-subject words >=60 % visible, grade
consistent. Fix the plan or presets and re-preview until it reads like the references.
For timing of motion, render a section: `--from 0 --to 3 --out hook.mp4` and look at
`qa_render.sh`'s hook strip.

## 5. Render, mix, QA
1. Master quality (default): `python3 scripts/render_short.py plan.json --out render.mp4 --crf 11 --preset medium --maxrate 60M`
   (1080p60: ≈ 7 fps on 2 CPU cores, so run it in the background and poll). Quick drafts:
   default flags. Writes `render.cues.json` with every SFX cue.
2. `python3 scripts/make_sfx.py sfx/` (once), then
   `python3 scripts/mix_audio.py --video render.mp4 --voice tight60.mp4 --plan render.cues.json --sfx-dir sfx [--music bed.wav] --out final.mp4`
   (no stock music reachable? synthesise a quiet bed in numpy: chord pad + soft kick/hats, -23 dB).
3. `bash scripts/qa_render.sh final.mp4 qa/` and look at every sheet and the hook strip;
   loudness about -14 LUFS, peak <= -1 dBTP.
4. Deliver `final.mp4` (1080x1920, H.264 High, AAC 48 kHz: Instagram Reel / Shorts ready) plus a
   cover JPG, with one line on the style and anything the person should check.

## Rules that make it look professional
- Words on the first syllable, never late; 4-6 frame reveals; cut or 3-4 frame exits.
- One hero word per beat, 2.2-3.5x lead size, contrasting family or colour; max 3 lines.
- Text in empty space, under the chin or tucked behind the head; never on the face, never in
  the bottom 20 %.
- A visual change every 1-2.5 s from captions, logos, memes and accents, not from zooms; camera
  moves only at key moments; a sound for every move; grade + vignette on every shot.
- Ramps only on B-roll/movement, never on someone talking to camera.
- No commercial music, no other creators' watermarks, meme clips short and muted.
