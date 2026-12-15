"""Paper-cut collage layer behind the speaker, from plan.json "paper": a list of items

  {"asset": "pdf" | "meme:memes/x.png" | "arrow", "start": s, "end": s, "x": 0.27, "y": 0.2,
   "rot": -7, "scale": 1.0, "w": 0.8 (memes: width as a fraction of the frame),
   "enter": "left|right|top|bottom|pop|slam|draw", "sfx": "paper_slap",
   "path": {"t0": s, "t1": s, "x": .., "y": .., "rot": .., "scale": ..},   (optional flight)
   "pts": [[x, y], ...]  (arrow only, frame fractions)}

Assets are PNGs in plan["paper_dir"] (default assets/paper/<asset>.png). Motion is stop-motion:
poses change 12 times a second, with a little hand jitter while holding, slide-ins overshoot and
settle (bounce), stamps slam down with a shake. Every item is drawn behind the person: the
person mask (precomputed masks in plan["paper_masks"], or the live segmenter) is laid back on top.
"""
import math
import os

import cv2
import numpy as np

S = {"items": [], "cache": {}, "masks": None, "idx": None, "mask_frame": -1, "mask": None}
STEP = 1 / 12.0


def _load(path, k):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    if abs(k - 1) > 1e-3:
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    a = im[:, :, 3:4]
    return np.dstack([im[:, :, :3] * a, a]).astype(np.float32)


def setup(ctx):
    W, H, plan = ctx["W"], ctx["H"], ctx["plan"]
    pdir = plan.get("paper_dir", "assets/paper")
    pdir = pdir if os.path.isabs(pdir) else os.path.join(ctx["dir"], pdir)
    for i, it in enumerate(plan.get("paper", [])):
        it = dict(it)
        it["i"] = i
        a = it["asset"]
        if a == "arrow":
            it["img"] = None
        elif a.startswith("meme:"):
            name = "meme_" + os.path.splitext(os.path.basename(a[5:]))[0]
            raw = cv2.imread(os.path.join(pdir, name + ".png"), cv2.IMREAD_UNCHANGED)
            k = it.get("w", 0.8) * W / (raw.shape[1] - 72)   # 36 px shadow pad each side
            it["img"] = _load(os.path.join(pdir, name + ".png"), k)
        else:
            it["img"] = _load(os.path.join(pdir, a + ".png"), W / 1080.0 * it.get("scale", 1.0))
        S["items"].append(it)
    mp = plan.get("paper_masks")
    if mp:
        mp = mp if os.path.isabs(mp) else os.path.join(ctx["dir"], mp)
        if os.path.exists(mp):
            z = np.load(mp)
            S["idx"], S["masks"] = z["idx"], z["m"]


def _q(t):  # stop-motion time: poses change 12 times a second
    return math.floor(t / STEP) * STEP


def _back(p, s=1.9):
    p -= 1
    return 1 + p * p * ((s + 1) * p + s)


def _pose(it, t, W, H):
    """x, y (px), rotation (deg), scale, opacity for item `it` at time t; None when hidden."""
    if not (it["start"] <= t < it["end"]):
        return None
    tq = _q(t)
    x, y, rot, sc, op = it["x"] * W, it["y"] * H, it.get("rot", 0.0), 1.0, 1.0
    path = it.get("path")
    if path and tq >= path["t0"]:
        u = min(1.0, (tq - path["t0"]) / max(path["t1"] - path["t0"], 1e-3))
        e = u * u * (3 - 2 * u)
        x2, y2 = path["x"] * W, path["y"] * H
        x, y = x + (x2 - x) * e, y + (y2 - y) * e - 0.07 * H * math.sin(math.pi * u)
        rot = rot + (path.get("rot", rot) - rot) * e
        sc = 1 + (path.get("scale", 1) - 1) * e
    enter = it.get("enter", "pop")
    pin = (tq - it["start"]) / 0.45
    pout = (tq - (it["end"] - 0.34)) / 0.34
    off = {"left": (-(x + 0.6 * W), 0), "right": (W * 1.6 - x, 0), "top": (0, -(y + 0.6 * H)), "bottom": (0, H * 1.2 - y)}
    if enter in off:
        dx, dy = off[enter]
        if pin < 1:
            e = _back(max(pin, 0.0))
            x, y = x + dx * (1 - e), y + dy * (1 - e)
            rot += (1 - e) * (-10 if enter in ("left", "top") else 10)
        if pout > 0:
            e = min(pout, 1.0) ** 2
            x, y = x + dx * e, y + dy * e
    elif enter == "pop":
        p = min(1.0, (tq - it["start"]) / 0.3)
        sc *= max(0.05, _back(p, 2.4)) if p < 1 else 1.0
        if pout > 0:
            sc *= max(0.05, 1 - min(pout, 1.0))
    elif enter == "slam":
        p = (tq - it["start"]) / 0.17
        if p < 1:
            sc *= 1.9 - 0.9 * p
            op = 0.35 + 0.65 * p
        elif p < 2.2:  # landing shake
            k = (2.2 - p) / 1.2
            x += 7 * k * (1 if int(p * 12) % 2 else -1)
        if pout > 0:
            op *= max(0.0, 1 - min(pout, 1.0))
    if enter != "draw" and it["start"] + 0.45 <= tq < it["end"] - 0.34:  # hand jitter while holding
        r = np.random.default_rng(it["i"] * 100003 + int(tq / STEP))
        x += r.uniform(-1.6, 1.6)
        y += r.uniform(-1.6, 1.6)
        rot += r.uniform(-0.35, 0.35)
    return x, y, rot, sc, op


