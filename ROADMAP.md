# Roadmap

Ideas for developing shortsedit_v1 further. Open an issue to discuss or claim one.

**Plugin**
- [ ] Skill 2: `longformedit` (long-form YouTube edits, code-rendered 3D / documentary style)
- [ ] Slash commands for common flows (`/make-cover`, `/caption-only`)
- [ ] Submit to community plugin marketplaces

**Speed**
- [ ] Faster rendering (C/Cython hot loops, cached segmentation masks, optional GPU path)
- [ ] Resumable renders and chunked parallel rendering

**Speech and captions**
- [ ] Better Tamil / Tanglish ASR (Whisper large, Indic models) and an automatic Tanglish transliteration pass
- [ ] Caption style editor and more presets (podcast, finance, gaming, devotional)
- [ ] Hindi, Telugu, Malayalam, Kannada caption support

**Visuals**
- [ ] Screen-recording capture helper for `sitecards` (scripted browser, real generated outputs)
- [ ] More plugins: split screen, receipts / UI mockups, glitch titles, countdown timers
- [ ] Licence-clean meme and sticker pack bundled with the repo
- [ ] Auto-cover generator (with and without face)

**Audio**
- [ ] Better synthesized music beds, sidechain ducking, beat-synced cuts

**Project**
- [ ] Sample footage and sample output in the repo (small, licensed)
- [ ] Automated tests with a 3-second fixture clip
- [ ] Releases: tagged `.skill` and `.zip` builds
