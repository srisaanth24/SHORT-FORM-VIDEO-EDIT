# plan.json: everything the renderer reads

`plan_beats.py` writes the skeleton; you finish it by hand. Times are seconds in the output
(the tightened source runs 1:1 with the output). Paths may be relative to plan.json.

```jsonc
{
  "preset": "pop-gradient",               // a key of presets.json
  "width": 1080, "height": 1920, "fps": 30, "duration": 31.4,
  "source": {"path": "tight.mp4",          // the talking head (sound comes from here too)
             "focus": [0.5, 0.35],          // optional: face position as fractions; default = auto face detect
             "zoom": 1.0},                  // extra base zoom
  "grade": {"exposure": 0.95},             // optional overrides of the preset grade
  "transition": "zoom",                    // zoom | whip | blur | cut (default per preset)

  "beats": [{
     "id": 1, "start": 0.02, "end": 1.9,
     "behind_subject": true,               // tuck this beat behind the head (auto-fallback to in front)
     "card": {"bg": "#EEE9CF", "fg": "#111111", "vignette": false, "grid": false},  // or null
     "layout": {"mode": "side", "x": 10, "y": 20, "justify": "left"},              // optional override
     "lines": [[{"text": "Most", "start": 0.02, "end": 0.3, "role": "lead"}, ...],
               [{"text": "lives", "start": 1.3, "end": 1.7, "role": "hero"}]]
  }],                                       // roles: lead | hero | small (+ any role named in the preset's fonts)

  "punch": [{"t": 17.3, "scale": 109, "kind": "ease", "dur": 0.55},   // glide in and hold (preferred)
            {"t": 20.2, "scale": 100, "kind": "ease", "dur": 1.1}],    // glide back out
            // if any "ease" key exists only ease keys are used; older kinds: "cut" (hold), "push"
  "papercut": {"start": 37.6, "end": 52.75, "assets": "paper/assets",          // plugins: ["papercut.py", ...]
               "logo": "icons/notebooklm.png",                                 // the tool's logo for the cards
               "beats": {"pdf": 38.03, "confused": 40.43, "notebook": 42.3, "fly": 43.6,
                         "video": 44.73, "test": 51.53}},
  "memecards": [{"path": "memes/kaasu.png", "start": 3.97, "end": 6.07, "w": 0.84}],  // plugins: ["memecards.py"]
  "paper": [{"asset": "pdf", "start": 38.85, "end": 53.0, "x": 0.27, "y": 0.205, "rot": -7,
             "enter": "left", "sfx": "paper_slap",
             "path": {"t0": 43.95, "t1": 44.55, "x": 0.66, "y": 0.18, "rot": -14, "scale": 0.55}},
            {"asset": "meme:memes/kaasu.png", "start": 3.95, "end": 6.05, "x": 0.5, "y": 0.215, "w": 0.8,
             "enter": "left", "sfx": "paper_whoosh"},
            {"asset": "arrow", "start": 45.2, "end": 53.0, "enter": "draw", "pts": [[0.6,0.3],[0.42,0.34],[0.36,0.29]]}],
  "paper_dir": "assets/paper", "paper_masks": "masks_src.npz",   // plugins: ["papercut.py"]
  "preset_overrides": {"reveal": {"frames": 14}, "exit": {"type": "blurout", "frames": 12}},

  "broll": [{"path": "broll/laptop.mp4", "start": 5.0, "end": 6.6, "src_in": 9.0,
             "ramp": {"speed": 6, "frames": 8, "at": "out"},        // optional speed ramp
             "focus": [0.5, 0.4], "darken": 0.85,
             "keep_audio": false, "gain_db": -3, "credit": "pexels.com/..."}],

  "cards": [{"start": 10.0, "end": 11.4, "bg": "#FFFFFF", "vignette": true}],   // cards not tied to a beat

  "stickers": [{"path": "icons/instagram.png", "start": 3.2, "end": 4.4,
                "x": 0.5, "y": 0.62, "w": 0.18}],                    // PNG with alpha; pops in with overshoot

  "accents": [{"type": "marker", "beat": 7, "word": "money", "color": "#D32321"},
              {"type": "underline", "beat": 9, "word": "never"},
              {"type": "circle", "beat": 12, "word": "website"},
              {"type": "frame", "start": 11.4, "end": 14.8, "bg": "#111DEA", "scale": 0.78, "radius": 70},
              {"type": "flash", "t": 9.96}],

  "plugins": ["my_collage.py"],            // extra drawing code (below)
  "sfx": [{"t": 1.28, "kind": "pop", "gain_db": -16}],   // + automatic cues for cuts, ramps, stickers, accents
  "music": {"path": null, "gain_db": -20}
}
```