def _transformed(it, rot, sc):
    key = (it["i"], round(rot * 2) / 2, round(sc, 2))
    v = S["cache"].get(key)
    if v is None:
        img = it["img"]
        h, w = img.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -rot, sc)
        c, s = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * s + w * c) + 2, int(h * c + w * s) + 2
        M[0, 2] += nw / 2 - w / 2
        M[1, 2] += nh / 2 - h / 2
        v = cv2.warpAffine(img, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        if len(S["cache"]) > 600:
            S["cache"].clear()
        S["cache"][key] = v
    return v


def _arrow(f, it, t, W, H):
    tq = _q(t)
    p = min(1.0, max(0.0, (tq - it["start"]) / 0.7))
    if tq >= it["end"] - 0.34:
        p = max(0.0, 1 - (tq - (it["end"] - 0.34)) / 0.34)
    pts = np.array([[a * W, b * H] for a, b in it["pts"]], np.float32)
    # smooth the hand-drawn path
    dense = []
    for a, b in zip(pts[:-1], pts[1:]):
        for u in np.linspace(0, 1, 12, endpoint=False):
            dense.append(a + (b - a) * u)
    dense.append(pts[-1])
    dense = np.array(dense)
    r = np.random.default_rng(it["i"])
    dense += r.normal(0, 1.2, dense.shape)
    k = max(2, int(len(dense) * p))
    col = (176, 74, 32)  # blue ink (BGR)
    th = max(5, int(W * 0.007))
    cv2.polylines(f, [np.round(dense[:k]).astype(np.int32)], False, col, th, cv2.LINE_AA)
    if p >= 1:
        a, b = dense[-4], dense[-1]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        for d in (2.5, -2.5):
            q = (b[0] - 34 * math.cos(ang + d / 6 * math.pi / 2 * 0.9), b[1] - 34 * math.sin(ang + d / 6 * math.pi / 2 * 0.9))
            cv2.line(f, tuple(np.round(b).astype(int)), (int(q[0]), int(q[1])), col, th, cv2.LINE_AA)
    xs, ys = dense[:k, 0], dense[:k, 1]
    return int(xs.min() - 50), int(ys.min() - 50), int(xs.max() + 50), int(ys.max() + 50)


def _person_mask(n, frame_src_shape, ctx, orig):
    """mask (H x W x 1) in output space: precomputed source masks blended and warped like the footage."""
    W, H = ctx["W"], ctx["H"]
    if S["idx"] is not None and len(S["idx"]):
        idx = S["idx"]
        j = int(np.searchsorted(idx, n))
        lo, hi = max(0, j - 1), min(len(idx) - 1, j)
        if abs(int(idx[lo]) - n) <= 8 or abs(int(idx[hi]) - n) <= 8:
            a, b = int(idx[lo]), int(idx[hi])
            if a == b or not (a <= n <= b):
                m = S["masks"][lo if abs(a - n) <= abs(b - n) else hi].astype(np.float32)
            else:
                u = (n - a) / (b - a)
                m = S["masks"][lo].astype(np.float32) * (1 - u) + S["masks"][hi].astype(np.float32) * u
            sh, sw = frame_src_shape
            m = cv2.resize(m / 255.0, (sw, sh), interpolation=cv2.INTER_LINEAR)
            M = ctx["head_M"]()
            if M is not None:
                m = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                return cv2.GaussianBlur(m, (0, 0), 1.5)[:, :, None]
    if S["mask_frame"] != n:
        S["mask"], S["mask_frame"] = ctx["segment"](orig), n
    return S["mask"]


def after_base(f, t, n, src, ctx):
    if src != "head":
        return f
    W, H = ctx["W"], ctx["H"]
    live = [it for it in S["items"] if it["start"] <= t < it["end"]]
    if not live:
        return f
    orig = f.copy()
    x0, y0, x1, y1 = W, H, 0, 0
    for it in live:
        if it["asset"] == "arrow":
            bx = _arrow(f, it, t, W, H)
        else:
            pose = _pose(it, t, W, H)
            if pose is None:
                continue
            x, y, rot, sc, op = pose
            img = _transformed(it, rot, sc)
            px, py = x - img.shape[1] / 2, y - img.shape[0] / 2
            ctx["blit"](f, img, px, py, op)
            bx = (int(px), int(py), int(px + img.shape[1]), int(py + img.shape[0]))
        x0, y0, x1, y1 = min(x0, bx[0]), min(y0, bx[1]), max(x1, bx[2]), max(y1, bx[3])
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if X1 <= X0 or Y1 <= Y0:
        return f
    m = _person_mask(n, ctx["src_shape"](), ctx, orig)
    if m is not None:
        mm = m[Y0:Y1, X0:X1]
        f[Y0:Y1, X0:X1] = (f[Y0:Y1, X0:X1].astype(np.float32) * (1 - mm) +
                           orig[Y0:Y1, X0:X1].astype(np.float32) * mm).astype(np.uint8)
    return f


def cues(ctx):
    out = []
    for it in ctx["plan"].get("paper", []):
        if it.get("sfx"):
            out.append({"t": round(max(0.0, it["start"] + (0.12 if it.get("enter") in ("left", "right", "top", "bottom") else 0.0)), 3),
                        "kind": it["sfx"], "gain_db": -15, "auto": True})
        if it["asset"].startswith("meme:"):
            out.append({"t": round(it["end"] - 0.3, 3), "kind": "paper_whoosh", "gain_db": -19, "auto": True})
    return out
