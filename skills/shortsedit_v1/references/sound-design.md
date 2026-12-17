# Sound design and mix

The references carry 1–2 audible transient events per second on top of the voice. Motion
without sound reads as cheap; sound without motion reads as noise. Pair them.

## Cue map

| Event | Sound (kit name) | Level vs voice | Timing |
|---|---|---|---|
| Hero word lands | `pop` / `pop_soft` / `click` | −14 to −18 dB | 1 frame before the word |
| Caption beat appears (busy presets) | `tick` | −22 to −26 dB | on the beat |
| Cut / B-roll in / card in | `whoosh_short` | −12 to −16 dB | peak on the cut |
| Speed ramp / whip / zoom-blur | `whoosh` / `whoosh_long` / `swish` | −10 to −14 dB | peak on the fastest frame |
| Statement card / reveal | `riser_short` → `hit` | −14 / −10 dB | riser ends on the reveal |
| Glitch title | `glitch` | −16 dB | on the glitch frames |
| Collage element in | `paper_slap`, `paper_whoosh` | −14 dB | on landing |
| Stamp, tick-box, marker, circle | `stamp`, `pen_tick`, `marker` | −12 to −18 dB | on the action |
| Freeze frame / photo | `shutter` | −14 dB | on the freeze |
| Typed text (receipts, browser) | `typewriter` | −20 dB | while typing |

Rules: never two SFX within 80 ms of each other; nothing louder than the voice; drop
`tick` cues if more than 3 per second would play. Silence (cut the music for 0.3–0.5 s)
before the biggest line is a sound effect too.

## Music bed

- Royalty-free only (YouTube Audio Library, Pixabay Music, Uppbeat free tier, or music the
  person owns). No commercial songs: Instagram/YouTube Content ID will mute or claim the reel.
- −20 dB under the voice, ducked a further 6–10 dB while the voice speaks (sidechain in
  mix_audio.py), fade in 0.5 s, fade out 1.2 s. Pick the tempo to the cut rate (100–125 BPM
  for most talking reels) and land big cuts on downbeats when you can.

## Voice

High-pass 80 Hz, small cut around 300 Hz, gentle 3:1 compression; remove breaths longer than
0.2 s in the edit. Final loudness **−14 LUFS integrated, −1 dBTP** (mix_audio.py does this
with loudnorm). Check `qa/loudness.txt`: I between −15 and −13, Peak ≤ −1.0.

## The kit

`scripts/make_sfx.py <dir>` synthesises the 20 default sounds from noise and sine maths, so
they can't trigger a copyright claim. Replace any file with a better sound of the same name
(e.g. from a sound pack the person owns) and the cue map keeps working.
