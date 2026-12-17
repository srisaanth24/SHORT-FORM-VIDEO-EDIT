#!/usr/bin/env python3
"""Turn word timestamps into an edit plan for one /shortsedit_v1 preset.

    python3 plan_beats.py words.json --preset serif-swap --out plan.json \
        [--width 1080 --height 1920 --fps 30] [--offset 0.0]

words.json: a list of {"word": str, "start": s, "end": s} (transcribe.py writes this),
optionally with "hero": true on words to emphasise, or "*word*" around a word to mark it.
A word may also carry "break": true to force a new beat before it.

plan.json holds beats (caption groups split into lines, each word with its role), the
punch-in schedule and SFX cues. Review and edit it (hero words especially) before
rendering; render_short.py draws it.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.path.join(HERE, "..", "presets.json")

STOP = set("""a an the and or but so if then than to of in on at by for with from as is are was were be been
being am i you he she it we they me him her us them my your his its our their this that these those
not no do does did have has had will would can could should just very really like um uh okay ok yeah
there here what when where who how which also too all any some more most much many""".split())
END_PUNCT = re.compile(r"[.?!]+[\"')\]]*$")


def load_words(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("words", [])
    words = []
    for w in data:
        text = str(w.get("word", w.get("text", ""))).strip()
        if not text:
            continue
        hero = bool(w.get("hero"))
        if text.startswith("*") and text.rstrip(".,!?").endswith("*") and len(text) > 2:
            hero = True
            text = text.replace("*", "")
        words.append({"text": text, "start": float(w["start"]), "end": float(w["end"]),
                      "hero": hero, "break": bool(w.get("break"))})
    words.sort(key=lambda x: x["start"])
    return words


def display(text, p):
    """caption text: trailing . , ; : dropped (kept for presets with keep_punct); ? and ! stay."""
    return text if p.get("keep_punct") else (re.sub(r"[.,;:]+$", "", text) or text)


def clean(t):
    return re.sub(r"[^\w']", "", t.lower())


def remaining_in_phrase(words, i, pause):
    """words from i up to the next sentence end or pause (inclusive)."""
    n = 0
    for j in range(i, len(words)):
        n += 1
        if END_PUNCT.search(words[j]["text"]) or (j + 1 < len(words) and words[j + 1]["start"] - words[j]["end"] > pause):
            break
    return n


def group_beats(words, p):
    b = p["beat"]
    beats, cur = [], []
    for i, w in enumerate(words):
        if cur:
            prev = cur[-1]
            gap = w["start"] - prev["end"]
            hard = (w["break"] or gap > b["pause_split"] or END_PUNCT.search(prev["text"]) is not None
                    or b["build"] == "single")
            soft = prev["text"].endswith((",", ";", ":", "—")) and len(cur) >= 2
            full = len(cur) >= b["max_words"]
            if full and not hard and remaining_in_phrase(words, i, b["pause_split"]) <= 2 \
                    and len(cur) < b["max_words"] + 2:
                full = False  # let a short tail (e.g. "behind it.") finish the beat instead of dangling
            if hard or soft or full:
                beats.append(cur)
                cur = []
        cur.append(w)
    if cur:
        beats.append(cur)
    return beats


def pick_hero(beat):
    if any(w["hero"] for w in beat):
        return
    content = [w for w in beat if clean(w["text"]) not in STOP and len(clean(w["text"])) > 3]
    if not content:
        return
    # the payoff usually lands last: take the last content word of the beat
    best = content[-1]
    best["hero"] = True
    best["auto"] = True


def balanced(run, lim, kmax=99):
    """split a run of words into the fewest lines that fit `lim` chars, as evenly as possible."""
    if not run:
        return []
    lens = [len(w["text"]) for w in run]
    total = sum(lens) + len(lens) - 1
    k = 1 if total <= lim * 1.15 else max(1, min(len(run), -(-total // lim), kmax))

    def width(i, j):
        return sum(lens[i:j]) + (j - i - 1)

    best = None
    for k_try in range(k, max(k, min(len(run), kmax)) + 1):
        # dp over split points minimising the widest line
        import functools

        @functools.lru_cache(None)
        def go(i, parts):
            if parts == 1:
                return width(i, len(run)), (len(run),)
            res = None
            for j in range(i + 1, len(run) - parts + 2):
                w0 = width(i, j)
                rest, cuts = go(j, parts - 1)
                cand = (max(w0, rest), (j,) + cuts)
                if res is None or cand[0] < res[0]:
                    res = cand
            return res
        wmax, cuts = go(0, k_try)
        best = cuts
        if wmax <= lim * 1.15:
            break
    lines, i = [], 0
    for j in best:
        lines.append(run[i:j])
        i = j
    return lines


def split_lines(beat, p):
    lim = p["beat"]["max_chars_line"]
    hero_ratio = p["fonts"]["hero"]["size"] / max(p["fonts"]["lead"]["size"], 0.1)
    own_line = hero_ratio >= 1.8 and len(beat) > 1
    maxl = p["beat"]["max_lines"]
    n_hero = sum(1 for w in beat if w.get("hero")) if own_line else 0
    runs = 1 + n_hero
    kmax = max(1, (maxl - n_hero) // max(1, runs - n_hero))
    lines, run = [], []
    for w in beat:
        if w.get("hero") and own_line:
            lines += balanced(run, lim, kmax)
            lines.append([w])
            run = []
            continue
        run.append(w)
    lines += balanced(run, lim, kmax)
    # a lone trailing connector ("it.", "the") joins the line before it instead of dangling
    if len(lines) > 1 and len(lines[-1]) == 1 and clean(lines[-1][0]["text"]) in STOP:
        tail = lines.pop()
        lines[-1] = lines[-1] + tail
    maxl = p["beat"]["max_lines"]
    while len(lines) > maxl:  # merge the shortest neighbours until it fits
        k = min(range(len(lines) - 1), key=lambda i: len(lines[i]) + len(lines[i + 1]))
        lines[k:k + 2] = [lines[k] + lines[k + 1]]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words")
    ap.add_argument("--preset", required=True)
    ap.add_argument("--out", default="plan.json")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=float, default=30)
    ap.add_argument("--offset", type=float, default=0.0, help="shift all times (s), e.g. after trimming the head")
    ap.add_argument("--no-auto-hero", action="store_true")
    ap.add_argument("--headtext", action="store_true",
                    help="captions tucked behind the head, overlapping, fading in and out slowly")
    a = ap.parse_args()

    presets = json.load(open(PRESETS, encoding="utf-8"))["presets"]
    if a.preset not in presets:
        sys.exit(f"unknown preset {a.preset}; choose from {', '.join(presets)}")
    p = presets[a.preset]
    words = load_words(a.words)
    for w in words:
        w["start"] = max(0.0, w["start"] + a.offset)
        w["end"] = max(w["start"] + 0.05, w["end"] + a.offset)
    if not words:
        sys.exit("no words")

    frame = 1.0 / a.fps
    beats_w = group_beats(words, p)
    beats, sfx, punch = [], [], []
    sentence_start = True
    scales = p["punch"]["scales"]
    k = 0
    for bi, bw in enumerate(beats_w):
        if not a.no_auto_hero and p.get("auto_hero", True) and p["beat"]["build"] != "single" and len(bw) > 1:
            pick_hero(bw)
        # single-word presets ("build": "single"): heroes are only the words marked in words.json
        start = max(0.0, bw[0]["start"] - frame)
        nxt = beats_w[bi + 1][0]["start"] - frame if bi + 1 < len(beats_w) else None
        end = bw[-1]["end"] + 0.25
        if nxt is not None and nxt - bw[-1]["end"] < 0.6:
            end = nxt
        lines = split_lines(bw, p)
        beat = {
            "id": bi + 1,
            "start": round(start, 3),
            "end": round(end, 3),
            "sentence_start": sentence_start,
            "behind_subject": bool(p.get("behind_subject")),
            "card": None,
            "lines": [[{"text": display(w["text"], p), "start": round(max(0.0, w["start"] - frame), 3),
                        "end": round(w["end"], 3),
                        "role": "hero" if w.get("hero") else "lead",
                        **({"auto_hero": True} if w.get("auto") else {})} for w in ln] for ln in lines],
        }
        beats.append(beat)
        if sentence_start and p["punch"]["on"] == "sentence":
            punch.append({"t": beat["start"], "scale": scales[k % len(scales)], "kind": "cut"})
            k += 1
        for ln in beat["lines"]:
            for w in ln:
                if w["role"] == "hero":
                    if p["sfx"].get("hero"):
                        sfx.append({"t": round(max(0.0, w["start"] - 0.02), 3), "kind": p["sfx"]["hero"], "gain_db": -16})
                    if p["punch"]["on"] == "hero":
                        punch.append({"t": w["start"], "scale": scales[-1], "kind": "push",
                                      "dur": 0.35, "push": p["punch"].get("hero_push", 0)})
        if p["sfx"].get("beat_in"):
            sfx.append({"t": beat["start"], "kind": p["sfx"]["beat_in"], "gain_db": -24})
        sentence_start = END_PUNCT.search(bw[-1]["text"]) is not None

    if a.headtext:  # 'headtext': every beat behind the head, each one overlapping the next as it fades
        for i, b in enumerate(beats):
            b["behind_subject"] = True
            b["end"] = round(b["end"] + 0.35, 3)
    plan = {
        "preset": a.preset,
        "width": a.width, "height": a.height, "fps": a.fps,
        "duration": round(beats[-1]["end"] + 0.5, 3),
        "source": {"path": None, "audio": None, "fit": "cover"},
        "beats": beats,
        "punch": punch,
        "ramps": [],
        "broll": [],
        "cards": [],
        "sfx": sorted(sfx, key=lambda s: s["t"]),
        "music": {"path": None, "gain_db": -20, "duck_db": -8},
    }
    if a.headtext:
        plan["preset_overrides"] = {"reveal": {"frames": 14, "blur": 18, "rise": 10, "scale_from": 96, "opacity_from": 0},
                                    "exit": {"type": "blurout", "frames": 12, "scale_to": 98}}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
    heroes = sum(1 for b in beats for ln in b["lines"] for w in ln if w["role"] == "hero")
    autos = sum(1 for b in beats for ln in b["lines"] for w in ln if w.get("auto_hero"))
    print(f"{len(beats)} beats, {len(words)} words, {heroes} hero words ({autos} auto-picked: review them), "
          f"{len(punch)} punch-ins, {len(sfx)} sfx cues -> {a.out}")


if __name__ == "__main__":
    main()
