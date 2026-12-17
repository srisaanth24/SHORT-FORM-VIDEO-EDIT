# Motion: cuts, punch-ins, speed ramps, transitions, layouts

## Pacing targets (from the references)

- Something changes every **1–2.5 s**: a punch-in, a B-roll insert, a card, a layout change
  or a new caption layout. Count the changes in the QA contact sheet; fewer than one every
  3 s reads as "before".
- Hook (first 2 s): the first word is on screen within 3 frames of the first syllable, the
  frame moves (push-in or a hard punch) before 1.0 s, and a hero word lands before 2.0 s.
- Cut out dead air > 0.25 s, breaths, "um/uh", false starts. Keep 2–3 frames of air
  before each new sentence so cuts don't clip consonants.

## Punch-ins (jump-cut cover)

- On each new sentence alternate the talking-head scale between 100 % and 108–120 %
  (presets: 112 / 115). Hold keys (hard cut), re-centre on the eyes: at 115 % the eyes
  should sit on the upper third.
- Hero push (pop-gradient / regional): 100 → 104–106 % over 0.35 s with Easy Ease, then back
  on the next sentence cut.
- Slow push across a long beat: 100 → 105 % linear over 3–4 s on reflective lines.
- Never punch past 125 % on 1080p sources (softness shows); use 4K sources for 130 %+.

## Speed ramps

Speed ramps belong on **B-roll, walk-and-talk movement and transitions**, never on someone
speaking to camera (the voice would drift out of sync).

- Ramp-out: normal 1× → 4–8× over the last 6–10 frames of a clip, cut on the fastest frame
  into the next shot (which may ramp-in 8× → 1× over 6–10 frames). Add a whoosh peaking on
  the cut.
- The renderer maps a `broll[].ramp` (`speed`, `frames`, `at`: out|in) to source time with an
  accelerating curve (speed(u) = 1 + (s − 1)u²) and averages the source frames it skips, which
  gives real motion blur on the fast frames. A whoosh cue is added at the ramp. Check a
  contact sheet across the ramp: the frames should smear, not stutter.
- Fake ramp on footage with no spare frames: scale 100 → 130 % + Directional/Radial Blur
  0 → 40 over 5 frames into the cut (zoom-blur transition).
- Source footage at 50/60 fps gives smoother slow sections; conform to the comp rate with
  frame blending or Pixel Motion Blur.

## Transitions

The renderer applies one transition kind at every B-roll / card boundary (5 frames out, 5 in)
and adds a whoosh cue for each. Set `"transition"` in plan.json; defaults per preset:

| Kind | What it does | Default for |
|---|---|---|
| `zoom` | outgoing pushes 100→128 % with blur, incoming settles 128→100 % | pop-gradient, cinema-layered, regional-podcast |
| `whip` | horizontal smear-slide out left, in from the right | serif-swap, collage |
| `blur` | blur dissolve through the cut | editorial-minimal |
| `cut` | hard cut (sound still marks it) | card-montage |

`accents` add a 3-frame white `flash` (with a hit) for a big reveal. Use one or two kinds per
video, always with sound.

## Layout scenes

- Framed video (editorial-minimal): `{"type": "frame", "start", "end", "bg": "#111DEA",
  "scale": 0.78, "radius": 70}` in `accents` shrinks the talking head into a rounded card on a
  flat colour with a soft shadow; captions keep working on top.
- Full-screen word cards: `"card": {"bg", "fg", "vignette", "grid"}` on a beat (or `cards`
  with start/end); the beat's words switch to the card colour and the card layout.
- Split screen, cut-out host over colour, sticker props, glitch titles: write a plugin
  (plan-format.md > Plugins). The person mask for cut-outs is available by calling the
  renderer's segmenter from the plugin, the same model that does behind-subject text.

## Collage scene kit (collage preset)

- Backgrounds: grid paper, crumpled cream paper, blueprint blue, green cutting mat (use
  royalty-free textures the person supplies as card images in a plugin, or a `card` with
  `"grid": true`; keep texture subtle).
- Cut-outs: halftone B&W PNGs with a white torn border, used as `stickers` (prepare them with
  OpenCV: desaturate, threshold/halftone, dilate the alpha by 12 px and fill it white).
- Every element enters with a 3–5 frame pop/slide with overshoot and a paper or pop SFX.
- Stop-motion feel: in a collage plugin, hold each element's position for 2 frames (12 fps)
  and add 1–2 px of random jitter per step.