## Plugins

A plugin is a Python file next to plan.json (or in `scripts/plugins/`) with any of:

```python
def setup(ctx): ...                                  # once, after captions are laid out
def after_base(frame, t, n, src, ctx): return frame  # after footage/B-roll/card, before captions
def after_text(frame, t, n, src, ctx): return frame  # on top of everything
def cues(ctx): return [{"t": 3.2, "kind": "stamp", "gain_db": -14}]
```

`frame` is a uint8 BGR numpy array (H×W×3), `src` is "head", "broll" or "card". `ctx` holds
W, H, fps, plan, preset, fonts (`ctx["fonts"].get(["Inter"], "Black", 120)` → a Pillow font),
face (output-px face box or None), words (laid-out caption words: text, beat, appear, end, x, y,
size, sprite), and helpers: `text_sprite(text, font, fill_bgr01, gradient=, shadow=, glow=)`,
`rect_sprite(w, h, bgr01, radius=)`, `blit(frame, sprite_img, x, y, opacity)`, `hex_bgr`,
`ease_out`, `ease_back`, `clamp`, `fsize`. Keep per-frame work light: build images in `setup`,
only move/blit them per frame. `scripts/plugins/accents.py` is a worked example.


## paper (plugins/papercut.py)
Each item is one paper piece behind the speaker. `asset` is a PNG name in `paper_dir`
(`meme:<file>` uses `meme_<stem>.png`, `arrow` draws a blue-ink doodle along `pts`). `x`/`y` are
the centre as frame fractions, `rot` degrees, `scale` multiplies the asset size, `w` sets a meme
photo's width. `enter`: `left|right|top|bottom` (stop-motion slide with overshoot bounce, slides
back out the same side), `pop` (scale overshoot), `slam` (stamp: 1.9x -> 1x with a landing
shake), `draw` (arrows). `path` flies the piece to a new pose between `t0` and `t1` (arc).
Items are drawn in list order (later on top). Poses step 12 times a second with 1-2 px hand
jitter while held. `paper_masks` (from `scripts/precompute_masks.py`) keeps the person in front;
without it the live segmenter runs on every frame (slow).

## sitecards (plugins/sitecards.py)

Real website recordings / screenshots as glowing cards above the head (head overlaps the bottom
edge), for "3 free tools" style reels. Add `"plugins": ["sitecards.py"]`.

```jsonc
"sitecards": [{"start": 9.0, "end": 15.0, "w": 0.9, "label": "#3  PERCHANCE", "accent": "#FF7A1A",
               "frames": [{"path": "shots/p_empty.jpg", "t": 9.0}, {"path": "shots/p_gen.jpg", "t": 12.0}],
               "pan": [0.0, 0.0, 0.0, 0.12],   // optional crop drift
               "hold_end": true}]              // optional: keep last frame to the end
```
Each frame shows from its `t` until the next (0.12 s crossfade). Card arrives with an edge fade
and a speed-ramped zoom, leaves the same way; a pill label sits on the top edge. Crop screenshots
to the useful area first. `scripts/examples/build_plan_free_ai_reel.py` is the full worked plan
(Tanglish captions, rank badges, meme cards, loop ending).
