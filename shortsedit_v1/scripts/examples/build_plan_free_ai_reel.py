import json, bisect

keep = json.load(open("keep.json"))
zw = json.load(open("zwords.json"))  # [word, src_t]
onsets = sorted(t for _, t in zw)


def o(t):
    """source time -> output time"""
    acc = 0.0
    for a, b in keep:
        if t < a:
            return acc
        if t <= b:
            return acc + (t - a)
        acc += b - a
    return acc


DUR = round(sum(b - a for a, b in keep) - 0.04, 3)

# (src_start, src_end, lines); a word ending in * is the hero
BEATS = [
    (3.30, 4.50, [["There's", "an"], ["AI*"], ["for", "that"]]),
    (4.48, 5.95, [["Neenga"], ["IMAGES*"]]),
    (5.96, 6.95, [["VIDEOS*"], ["generate", "pannalam"]]),
    (7.31, 9.02, [["No"], ["SUBSCRIPTION*"]]),
    (9.05, 9.90, [["Fee", "illa,"], ["KAASU*", "venam"]]),
    (10.17, 12.40, [["Indha"], ["3 TOOLS*"], ["use", "pannalam"]]),
    (13.33, 14.95, [["Third", "place"], ["PERCHANCE*"]]),
    (15.25, 17.00, [["Perchance", "la"], ["UNLIMITED*"], ["images"]]),
    (17.30, 18.20, [["Different"], ["CATEGORIES*"]]),
    (18.22, 19.38, [["Different"], ["STYLES*"]]),
    (19.70, 21.00, [["Up", "to"], ["5 IMAGES*"], ["per", "second"]]),
    (21.00, 22.60, [["Ellame"], ["generate*"], ["pannalam"]]),
    (23.01, 24.50, [["Second", "place"], ["DIGEN*"]]),
    (24.55, 26.25, [["Digen", "oru"], ["LIMITED*"], ["model"]]),
    (26.62, 28.50, [["Free", "ah"], ["50 CREDITS*"]]),
    (28.52, 29.78, [["Use", "panni"]]),
    (29.80, 31.10, [["SEEDANCE*"], ["2.5", "model"]]),
    (31.10, 32.22, [["ACCESS*"], ["pannalam"]]),
    (32.63, 33.80, [["First", "place"]]),
    (33.80, 35.45, [["Open", "source"], ["LIBRARY*"]]),
    (35.77, 37.45, [["Library", "ah"], ["USE*", "panni"]]),
    (37.45, 38.50, [["IMAGES*"], ["generate", "pannalam"]]),
    (38.87, 39.85, [["VIDEOS*"], ["generate", "pannalam"]]),
    (39.95, 42.55, [["Innum"], ["NERAYA*"]]),
    (42.98, 44.60, [["Free"], ["TOOLS*"], ["venumna"]]),
    (44.60, 46.90, [["Ellame", "oru"], ["LIST*", "la"]]),
    (47.25, 49.30, [["Website"], ["PERU*", "enna", "na"]]),
]


def snap(t, lo, hi):
    i = bisect.bisect_left(onsets, t)
    best = t
    for j in (i - 1, i):
        if 0 <= j < len(onsets) and lo <= onsets[j] <= hi and abs(onsets[j] - t) < 0.18:
            best = onsets[j]
    return best


beats = []
for bi, (s, e, lines) in enumerate(BEATS, 1):
    words = [w for ln in lines for w in ln]
    weights = [max(2, len(w.strip("*"))) for w in words]
    span = (e - s) * 0.82
    tot = sum(weights)
    t = s
    starts = []
    for w, k in zip(words, weights):
        starts.append(snap(t, s, e - 0.1))
        t += span * k / tot
    for i in range(1, len(starts)):
        starts[i] = max(starts[i], starts[i - 1] + 0.08)
    out_lines, k = [], 0
    for ln in lines:
        L = []
        for w in ln:
            hero = w.endswith("*")
            ws = o(starts[k])
            we = o(starts[k + 1]) if k + 1 < len(starts) else o(e)
            L.append({"text": w.rstrip("*"), "start": round(ws, 3), "end": round(max(we, ws + 0.1), 3),
                      "role": "hero" if hero else "lead"})
            k += 1
        out_lines.append(L)
    y = 31 if bi <= 3 else 76.5
    beats.append({"id": bi, "start": round(o(s), 3), "end": round(o(e), 3), "behind_subject": False,
                  "card": None, "lines": out_lines, "layout": {"mode": "center", "x": 50, "y": y, "justify": "center"}})

# hold each beat until the next one starts (no empty gaps)
for a, b in zip(beats, beats[1:]):
    a["end"] = b["start"]
beats[-1]["end"] = DUR


