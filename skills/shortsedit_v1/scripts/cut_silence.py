#!/usr/bin/env python3
"""Tighten a talking-head recording: cut pauses longer than --min-gap, keep a little air,
write the jump-cut clip plus the list of kept segments.

    python3 cut_silence.py raw.mp4 --out tight.mp4 [--noise -35] [--min-gap 0.25] [--pad 0.06]

Transcribe tight.mp4 afterwards (not raw.mp4) so word times match the edit. The cut points
(kept.json, "cuts" = times in the tight clip) are good places for punch-ins.
"""
import argparse
import json
import re
import subprocess
import sys


def probe_dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out", default="tight.mp4")
    ap.add_argument("--noise", type=float, default=-35.0, help="silence threshold dB")
    ap.add_argument("--min-gap", type=float, default=0.25)
    ap.add_argument("--pad", type=float, default=0.06, help="air kept on each side of speech")
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()

    total = probe_dur(a.src)
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", a.src, "-map", "0:a:0",
                        "-af", f"silencedetect=noise={a.noise}dB:d={a.min_gap}", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    if len(ends) < len(starts):
        ends.append(total)
    keep, cur = [], 0.0
    for s, e in zip(starts, ends):
        ks, ke = cur, min(total, s + a.pad)
        if ke - ks > 0.08:
            keep.append([round(ks, 3), round(ke, 3)])
        cur = max(0.0, e - a.pad)
    if total - cur > 0.08:
        keep.append([round(cur, 3), round(total, 3)])
    if not keep:
        sys.exit("everything is silent at this threshold; raise --noise (e.g. -45)")

    sel = "+".join(f"between(t,{s},{e})" for s, e in keep)
    vf = f"select='{sel}',setpts=N/FRAME_RATE/TB"
    af = f"aselect='{sel}',asetpts=N/SR/TB"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", a.src, "-vf", vf, "-af", af,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(a.crf), "-c:a", "aac", "-b:a", "192k", a.out]
    subprocess.run(cmd, check=True)
    cuts, acc = [], 0.0
    for s, e in keep[:-1]:
        acc += e - s
        cuts.append(round(acc, 3))
    kept = sum(e - s for s, e in keep)
    json.dump({"source": a.src, "kept": keep, "cuts": cuts}, open(a.out.rsplit(".", 1)[0] + "_kept.json", "w"), indent=1)
    print(f"{total:.1f}s -> {kept:.1f}s ({len(keep)} segments, {len(cuts)} jump cuts) -> {a.out}")


if __name__ == "__main__":
    main()
