# B-roll, memes and copyright

## Where assets come from

- **The person's own footage** first (product shots, screen recordings, office, clients).
- **Royalty-free stock video**: Pexels, Pixabay, Mixkit, Coverr (free for commercial use; no
  attribution required, but don't resell the raw clips).
- **Meme clips / templates** the person bookmarks: yarn.co (movie/TV clips by quote),
  tamil.statusdp.com (Tamil comedy status videos), searchmemes.in and videomemes.in (Tamil
  meme templates), giphy.com (GIFs), musikerkennung.com (identify a song in a clip before
  using it).
- Cut-out props / stickers: the person's own photos with background removed, or
  public-domain images (Wikimedia Commons PD, NASA, Library of Congress) for collage.
- Download only from these sites through the person's browser or their own files; never
  rip from sites that forbid it, and never put a public figure's photo into a graphic.

## Keeping meme inserts low-risk

Meme and movie clips are copyrighted. Fair use / fair dealing is decided case by case and
this is not legal advice, but these habits keep claims rare on Reels/Shorts/YouTube:

1. **Short**: 1–3 s per clip, one clip per point, never a whole scene.
2. **Transformative**: the clip reacts to or illustrates *your* point; your voice/captions
   continue around it; resize it into a frame/card, add your caption on it.
3. **Strip the original music**: mute the clip's audio bed or keep only the spoken line;
   background songs are what Content ID matches most. Lay your own SFX/music.
4. **Alter it lightly**: crop/zoom 110–130 %, add your frame, colour-match to the reel.
5. **No logos/watermarks of other creators**; credit the source in the caption when a
   creator (not a studio) made the meme.
6. **Check the music**: run unknown clips through musikerkennung.com; if a commercial song is
   in it, drop the audio.
7. If a platform claims the video anyway, swap that insert for stock or a text card rather
   than disputing, unless the person decides otherwise.

Write each insert into plan.json `broll` with `{path, start, end, src_in, width, height,
"meme": true, "mute": true}` and note the source URL in a `credit` field.