def frames_even(paths, t0, t1):
    n = len(paths)
    return [{"path": p, "t": round(o(t0) + (o(t1) - o(t0)) * i / n, 3)} for i, p in enumerate(paths)]


perch = [{"path": "crops/p_empty.jpg", "t": round(o(13.33), 3)}]
perch += frames_even([f"crops/p_type_{i}.jpg" for i in range(9)], 15.25, 16.95)
perch += [{"path": "crops/p_gen.jpg", "t": round(o(17.1), 3)}]
import os
if os.path.exists("crops/p_result.jpg"):
    perch += [{"path": "crops/p_result.jpg", "t": round(o(19.0), 3)}]

plan = {
    "preset": "pop-gradient", "width": 1080, "height": 1920, "fps": 60, "duration": DUR,
    "source": {"path": "tight60.mp4" if os.path.exists("tight60.mp4") else "tight.mp4"},
    "transition": "cut",
    "beats": beats,
    "layout_y": 66,
    "preset_overrides": {"fonts": {"lead": {"families": ["Inter", "Poppins"], "style": "Bold", "size": 2.9}, "hero": {"families": ["Inter", "Archivo Black", "Poppins"], "style": "Black", "size": 5.6}, "small": {"families": ["Inter"], "style": "Medium", "size": 2.2}},
                         "behind_subject": False},
    "punch": [
        {"t": 0.0, "scale": 106, "kind": "ease", "dur": 1.0},
        {"t": round(o(4.4), 3), "scale": 100, "kind": "ease", "dur": 0.5},
        {"t": round(o(14.45), 3), "scale": 109, "kind": "ease", "dur": 0.45},
        {"t": round(o(15.2), 3), "scale": 100, "kind": "ease", "dur": 0.7},
        {"t": round(o(24.05), 3), "scale": 109, "kind": "ease", "dur": 0.45},
        {"t": round(o(24.6), 3), "scale": 100, "kind": "ease", "dur": 0.7},
        {"t": round(o(32.7), 3), "scale": 109, "kind": "ease", "dur": 0.45},
        {"t": round(o(33.85), 3), "scale": 100, "kind": "ease", "dur": 0.7},
    ],
    "plugins": ["memecards.py", "sitecards.py"],
    "memecards": [
        {"path": "memes/grumpy_cat.png", "start": round(o(7.31), 3), "end": round(o(9.95), 3), "w": 0.62},
        {"path": "memes/peek_doge.png", "start": round(o(10.17), 3), "end": round(o(12.45), 3), "w": 0.66},
    ],
    "sitecards": [
        {"label": "#3  PERCHANCE", "accent": "#FF7A1A", "start": round(o(13.33), 3), "end": round(o(22.62), 3),
         "w": 0.9, "frames": perch},
        {"label": "#2  DIGEN", "accent": "#7B5CFF", "start": round(o(23.01), 3), "end": round(o(32.24), 3), "w": 0.9,
         "frames": [{"path": "crops/d_explore.jpg", "t": round(o(23.01), 3)},
                    {"path": "crops/d_prompt.jpg", "t": round(o(26.62), 3)},
                    {"path": "crops/d_seedance.jpg", "t": round(o(29.80), 3)}]},
        {"label": "#1  THERE'S AN AI FOR THAT", "accent": "#18C964", "start": round(o(32.63), 3), "end": DUR,
         "hold_end": True, "w": 0.9,
         "frames": [{"path": "crops/t_home.jpg", "t": round(o(32.63), 3)},
                    {"path": "crops/t_free.jpg", "t": round(o(37.45), 3)}]},
    ],
    "stickers": [
        {"path": "icons/free.png", "start": round(o(9.05), 3), "end": round(o(9.95), 3), "x": 0.80, "y": 0.47, "w": 0.30},
        {"path": "icons/rank3.png", "start": round(o(13.5), 3), "end": round(o(15.2), 3), "x": 0.15, "y": 0.47, "w": 0.24},
        {"path": "icons/rank2.png", "start": round(o(23.1), 3), "end": round(o(24.6), 3), "x": 0.15, "y": 0.47, "w": 0.24},
        {"path": "memes/cute_cat.png", "start": round(o(26.65), 3), "end": round(o(28.5), 3), "x": 0.84, "y": 0.47, "w": 0.26},
        {"path": "icons/rank1.png", "start": round(o(32.7), 3), "end": round(o(34.2), 3), "x": 0.15, "y": 0.47, "w": 0.24},
    ],
    "accents": [{"type": "flash", "t": round(o(32.62), 3)}],
    "music": {"path": None, "gain_db": -22},
}
json.dump(plan, open("plan.json", "w"), indent=1)
print("dur", DUR, "beats", len(beats))
for b in beats:
    print(b["id"], b["start"], " ".join(w["text"] + ("*" if w["role"] == "hero" else "") for ln in b["lines"] for w in ln))
