# Reference analysis: what the "after" edits actually do

Seven before/after reels were studied frame by frame (2 fps contact sheets, 12 fps strips
around word reveals, scene-cut detection and an audio transient count). This file records
what was measured, so presets can be traced back to evidence. Numbers are approximate.

## Measured across all seven

| Measure | Finding |
|---|---|
| Text reveal | 2–3 frames at 12 fps sampling ≈ **0.15–0.25 s** from blurred/transparent to sharp |
| Text exit | hard cut on the next phrase, or the whole block blurs + shrinks out in ≈ 0.12–0.17 s |
| Words on screen | 1–5 words per beat; a word sits on screen ≈ 0.25–0.6 s, a full beat ≈ 0.8–2 s |
| Visual change | something new on screen every **1–2.5 s** (B-roll, card, punch-in, layout swap). Pure talking-head reel with B-roll: average shot ≈ 1.2 s; editorial reel ≈ 2.1 s |
| Audio | 1–2 transient events per second (SFX on pops, whooshes on transitions); voice always on top; peaks −5 to −1 dBFS |
| Emphasis | exactly one hero word per beat: 2.5–4× the size of the lead words, in a contrasting face (italic serif vs black sans) or a contrasting colour |
| Safe area | nothing important in the bottom ~18 % or the top ~8 % of a 9:16 frame (platform UI) |

## Reel by reel

### 1. Text-card montage (MARK SUY reel, 9:16)
- Alternates the host with **full-screen colour cards**: cream `#EEE9CF` with black heavy
  sans words that *accumulate* line by line ("We / keep / ourselves"), a word swapping to a
  **script/serif italic** for the emotional word ("stays *consistent*"), oversized bold
  single words ("sound", "generally").
- Dark grid card with a **red rectangle highlight** behind the keyword (`#F81C20`) and a
  hand-drawn red underline that draws on.
- Newspaper-texture card with keyword **circled in red**; forest/landscape illustration with a
  **B&W cut-out of the speaker** sliding in (parallax); blue gradient card with colour blocks
  and cut-out photos.
- On the host: small white words, one at a time, low-centre; occasional colour word
  (red "us" stacked under "keep") and a **gradient fade** across a word ("sounding").
- Host shots are punched in and out between sentences (jump-cut cover), slight vignette.

### 2. Serif-swap captions (website/business reel, 16:9 source)
- One warm yellow (≈ `#F2D33C`) for all caption text. Lead words in a **heavy geometric
  sans** (Satoshi/General Sans Black style, lowercase); the hero word in a **light italic
  serif** at 2–3× size ("online businesses are *booming*", "your *website*").
- Words build up one at a time into a 1–3 line stack placed in the empty side of the frame,
  opposite the speaker's face.
- Reveal = **blur-in** (heavy Gaussian → 0) with opacity 0 → 100 over ~5 frames; exit = the
  whole stack scales down a few % and blurs out.
- Statement cards: white background with a soft grey **vignette**, black text, same
  sans + italic-serif pairing ("here is / the *reason* / behind"); black cards with yellow text.
- Fast stock B-roll under the captions every ~1.2 s, darkened and slightly desaturated so
  the yellow reads; occasional whip/blur transition.

### 3. Paper collage (FUNKSTUDIOS reel, 16:9)
- Two caption systems: (a) **small uppercase white bold sans on a black label box**, bottom
  centre, 1–2 words per beat, hard cuts, no animation; (b) big white bold words placed
  left/right of the head, one per beat.
- Full-frame **collage scenes**: grid paper / crumpled cream paper textures; **halftone B&W
  cut-outs with a white torn-paper border** (laptops, eye, flame, handshake, TV-head man,
  pigeon); red and yellow confetti chips; target rings in red/yellow.
- Headline labels: **bold uppercase serif** (Times/Caslon style) on off-white paper strips,
  slightly rotated, with a **red marker bar** that wipes in behind the key phrase
  ("COSTING *YOU MONEY*", "MAKING THEM *STAY*").
