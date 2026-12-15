# Captions, type and text animation

Read this before choosing a preset or touching a caption by hand. Sizes are % of the height
of a 9:16 frame (1080×1920: 1 % = 19.2 px). On a 16:9 frame multiply by 1.75.

## Pick a preset

| Preset | Use it for | Signature |
|---|---|---|
| `serif-swap` | business / founder / service explainers, agency ads | one warm yellow; heavy sans lead words + big italic serif hero word; words build into a 2–3 line stack; blur-in, blur-out; white/black statement cards |
| `pop-gradient` | podcasts, creator tips, high-energy hooks | small white lead-in line, huge black-weight hero word with gradient + glow, behind the mic/subject, 3D icon pop |
| `cinema-layered` | walk-and-talk, real estate, travel, gimbal footage | thin white + heavy neon (cyan / lime) + tiny connector word, diagonal stack, text behind the subject, motion-blur smear out, speed ramps |
| `editorial-minimal` | editor/designer personal brand, calm authority | one small white word at a time low-centre; occasional big italic display-serif hero at the top; brand blue; card/frame layouts, glitch titles |
| `collage` | agency promos, storytelling with metaphors | small caps label captions in a black box; full-frame paper collage scenes with cut-outs, marker bars, stamps, hand-drawn circles |
| `regional-podcast` | Tamil / Tanglish (or any regional) talking podcasts | mixed-size lines, one huge gold word; split-screen B-roll on top; cut-out host + sticker props; warm grade |
| `card-montage` | punchy opinion pieces, quotes, "rules" content | host shots alternating with cream / dark / blue full-screen word cards; red highlight boxes; script-italic emotional words |

If the person names a reference reel, match it with the preset above it came from (see
style-analysis.md). Mixing is allowed: e.g. `serif-swap` captions + `collage` scenes for the
metaphors.

## Hierarchy (all presets)

- **Lead words**: what is said, small, high-contrast, never decorative.
- **Hero word**: the payoff. One per beat, 2.2–3.5× lead size, contrasting family (italic
  serif vs heavy sans) or colour/gradient. Choose the word a viewer would underline: the
  noun or verb that carries the claim ("*booming*", "*website*", "*never*", numbers, prices,
  brand names). Not "really", not "the", not the first word.
- **Connector / sub-line**: tiny (0.4–0.6× lead) words tucked under or beside the hero
  ("projects", "editing style", "won / lost").
- Max 3 lines on screen; 1–5 words per beat; a beat ends on a pause > 0.3 s or punctuation.

## Placement

- Safe zone for 9:16: x 8–92 %, y 10–78 %. Nothing in the bottom ~20 % (captions, buttons,
  username) or the top 8 %.
- Never on the eyes/mouth. Find empty space beside the head (opposite the gaze) or above it.
- Behind-subject text (`behind_subject`): the type sits behind the person's head/shoulders;
  at least 60 % of every word must stay readable. Use it on 20–40 % of beats, not all.
- Talking-head reels with no B-roll: alternate two or three layouts every few beats
  (centre stack → side stack → top hero) so the frame keeps changing.

## Fonts

The renderer takes each role's families from presets.json in order and uses the first one it
has. `fetch_assets.py` downloads the Google Fonts below; for Satoshi, General Sans or any font
the person owns, drop the file into `~/.cache/professionalshotss/fonts/` named
`<FamilyNoSpaces>-<Style>.ttf` (e.g. `Satoshi-Black.otf`) and it wins. Families by job:

- Heavy sans: **Inter** (Black/Bold/Medium), **Satoshi** (Fontshare), **General Sans**,
  **Archivo Black**, **Poppins** (Light/Regular/ExtraBold).
- Italic display serif: **Instrument Serif** (Italic), **Playfair Display** (Italic/Black),
  **DM Serif Display**, **Bodoni Moda**.
- Newspaper serif (collage headlines): **Libre Caslon Text** Bold, **Playfair Display** Black.
- Condensed CTA (chrome 'PRO' style): **Anton**, **Bebas Neue**, **Oswald** Bold.
- Monospace (receipts, browser cards): **Space Mono**, **Courier Prime**.
- Tamil script, if captions are in Tamil letters instead of Tanglish: **Noto Sans Tamil**,
  **Mukta Malar**, **Catamaran**.

If a family is missing, pick the closest weight in a listed alternative; never fall back to
a default system UI font for hero words.

## Reveal / exit timings (at 30 fps)

| Move | Frames | Values |
|---|---|---|
| Blur-in (default) | 4–6 | opacity 0→100, blur 20–30→0, scale 92–95→100 |
| Rise-in | 5–6 | + position y +18…30 px → 0 |
| Pop (hero) | 4 | scale 80→104→100 (overshoot), blur 16→0 |
| Hard cut (labels, single words) | 0 | appears on the word, gone on the next |
| Blur-out | 3–4 | opacity 100→0, blur 0→30, scale 100→96 |
| Smear-out | 3–4 | x +12 % of width, blur 0→30, opacity → 0 |

Words appear on the word's first syllable (transcript start − 1 frame). A word that has to
wait for its animation to finish is late; shorten the animation, never delay the word.

## How the renderer animates words

Every caption word is its own pre-rendered sprite (Pillow text, premultiplied alpha, baked
shadow / glow / gradient). Per frame each word gets opacity, blur (cached blur steps), rise and
scale from its own start time, so words land one after another on cue. Hero words get their
role's font, size and colour inside the line; lines are laid out on a shared baseline, shrunk
automatically if a line would leave the safe width, and moved off the face (below the chin, or
above the head for behind-subject beats). A soft dark scrim fades in behind captions that sit
on bright footage.

## Hero decoration (what the renderer does, and how to ask for more)

- Gradient + glow hero (pop-gradient): automatic from `hero_grad` / `hero_alt` in the preset;
  colours rotate per beat.
- Italic serif swap: automatic for presets whose hero font is italic; thin italics get a dark
  halo so they read on light clothes.
- Marker bar, hand-drawn underline, hand-drawn circle: `accents` in plan.json (plan-format.md),
  drawn by `scripts/plugins/accents.py` with their own SFX cues.
- Legibility: shadows are automatic on light text over footage; never add hard outlines unless
  the person asks.
- Anything else (stamps, receipts, checklists, collage cut-outs, emoji pops): a sticker PNG in
  `stickers`, or a small plugin (plan-format.md > Plugins).
