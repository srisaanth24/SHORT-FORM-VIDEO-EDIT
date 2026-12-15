#!/usr/bin/env python3
"""Final audio pass for a /professionalshot edit: voice clean-up, SFX at the plan's cues,
an optional music bed ducked under the voice, loudness to -14 LUFS / -1 dBTP, muxed onto the
render from render_short.py.

    python3 mix_audio.py --video render.mp4 --voice source.mp4 --plan plan.json \
        --sfx-dir sfx/ [--music bed.mp3] [--voice-offset 0.0] --out final.mp4

--voice is any file with the talking audio (usually the original source clip).
--voice-offset shifts the voice if the edit trimmed the head of the source (seconds removed).
SFX cues come from plan.json "sfx": [{"t": s, "kind": "whoosh", "gain_db": -16}, ...];
a cue's kind is a file name in --sfx-dir (make_sfx.py writes the default kit).
B-roll items with "keep_audio": true (e.g. a meme's spoken line) are mixed in at their slot.
"""
import argparse
import json
import os
import subprocess
import sys


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--sfx-dir", required=True)
    ap.add_argument("--music")
    ap.add_argument("--voice-offset", type=float, default=0.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lufs", type=float, default=-14.0)
    a = ap.parse_args()

    plan = json.load(open(a.plan, encoding="utf-8"))
    vdur = dur(a.video)
    cues = [c for c in plan.get("sfx", []) if 0 <= c["t"] < vdur]
    missing = sorted({c["kind"] for c in cues if not os.path.exists(os.path.join(a.sfx_dir, c["kind"] + ".wav"))})
    if missing:
        sys.exit(f"missing SFX files in {a.sfx_dir}: {', '.join(missing)} (run make_sfx.py)")

    inputs = ["-i", a.video]
    if a.voice_offset > 0:
        inputs += ["-ss", f"{a.voice_offset:.3f}"]
    inputs += ["-i", a.voice]
    kinds = sorted({c["kind"] for c in cues})
    idx = {}
    for k in kinds:
        idx[k] = 2 + len(idx)
        inputs += ["-i", os.path.join(a.sfx_dir, k + ".wav")]
    clips = [b for b in plan.get("broll", []) if b.get("keep_audio")]
    clip_i = {}
    for j, b in enumerate(clips):
        clip_i[j] = 2 + len(kinds) + j
        inputs += ["-ss", f"{b.get('src_in', 0):.3f}", "-t", f"{b['end'] - b['start']:.3f}", "-i", b["path"]]
    music_i = None
    if a.music:
        music_i = 2 + len(kinds) + len(clips)
        inputs += ["-stream_loop", "-1", "-i", a.music]

    f = []
    # voice: rumble cut, gentle de-mud, levelling compressor
    f.append(f"[1:a]aresample=48000,highpass=f=80,equalizer=f=300:t=q:w=1.2:g=-2,"
             f"acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,atrim=0:{vdur:.3f}[vox]")
    split_n = 2 if music_i is not None else 1
    if split_n == 2:
        f.append("[vox]asplit=2[vox1][voxsc]")
        vox = "[vox1]"
    else:
        vox = "[vox]"
    # each SFX kind feeds as many cues as use it
    labels = []
    for k in kinds:
        ks = [c for c in cues if c["kind"] == k]
        f.append(f"[{idx[k]}:a]aresample=48000,asplit={len(ks)}" + "".join(f"[{k}_{j}]" for j in range(len(ks))))
        for j, c in enumerate(ks):
            ms = int(round(c["t"] * 1000))
            g = c.get("gain_db", -16)
            lab = f"s_{k}_{j}"
            f.append(f"[{k}_{j}]adelay={ms}|{ms},volume={g}dB[{lab}]")
            labels.append(f"[{lab}]")
    for j, b in enumerate(clips):  # meme / B-roll clips whose own line should be heard
        ms = int(round(b["start"] * 1000))
        f.append(f"[{clip_i[j]}:a]aresample=48000,afade=t=in:d=0.03,adelay={ms}|{ms},volume={b.get('gain_db', -3)}dB[clip{j}]")
        labels.append(f"[clip{j}]")
    mix_in = [vox] + labels
    if music_i is not None:
        mg = plan.get("music", {}).get("gain_db", -20)
        f.append(f"[{music_i}:a]aresample=48000,atrim=0:{vdur:.3f},volume={mg}dB,"
                 f"afade=t=in:d=0.5,afade=t=out:st={max(0, vdur - 1.2):.3f}:d=1.2[mus]")
        f.append("[mus][voxsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[musd]")
        mix_in.append("[musd]")
    f.append("".join(mix_in) + f"amix=inputs={len(mix_in)}:normalize=0:duration=first,"
             f"loudnorm=I={a.lufs}:TP=-1.0:LRA=11,aresample=48000,atrim=0:{vdur:.3f}[aout]")

    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(f),
           "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
           "-movflags", "+faststart", "-shortest", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    print(f"mixed {len(cues)} SFX cues{' + music' if music_i else ''} -> {a.out}")


if __name__ == "__main__":
    main()