- Props: receipt with monospace text, checklist that **ticks** items, rubber **stamp**
  ("LOST MONEY") that slams in then gets a **hand-drawn blue ellipse**, browser window card,
  dashed flight path drawn on.
- Motion feels stop-motion: elements pop in with overshoot, paper slides, a **whip-pan blur**
  between scenes, slight jitter (12 fps posterized feel). Ends on brand logo on grid paper.

### 4. Pop-gradient captions (podcast reel, 9:16)
- Line structure: small white regular lead-in ("This is the") → **huge heavy emphasis word
  with a gradient fill and glow** (orange→red "cleanest", magenta "presets", neon yellow
  "effortlessly") → small sub-line under it ("editing style").
- Text sits mid-frame **behind the microphone / subject** (subject masked over text).
- A glossy **3D icon** (Instagram logo, emoji) pops in under the hero word with a glow.
- Punch-in on the hero word (≈ 100 → 110 %), soft vignette, darker grade.

### 5. Layered cinematic (real-estate reel, 9:16)
- Three-weight stack: **thin light sans** in white ("Most", "before") + **heavy rounded
  sans** in a neon colour (cyan `#3BFEFE` "commercial", lime `#D4DB56` "either",
  "building") + **tiny connector word** tucked beside it ("projects", "won", "lost", "the").
- Words placed diagonally around the subject and **behind** him (rotoscoped) so he walks
  through the type.
- Reveal: slide up ~30 px + blur + fade per word; exit: **directional motion-blur smear**.
- Camera: gimbal walk-and-talk, warm grade, **speed ramps** into whip/zoom-blur transitions,
  defocus blur transitions between locations.

### 6. Editorial minimal (editor's own reel, 9:16)
- Default caption: **one word at a time**, white bold neo-grotesk (Helvetica/Inter Bold),
  low-centre, small (≈ 3.5 % of frame height), clean.
- Hero words: big **display serif italic** (high-contrast, Instrument Serif style) at the top
  ("*single* / *best* / *advice*"), blur-in; brand-blue `#111DEA` heavy words ("any", "editor")
  with a white→blue gradient.
- Title treatment: thin italic serif over **chromatic-aberration / RGB-split** heavy sans
  ("Talking Head / VIDEOS", "EP. 4"), glitch-in.
- Layout scenes: off-white or brand-blue backgrounds, the video becomes a **rounded-rect card**
  that scales, slides and tilts in 3D (card flips between scenes), an Instagram profile
  card mock, a down-arrow icon. Glitch / datamosh transitions with colour smear.
- End CTA: giant **chrome-gradient heavy condensed** quote ('PRO') above the head.

### 7. Regional podcast, Tanglish (growth-agency reel, 9:16)
- Captions in **Tanglish (Tamil in Latin script)**. Mixed sizes in one line: small regular
  words + one huge bold word in warm gold `#FAE054` / cream with soft shadow ("Theatre'la",
  "kandipa *large'* thana"), lower-middle above the mic.
- **Split screen**: B-roll top half, host bottom half, a thin black strip at the seam with the
  caption ("namma **Brain** eppavume").
- Cut-out host over a beige background with **sticker props** (popcorn boxes) and red price
  text ("200/-", "250/-") placed **behind the head**.
- Line-drawn whiteboard explainer inserts (hand-drawn arrows, price/cost bars) on white.
- Warm skin grade; the "before" was flat grey — colour grade is a big part of the lift.

## Common rules that make them look "pro"
1. Sync: each word appears on its first syllable (word start − 1 frame), never late.
2. Hierarchy: lead words small, one hero word big, connector words tiny.
3. Typeface contrast beats colour contrast: heavy sans + italic serif is the signature pairing.
4. Text never sits on the face; it lives in empty space, or behind the subject.
5. Motion is short and eased: 4–6 frames in, cut or 3–4 frames out. No long typewriter crawls.
6. Every 1–2.5 s the frame changes: punch-in, B-roll, card, layout or text layout.
7. Sound sells motion: a whoosh for every move, a pop/click for every hero word.
8. Grade + vignette + a little grain separate "after" from "before" even before text.
