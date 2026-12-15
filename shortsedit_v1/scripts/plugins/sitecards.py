"""Site recordings as glowing cards above the head (head overlaps the bottom edge).

plan.json "sitecards": [{"start": 9.0, "end": 15.0, "w": 0.9, "label": "#3  PERCHANCE",
                          "accent": "#FF7A1A",
                          "frames": [{"path": "shots/p_empty.jpg", "t": 9.0}, ...],
                          "pan": [0.0, 0.0, 0.0, 0.12]}]   # optional crop drift (x0,y0 -> x1,y1 fractions)

Each frame shows from its t until the next one (quick 0.12 s crossfade). The card arrives with
an edge fade and a speed-ramped zoom (fast then settling) like the meme cards and leaves the
same way. A pill label sits on the card's top edge. The person is laid back on top.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

STATE = {"cards": []}


def _round_mask(w, h, r):
    a = np.zeros((h, w), np.float32)
    cv2.rectangle(a, (r, 0), (w - r, h), 1.0, -1, cv2.LINE_AA)
    cv2.rectangle(a, (0, r), (w, h - r), 1.0, -1, cv2.LINE_AA)
    for cx, cy in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)):
        cv2.circle(a, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
    return a


def _hex(h):
    h = h.lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32) / 255


def _label(text, accent, fonts_get):
    font = fonts_get(["Inter", "Poppins"], "Black", 46)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    pw, ph = x1 - x0 + 56, y1 - y0 + 30
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    a = accent.lstrip("#")
    col = tuple(int(a[i:i + 2], 16) for i in (0, 2, 4))
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=ph // 2, fill=col + (255,))
    d.text((28 - x0, 15 - y0), text, font=font, fill=(255, 255, 255, 255))
    arr = np.asarray(im).astype(np.float32) / 255
    rgb = arr[:, :, [2, 1, 0]] * arr[:, :, 3:4]
    return np.dstack([rgb, arr[:, :, 3]])


def setup(ctx):
    W, H = ctx["W"], ctx["H"]
    face = ctx["face"]
    for c in ctx["plan"].get("sitecards", []):
        cw = int(c.get("w", 0.9) * W)
        frames = []
        for fr in c["frames"]:
            p = fr["path"] if fr["path"].startswith("/") else f'{ctx["dir"]}/{fr["path"]}'
            im = cv2.imread(p)
            k = cw / im.shape[1]
            im = cv2.resize(im, (cw, int(im.shape[0] * k)), interpolation=cv2.INTER_AREA)
            frames.append((fr["t"], im.astype(np.float32) / 255, fr.get("pan")))
        ch = max(f[1].shape[0] for f in frames)
        ch = min(ch, int(c.get("max_h", 0.36) * H))
        b, r, pad = 10, 30, 70
        H2, W2 = ch + 2 * b + 2 * pad, cw + 2 * b + 2 * pad
        outer = np.zeros((H2, W2), np.float32)
        outer[pad:pad + ch + 2 * b, pad:pad + cw + 2 * b] = _round_mask(cw + 2 * b, ch + 2 * b, r)
        inner = np.zeros((H2, W2), np.float32)
        inner[pad + b:pad + b + ch, pad + b:pad + b + cw] = _round_mask(cw, ch, max(4, r - b))
        glow = cv2.GaussianBlur(outer, (0, 0), 24) * 0.85
        acc = _hex(c.get("accent", "#FF7A1A"))
        x0, y0, x1, y1 = pad, pad, pad + cw + 2 * b, pad + ch + 2 * b
        yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
        e = np.minimum(np.minimum(xx - x0, x1 - xx) / ((x1 - x0) / 2), np.minimum(yy - y0, y1 - yy) / ((y1 - y0) / 2))
        if face:
            fx0, fy0, fx1, fy1 = face
            bottom = fy0 + 0.30 * (fy1 - fy0)
        else:
            bottom = H * 0.42
        cy = bottom - H2 / 2 + pad
        cy = max(cy, H * 0.07 + H2 / 2 - pad)
        lab = _label(c["label"], c.get("accent", "#FF7A1A"), ctx["fonts"].get) if c.get("label") else None
        STATE["cards"].append(dict(c, frames=frames, outer=outer, inner=inner, glow=glow, acc=acc,
                                   edge=np.clip(e, 0, 1), cw=cw, ch=ch, b=b, pad=pad, cx=W / 2, cy=cy, lab=lab))


def _content(c, t):
    fr = c["frames"]
    i = 0
    for j, f in enumerate(fr):
        if f[0] <= t:
            i = j
    def view(k, tt):
        t0, im, pan = fr[k]
        t1 = fr[k + 1][0] if k + 1 < len(fr) else c["end"]
        h = c["ch"]
        if im.shape[0] <= h:
            out = np.zeros((h, c["cw"], 3), np.float32)
            out[:im.shape[0]] = im
            return out
        p = 0.0
        if pan:
            p = min(1, max(0, (tt - t0) / max(t1 - t0, 1e-3)))
            p = p * p * (3 - 2 * p)
        y = int((im.shape[0] - h) * (pan[0] + (pan[1] - pan[0]) * p) if pan else 0)
        return im[y:y + h]
    cur = view(i, t)
    tf = t - fr[i][0]
    if i > 0 and tf < 0.12:
        prev = view(i - 1, t)
        a = tf / 0.12
        cur = prev * (1 - a) + cur * a
    return cur


def after_base(f, t, n, src, ctx):
    if src != "head":
        return f
    active = [c for c in STATE["cards"] if c["start"] <= t < c["end"]]
    if not active:
        return f
    clamp, ease_out = ctx["clamp"], ctx["ease_out"]
    orig = f.copy()
    boxes = []
    for c in active:
        H2, W2 = c["outer"].shape
        pad, b = c["pad"], c["b"]
        rgb = np.ones((H2, W2, 3), np.float32)
        rgb[pad + b:pad + b + c["ch"], pad + b:pad + b + c["cw"]] = _content(c, t)
        a_img = np.maximum(c["outer"] * (1 - c["inner"]), np.minimum(c["outer"], c["inner"]))
        prem = np.dstack([rgb * a_img[:, :, None], a_img])
        under = np.dstack([c["acc"][None, None, :] * c["glow"][:, :, None], c["glow"]])
        img = prem + under * (1 - prem[:, :, 3:4])
        lab = c["lab"]
        if lab is not None:
            lh, lw = lab.shape[:2]
            ly, lx = max(0, pad - lh // 2), (W2 - lw) // 2
            reg = img[ly:ly + lh, lx:lx + lw]
            img[ly:ly + lh, lx:lx + lw] = lab + reg * (1 - lab[:, :, 3:4])
        pin = clamp((t - c["start"]) / 0.35)
        pout = clamp((t - (c["end"] - 0.30)) / 0.30) if not c.get("hold_end") else 0.0
        e_in = ease_out(pin)
        hold = clamp((t - c["start"]) / max(c["end"] - c["start"], 1e-3))
        sc = (1.22 - 0.22 * e_in) * (1 + 0.025 * hold) * (1 + 0.10 * pout * pout)
        blur = 14 * (1 - e_in) + 16 * pout * pout
        a_in = np.clip((e_in * 1.6 - c["edge"]) / 0.6, 0, 1)
        a_out = np.clip(((1 - pout) * 1.6 - (1 - c["edge"])) / 0.6, 0, 1)
        img = img * (a_in * a_out)[:, :, None]
        if abs(sc - 1) > 1e-3:
            img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)
        if blur > 0.5:
            img = cv2.GaussianBlur(img, (0, 0), blur)
        x = c["cx"] - img.shape[1] / 2
        y = c["cy"] - img.shape[0] / 2
        ctx["blit"](f, img, x, y, 1.0)
        boxes.append((int(max(0, x)), int(max(0, y)), int(min(ctx["W"], x + img.shape[1])), int(min(ctx["H"], y + img.shape[0]))))
    mk = ctx["segment"](orig, n)
    if mk is not None:
        for X0, Y0, X1, Y1 in boxes:
            if X1 > X0 and Y1 > Y0:
                mm = mk[Y0:Y1, X0:X1]
                f[Y0:Y1, X0:X1] = (f[Y0:Y1, X0:X1].astype(np.float32) * (1 - mm) +
                                   orig[Y0:Y1, X0:X1].astype(np.float32) * mm).astype(np.uint8)
    return f


def cues(ctx):
    out = []
    for c in ctx["plan"].get("sitecards", []):
        out.append({"t": round(max(0, c["start"] - 0.06), 3), "kind": "whoosh", "gain_db": -12, "auto": True})
        for fr in c["frames"][1:]:
            out.append({"t": round(fr["t"], 3), "kind": "tick", "gain_db": -22, "auto": True})
        if not c.get("hold_end"):
            out.append({"t": round(max(0, c["end"] - 0.28), 3), "kind": "swish", "gain_db": -18, "auto": True})
    return out
