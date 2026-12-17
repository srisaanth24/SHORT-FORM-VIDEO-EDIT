# FAQ

**Do I need After Effects, Premiere or CapCut?** No. Every frame is drawn in Python. ffmpeg handles encode and audio.

**Does it need a GPU or paid API?** No. Everything runs on CPU, locally.

**What input works best?** A vertical talking-head clip with clear audio and the face in frame.
Landscape works too (sizes scale for 16:9).

**Can it caption Tamil?** Yes, as Tanglish or Tamil script. Automatic recognition of Tamil is weak, so
the captions are usually written from meaning and mapped onto word timings.

**Where do memes come from?** You supply them. Use short, muted clips or stills you have the right to
use, and avoid other creators' watermarks. Nothing copyrighted is bundled.

**Can I use the output commercially?** The code is MIT. Fonts, logos and anything you add keep their own
licences; see `NOTICE.md`.

**How do I add my own style?** Add a preset to `presets.json` (fonts, colours, sizes, timings, grade) or
write a plugin; see `skills/shortsedit_v1/references/plan-format.md`.

**Why is the cache folder called `professionalshotss`?** That was the skill's first name. It stays so
existing installs keep working.
