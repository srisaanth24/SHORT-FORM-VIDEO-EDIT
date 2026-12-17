#!/usr/bin/env python3
"""Word-level transcript for /professionalshot.

    python3 transcribe.py source.mp4 --out words.json [--model small] [--language en]
    python3 transcribe.py --from-srt captions.srt --out words.json   # no model needed

Tries faster-whisper first (pip install faster-whisper), then openai-whisper. Writes
[{"word", "start", "end"}...]. For Tanglish (Tamil spoken, Latin script captions), transcribe
with --language ta, then rewrite each "word" in Latin-script Tanglish by hand (keep the times).
--from-srt spreads each subtitle's text evenly over its span when no word timing exists.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile


def from_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    words = []
    ts = r"(\d+):(\d+):(\d+)[,.](\d+)"
    for block in re.split(r"\n\s*\n", txt.strip()):
        m = re.search(ts + r"\s*-->\s*" + ts, block)
        if not m:
            continue
        g = list(map(int, m.groups()))
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        lines = block.splitlines()
        k = next(i for i, l in enumerate(lines) if "-->" in l)
        body = re.sub(r"<[^>]+>", "", " ".join(l.strip() for l in lines[k + 1:] if l.strip()))
        toks = body.split()
        if not toks:
            continue
        # weight by length so long words get more time
        wts = [max(2, len(t)) for t in toks]
        tot = sum(wts)
        acc = s
        for t, w in zip(toks, wts):
            d = (e - s) * w / tot
            words.append({"word": t, "start": round(acc, 3), "end": round(acc + d, 3)})
            acc += d
    return words


def extract_wav(src):
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "16000", tmp], check=True)
    return tmp


def with_faster_whisper(wav, model, lang):
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(wav, language=lang, word_timestamps=True, vad_filter=True)
    out = []
    for s in segs:
        for w in s.words or []:
            out.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    return out


def with_openai_whisper(wav, model, lang):
    import whisper
    m = whisper.load_model(model)
    r = m.transcribe(wav, language=lang, word_timestamps=True)
    out = []
    for s in r["segments"]:
        for w in s.get("words", []):
            out.append({"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", nargs="?")
    ap.add_argument("--from-srt")
    ap.add_argument("--out", default="words.json")
    ap.add_argument("--model", default="small")
    ap.add_argument("--language", default=None)
    a = ap.parse_args()
    if a.from_srt:
        words = from_srt(a.from_srt)
    else:
        if not a.source:
            sys.exit("give a source file or --from-srt")
        wav = extract_wav(a.source)
        words = None
        errs = []
        for fn in (with_faster_whisper, with_openai_whisper):
            try:
                words = fn(wav, a.model, a.language)
                break
            except Exception as e:  # missing package or model download refused
                errs.append(f"{fn.__name__}: {e}")
        if words is None:
            sys.exit("no transcriber worked:\n  " + "\n  ".join(errs) +
                     "\nInstall one (pip install faster-whisper) or pass --from-srt.")
    words = [w for w in words if w["word"]]
    json.dump(words, open(a.out, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    print(f"{len(words)} words -> {a.out}")


if __name__ == "__main__":
    main()
