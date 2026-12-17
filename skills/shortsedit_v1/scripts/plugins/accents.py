"""Accents for /shortsedit_v1, driven by plan.json "accents" (loaded automatically):

  {"type": "marker",    "beat": 7, "word": "money", "color": "#D32321"}   red bar wipes in behind the word
  {"type": "underline", "beat": 7, "word": "money", "color": "#F81C20"}   hand-drawn line draws on under it
  {"type": "circle",    "beat": 7, "word": "money", "color": "#3B2BE0"}   hand-drawn ellipse draws around it
  {"type": "frame", "start": 3.0, "end": 6.0, "bg": "#EFEFEF", "scale": 0.8, "radius": 60}
        the talking head shrinks into a rounded card on a flat background (editorial layouts)
  {"type": "flash", "t": 4.2}                                             3-frame white flash

"word" matches the caption word's text (case-insensitive, punctuation ignored); "beat" is the
beat id in plan.json. Every accent adds its own SFX cue (marker, pen_tick, hit).
"""
import cv2
import numpy as np

STATE = {}


def _norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum() or ch == "'")


def setup(ctx):
    STATE["acc"] = [dict(a) for a in ctx["plan"].get("accents", [])]  # private copies: the plan stays JSON
    for a in STATE["acc"]:
        if "word" in a:
            hit = [w for w in ctx["words"] if w.kind == "word" and w.beat == a.get("beat", w.beat)
                   and _norm(w.text) == _norm(a["word"])]
            a["_w"] = hit[0] if hit else None


def _box(w):
    x0 = w.x + w.sprite.ox
    base = w.y + w.sprite.oy
    return x0, base - w.size * 0.78, x0 + w.sprite.adv, base + w.size * 0.12


def after_base(f, t, n, src, ctx):
    W, H, fps = ctx["W"], ctx["H"], ctx["fps"]
    for a in STATE["acc"]:
        if a["type"] == "frame" and a["start"] <= t < a["end"] and src == "head":
            p = ctx["ease_out"](ctx["clamp"]((t - a["start"]) / (8 / fps)))
            q = ctx["clamp"]((t - (a["end"] - 6 / fps)) / (6 / fps))
            s = 1 - (1 - a.get("scale", 0.8)) * p * (1 - q)
            bg = np.empty_like(f)
            bg[:] = (ctx["hex_bgr"](a.get("bg", "#EFEFEF")) * 255).astype(np.uint8)
            sw, sh = int(W * s), int(H * s)
            small = cv2.resize(f, (sw, sh), interpolation=cv2.INTER_AREA)
            r = int(a.get("radius", 60) * p)
            m = np.zeros((sh, sw), np.uint8)
            cv2.rectangle(m, (r, 0), (sw - r, sh), 255, -1)
            cv2.rectangle(m, (0, r), (sw, sh - r), 255, -1)
            for cx, cy in ((r, r), (sw - r, r), (r, sh - r), (sw - r, sh - r)):
                cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
            x0, y0 = (W - sw) // 2, int((H - sh) * 0.42)
            if s > 0.995:
                continue
            sh_m = cv2.GaussianBlur(m, (0, 0), 18).astype(np.float32)[:, :, None] / 255 * 0.35 * p
            ys = min(14, H - (y0 + sh))  # drop shadow, clipped to the frame
            if ys > 0:
                roi = bg[y0 + ys:y0 + ys + sh, x0:x0 + sw].astype(np.float32)
                bg[y0 + ys:y0 + ys + sh, x0:x0 + sw] = (roi * (1 - sh_m)).astype(np.uint8)
            mm = m.astype(np.float32)[:, :, None] / 255
            roi = bg[y0:y0 + sh, x0:x0 + sw].astype(np.float32)
            bg[y0:y0 + sh, x0:x0 + sw] = (roi * (1 - mm) + small.astype(np.float32) * mm).astype(np.uint8)
            f = bg
        elif a["type"] == "marker" and a.get("_w") is not None:
            w = a["_w"]
            if w.appear <= t < w.end:
                p = ctx["ease_out"](ctx["clamp"]((t - w.appear) / (5 / fps)))
                x0, y0, x1, y1 = _box(w)
                padx, pady = w.size * 0.12, w.size * 0.08
                xe = x0 - padx + (x1 - x0 + 2 * padx) * p
                col = (ctx["hex_bgr"](a.get("color", "#D32321")) * 255).tolist()
                cv2.rectangle(f, (int(x0 - padx), int(y0 - pady)), (int(xe), int(y1 + pady)), col, -1, cv2.LINE_AA)
        elif a["type"] == "flash" and a["t"] <= t < a["t"] + 3 / fps:
            k = 1 - (t - a["t"]) / (3 / fps)
            f = cv2.addWeighted(f, 1 - 0.8 * k, np.full_like(f, 255), 0.8 * k, 0)
    return f


def _wobble(pts, seed, amp):
    rng = np.random.default_rng(seed)
    return pts + rng.normal(0, amp, pts.shape).cumsum(0) * 0.15


def after_text(f, t, n, src, ctx):
    fps = ctx["fps"]
    for i, a in enumerate(STATE["acc"]):
        w = a.get("_w")
        if a["type"] not in ("underline", "circle") or w is None or not (w.appear <= t < w.end):
            continue
        p = ctx["ease_out"](ctx["clamp"]((t - w.appear - 2 / fps) / (8 / fps)))
        if p <= 0:
            continue
        x0, y0, x1, y1 = _box(w)
        col = (ctx["hex_bgr"](a.get("color", "#3B2BE0" if a["type"] == "circle" else "#F81C20")) * 255).tolist()
        th = max(3, int(w.size * 0.07))
        if a["type"] == "underline":
            xs = np.linspace(x0 - w.size * 0.1, x1 + w.size * 0.1, 40)
            ys = y1 + w.size * 0.12 + np.sin(np.linspace(0, 3.2, 40)) * w.size * 0.05
            pts = _wobble(np.stack([xs, ys], 1), i, w.size * 0.02)
        else:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            rx, ry = (x1 - x0) / 2 + w.size * 0.22, (y1 - y0) / 2 + w.size * 0.28
            ang = np.linspace(-2.4, -2.4 + 2 * np.pi * 1.08, 70)
            pts = np.stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang) * (1 + 0.04 * np.sin(ang * 3))], 1)
            pts = _wobble(pts, i, w.size * 0.015)
        k = max(2, int(len(pts) * p))
        cv2.polylines(f, [np.round(pts[:k]).astype(np.int32)], False, col, th, cv2.LINE_AA)
    return f


def cues(ctx):
    out = []
    kind = {"marker": "marker", "underline": "marker", "circle": "pen_tick", "flash": "hit"}
    for a in STATE["acc"]:
        k = kind.get(a["type"])
        if not k:
            continue
        t = a.get("t") if a["type"] == "flash" else (a["_w"].appear if a.get("_w") is not None else None)
        if t is not None:
            out.append({"t": round(max(0, t), 3), "kind": k, "gain_db": -16, "auto": True})
    return out
